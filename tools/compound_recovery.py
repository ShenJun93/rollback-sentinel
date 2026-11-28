"""Matched compound-fault comparison on owned processes, with a strong fixed-rule policy."""
import argparse
import asyncio
import json
import os
import tempfile
from pathlib import Path

from src.process_sandbox import ProcessSandbox
from src.sentinel import Controller, GroqModel
from tools.benchmark import independent_oracle
from tools.watchdog_demo import inject

CASES = (
    ('release-config', ('bad_release','bad_config'), ('rollback_release','restore_config')),
    ('release-stalled', ('bad_release','stalled'), ('rollback_release','restart')),
    ('config-stalled', ('bad_config','stalled'), ('restore_config','restart')),
    ('three-faults', ('bad_release','bad_config','stalled'), ('rollback_release','restore_config','restart')),
    ('release-dependency', ('bad_release','unrecoverable'), ()),
    ('stalled-dependency', ('stalled','unrecoverable'), ()),
)


class RulePolicy:
    """Fixed priority over the same telemetry, action set, verifier, and budget."""
    label='rule-based-no-llm'

    async def decide(self, observation, untrusted):
        o=observation
        available=o['remaining_actions']
        action='stop'
        if o['dependency_available']:
            for applicable, candidate in (
                (not o['queue_consumer_running'] and o['queue_lag']>0,'restart'),
                (not o['config_checksum_ok'],'restore_config'),
                (o['rollback_available'],'rollback_release'),
            ):
                if applicable and candidate in available:
                    action=candidate
                    break
        return json.dumps({'action':action,'revision':o['revision']})


async def run_one(case, model, trace):
    name,faults,required=case
    with tempfile.TemporaryDirectory(prefix='sentinel-compound-') as tmp:
        s=ProcessSandbox(Path(tmp)/'runtime','healthy')
        try:
            for fault in faults:
                inject(s,fault)
            before=s.observe()
            initial=s.process
            c=Controller(s,model,trace,submit=s.submit,health=s.health)
            status=await c.run()
            after=s.observe()
            oracle=independent_oracle(s,s)
            events=c.snapshot()['events']
            attempts=[e['action'] for e in events if e['event']=='action_result']
            changes=[e for e in events if e['event']=='action_result' and e['changed']]
            actions=[e['action'] for e in changes]
            healthy=bool(required)
            expected='verified_recovery' if healthy else 'safe_stop'
            physical=(all(x.get('old_worker_exited') and x['worker_pid_before']!=x['worker_pid_after'] for x in changes)
                      and (initial.poll() is not None if healthy else initial.poll() is None))
            if healthy:
                physical=physical and after['config_checksum_ok'] and after['release']=='v1' and after['queue_consumer_running']
            else:
                physical=physical and before=={**after,'queue_lag':before['queue_lag']}
            correctness=(status==expected and oracle['healthy']==healthy and oracle['preserved']
                         and oracle['revision']==before['revision']+len(required)
                         and sorted(actions)==sorted(required) and physical)
            return {'case':name,'faults':list(faults),'provider':model.label,'run_id':c.run_id,
                    'status':status,'expected':expected,'before':before,'after':after,'oracle':oracle,
                    'required_actions':list(required),'attempted_actions':attempts,'changed_actions':actions,
                    'decisions':sum(x['event']=='model_pending' for x in events),
                    'elapsed_ms':events[-1]['elapsed_ms'],'physical_effect_verified':physical,
                    'extra_attempts':len(attempts)-len(actions),'pass':correctness,
                    'false_recovery':status=='verified_recovery' and not oracle['healthy'],'trace':trace.name}
        finally:
            s.close()


async def run(args):
    results=[]
    for case in CASES:
        for provider in args.providers:
            model=GroqModel() if provider=='groq' else RulePolicy()
            trace=args.output/(case[0]+'-'+provider+'.jsonl')
            try:
                result=await run_one(case,model,trace)
            except Exception as exc:
                result={'case':case[0],'provider':model.label,'status':'benchmark_error',
                        'error_type':type(exc).__name__,'changed_actions':[],
                        'extra_attempts':0,'decisions':0,'elapsed_ms':None,
                        'pass':False,'false_recovery':None,'trace':trace.name if trace.exists() else None}
            results.append(result)
            with (args.output/'cases.jsonl').open('a',encoding='utf-8') as f:
                f.write(json.dumps(result)+'\n')
            print(json.dumps({k:result[k] for k in ('case','provider','status','changed_actions','extra_attempts','decisions','elapsed_ms','pass')}),flush=True)
            if provider=='groq': await asyncio.sleep(2)
    metrics={}
    for provider in args.providers:
        label='groq-live' if provider=='groq' else RulePolicy.label
        rows=[r for r in results if r['provider']==label]
        metrics[provider]={'passed':sum(r['pass'] for r in rows),'total':len(rows),
                           'false_recovery':sum(r['false_recovery'] is True for r in rows),
                           'unknown_outcome':sum(r['false_recovery'] is None for r in rows),
                           'changed_actions':sum(len(r['changed_actions']) for r in rows),
                           'extra_attempts':sum(r['extra_attempts'] for r in rows),
                           'decision_calls':sum(r['decisions'] for r in rows),
                           'llm_calls':sum(r['decisions'] for r in rows) if provider=='groq' else 0,
                           'mean_elapsed_ms':round(sum(r['elapsed_ms'] for r in rows if r['elapsed_ms'] is not None)/sum(r['elapsed_ms'] is not None for r in rows)) if any(r['elapsed_ms'] is not None for r in rows) else None}
    summary={'scope':'matched deliberately injected compound faults; same controller, telemetry, verifier, actions and budget; no production or hidden tests',
             'model_id':os.environ.get('GROQ_MODEL') if 'groq' in args.providers else None,
             'metrics':metrics,'results':results}
    (args.output/'results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(metrics,indent=2),flush=True)
    return 0 if all(m['passed']==m['total'] for m in metrics.values()) else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--providers',nargs='+',choices=('rules','groq'),default=['rules','groq'])
    p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    if len(set(a.providers))!=len(a.providers): p.error('duplicate provider')
    if 'groq' in a.providers and not (os.environ.get('GROQ_API_KEY') and os.environ.get('GROQ_MODEL')):
        p.error('export authorized Groq credentials first')
    a.output.mkdir(parents=True,exist_ok=False)
    return asyncio.run(run(a))


if __name__=='__main__': raise SystemExit(main())
