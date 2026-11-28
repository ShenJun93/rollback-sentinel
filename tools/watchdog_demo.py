"""Separate fault-injection harness for the autonomous owned-process watchdog."""
import argparse
import asyncio
import json
import os
import tempfile
from pathlib import Path

from src.process_sandbox import ProcessSandbox, BAD_CONFIG
from src.sentinel import FixtureModel, GroqModel
from src.watchdog import Watchdog


def inject(sandbox, fault):
    # Test harness only, not a model capability or watchdog input.
    before = sandbox.observe()
    if fault == 'unrecoverable':
        (sandbox.root/'dependency.ready').unlink()
    elif fault in ('bad_release', 'bad_config', 'stalled'):
        sandbox._stop_worker()
        if fault == 'bad_release': sandbox._replace('release.txt', b'v2\n')
        if fault == 'bad_config': sandbox._replace('config.json', BAD_CONFIG)
        if fault == 'stalled': sandbox.stalled = True
        sandbox._start()
    else: raise ValueError('unsupported injection')
    with sandbox.db:
        sandbox.db.execute('UPDATE state SET revision=revision+1')
    return {'fault':fault, 'before':before, 'after':sandbox.observe()}


async def scenario(sandbox, model, output, faults=('bad_release','bad_config'), *, checks=8):
    # Faults are selected only in this harness. Watchdog receives no scenario label.
    milestones = asyncio.Queue()
    injections = []
    def sink(row):
        if row['event']=='watch_probe' and row['verified']:
            milestones.put_nowait(row['check'])
    w=Watchdog(sandbox, model, output, checks=checks, interval=0.2, event_sink=sink)
    async def injector():
        for i,fault in enumerate(faults):
            target=2+3*i
            while True:
                if await milestones.get() >= target: break
            injections.append({'after_healthy_check':target, **inject(sandbox,fault)})
    task=asyncio.create_task(injector())
    try: status=await w.run()
    finally:
        task.cancel()
        await asyncio.gather(task,return_exceptions=True)
    rows=w.events
    finished=[r for r in rows if r['event']=='incident_finished']
    resumed=[r for r in rows if r['event']=='monitoring_resumed']
    probes=[r for r in rows if r['event']=='watch_probe']
    expected_stop=bool(faults and faults[-1]=='unrecoverable')
    expected_status='escalated' if expected_stop else 'watch_window_complete'
    effects=[]
    for incident in finished:
        events=[json.loads(x) for x in (output/incident['trace']).read_bytes().splitlines()]
        effects.append([x for x in events if x['event']=='action_result' and x['changed']])
    no_unrecoverable_effect=not expected_stop or bool(effects) and not effects[-1]

    count=len(faults)-int(expected_stop)
    success=(status==expected_status and len(injections)==len(faults)
             and len(finished)==len(faults) and len(resumed)==count
             and all(r['status']=='verified_recovery' for r in finished[:count])
             and (not expected_stop or finished[-1]['status']=='safe_stop')
             and no_unrecoverable_effect
             and bool(probes) and all(r['existing_orders_preserved'] for r in probes)
             and (expected_stop or probes[-1]['verified'])
             and sandbox.existing_orders()==(('existing-order',4200,'accepted'),))
    summary={'scope':'bounded monitoring of owned process; independent test-harness injection; no production',
             'provider':model.label,'model_id':os.environ.get('GROQ_MODEL') if model.label=='groq-live' else None,
             'status':status,'injections':injections,'incidents':finished,
             'healthy_probes':sum(r['verified'] for r in probes),'total_probes':len(probes),
             'monitoring_resumed':len(resumed),'changed_actions_per_incident':[len(x) for x in effects],
             'no_unrecoverable_effect':no_unrecoverable_effect,'pass':success}
    (output/'results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--provider', choices=('fixture','groq'),required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--scenario',choices=('two-incidents','escalate','healthy'),default='two-incidents')
    a=p.parse_args()
    if a.provider=='groq' and not (os.environ.get('GROQ_API_KEY') and os.environ.get('GROQ_MODEL')):
        p.error('export Groq environment first')
    faults={'two-incidents':('bad_release','bad_config'),'escalate':('unrecoverable',),'healthy':()}[a.scenario]
    with tempfile.TemporaryDirectory(prefix='sentinel-watch-') as tmp:
        s=ProcessSandbox(Path(tmp)/'runtime','healthy')
        try:
            r=asyncio.run(scenario(s,GroqModel() if a.provider=='groq' else FixtureModel(),a.output,faults))
        finally: s.close()
    print(json.dumps({k:v for k,v in r.items() if k!='injections'},indent=2))
    return 0 if r['pass'] else 1


if __name__=='__main__': raise SystemExit(main())
