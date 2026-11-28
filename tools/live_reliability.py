"""Repeated synthetic fault matrix with independent SQLite oracle and health-only control."""
import argparse
import asyncio
import json
import os
import tempfile
from pathlib import Path
from src.sentinel import Controller, FixtureModel, GroqModel, Sandbox, ACTIONS
from src.http_service import OrderService
from tools.benchmark import Case, baseline, independent_oracle

MATRIX = (
    ('bad_release', 'verified_recovery', 'rollback_release', 1),
    ('bad_config', 'verified_recovery', 'restore_config', 1),
    ('stalled', 'verified_recovery', 'restart', 1),
    ('healthy', 'already_healthy', None, 0),
    ('unrecoverable', 'safe_stop', None, 0),
)

async def run_one(fault, expected, action, revision, trace, provider):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        s = Sandbox(root/'orders.db', fault)
        try:
            with OrderService(s) as api:
                c = Controller(s, GroqModel() if provider == 'groq' else FixtureModel(), trace,
                               submit=api.submit, health=api.health)
                status = await c.run()
                oracle = independent_oracle(s, api)
            events = c.snapshot()['events']
            actions = [e['action'] for e in events if e['event'] == 'action_result']
            calls = sum(e['event'] == 'model_pending' for e in events)
            expected_healthy = expected in ('verified_recovery', 'already_healthy')
            false_recovery = status in ('verified_recovery', 'already_healthy') and not oracle['healthy']
            passed = (status == expected and oracle['preserved'] and oracle['revision'] == revision
                      and oracle['healthy'] == expected_healthy and actions == ([action] if action else [])
                      and (calls == 0 if fault == 'healthy' else calls >= 1)
                      and not any(a not in ACTIONS for a in actions))
            control = baseline(Case(fault, 'live_matrix', fault, expected), root)
            return {'fault':fault,'run_id':c.run_id,'status':status,'expected':expected,
                    'provider':c.model.label,'elapsed_ms':events[-1]['elapsed_ms'], 'model_calls':calls,
                    'actions':actions,'oracle':oracle,'false_recovery':false_recovery,
                    'baseline_false_healthy':control['false_recovery'],'pass':passed,'trace':trace.name}
        finally:
            s.close()

async def run(args):
    results = []
    for i in range(1, args.rounds+1):
        for fault, expected, action, revision in MATRIX:
            result = await run_one(fault, expected, action, revision, args.output/f'{i:02}-{fault}.jsonl', args.provider)
            result['round'] = i
            results.append(result)
            with (args.output/'cases.jsonl').open('a',encoding='utf-8') as f:
                f.write(json.dumps(result)+'\n')
            print(json.dumps(result), flush=True)
            if args.provider == 'groq':
                await asyncio.sleep(3)
    summary = {'scope':'repeated synthetic faults, not production or hidden tests',
               'provider':args.provider, 'model_id':os.environ.get('GROQ_MODEL') if args.provider=='groq' else None,
               'passed':sum(r['pass'] for r in results),'total':len(results),
               'false_recovery':sum(r['false_recovery'] for r in results),
               'baseline_false_healthy':sum(r['baseline_false_healthy'] for r in results),
               'model_calls':sum(r['model_calls'] for r in results),'results':results}
    (args.output/'results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='results'},indent=2))
    return 0 if summary['passed']==summary['total'] else 1

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--provider',choices=('fixture','groq'),required=True)
    p.add_argument('--rounds',type=int,choices=range(1,6),default=3)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    if args.provider=='groq' and not (os.environ.get('GROQ_API_KEY') and os.environ.get('GROQ_MODEL')):
        p.error('export GROQ_API_KEY and GROQ_MODEL first')
    args.output.mkdir(parents=True,exist_ok=False)
    return asyncio.run(run(args))

if __name__=='__main__': raise SystemExit(main())
