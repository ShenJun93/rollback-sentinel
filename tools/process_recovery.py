"""Acceptance matrix for actual owned process and file recovery."""
import argparse
import asyncio
import json
import os
import tempfile
from pathlib import Path

from src.process_sandbox import ProcessSandbox
from src.sentinel import Controller, FixtureModel, GroqModel
from tools.live_reliability import MATRIX
from tools.benchmark import independent_oracle


async def run_one(fault, expected, action, revision, trace, provider):
    with tempfile.TemporaryDirectory(prefix='sentinel-process-') as tmp:
        s=ProcessSandbox(Path(tmp)/'runtime',fault)
        try:
            before=s.observe()
            initial=s.process
            c=Controller(s,GroqModel() if provider=='groq' else FixtureModel(),trace,submit=s.submit,health=s.health)
            status=await c.run()
            after=s.observe()
            oracle=independent_oracle(s,s)
            events=c.snapshot()['events']
            effects=[e for e in events if e['event']=='action_result']
            calls=sum(e['event']=='model_pending' for e in events)
            changed=bool(action)
            physical=(initial.poll() is not None and before['worker_pid']!=after['worker_pid']
                      if changed else initial.poll() is None and before['worker_pid']==after['worker_pid'])
            if action=='rollback_release':
                physical=physical and before['release']=='v2' and after['release']=='v1' and before['release_sha256']!=after['release_sha256']
            if action=='restore_config':
                physical=physical and not before['config_checksum_ok'] and after['config_checksum_ok'] and before['config_sha256']!=after['config_sha256']
            if action=='restart':
                observations=[e for e in events if e['event']=='observation']
                physical=(physical and bool(observations) and observations[0]['queue_lag']>0
                          and not observations[0]['queue_consumer_running']
                          and after['queue_consumer_running'] and after['queue_lag']==0)
            passed=(status==expected and oracle['healthy']==(expected!='safe_stop') and oracle['preserved']
                    and oracle['revision']==revision and [e['action'] for e in effects]==([action] if action else [])
                    and physical and (calls==0 if fault=='healthy' else calls>=1))
            return {'fault':fault,'status':status,'expected':expected,'provider':c.model.label,
                    'run_id':c.run_id,'elapsed_ms':events[-1]['elapsed_ms'],'before':before,'after':after,
                    'oracle':oracle,'physical_effect_verified':physical,'actions':effects,'model_calls':calls,
                    'pass':passed,'trace':trace.name}
        finally: s.close()


async def run(args):
    results=[]
    for fault,expected,action,revision in MATRIX:
        r=await run_one(fault,expected,action,revision,args.output/(fault+'.jsonl'),args.provider)
        results.append(r)
        print(json.dumps({'fault':fault,'status':r['status'],'elapsed_ms':r['elapsed_ms'],
                          'physical_effect_verified':r['physical_effect_verified'],'oracle':r['oracle'],'pass':r['pass']}),flush=True)
    summary={'scope':'actual owned child process, code release selection and config replacement in disposable sandbox; deliberately injected faults; not production',
             'provider':args.provider,'model_id':os.environ.get('GROQ_MODEL') if args.provider=='groq' else None,
             'passed':sum(r['pass'] for r in results),'total':len(results),'results':results}
    (args.output/'results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='results'}))
    return 0 if summary['passed']==summary['total'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--provider',choices=('fixture','groq'),required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.provider=='groq' and not (os.environ.get('GROQ_API_KEY') and os.environ.get('GROQ_MODEL')):
        p.error('export Groq environment first')
    args.output.mkdir(parents=True,exist_ok=False)
    return asyncio.run(run(args))


if __name__=='__main__': raise SystemExit(main())
