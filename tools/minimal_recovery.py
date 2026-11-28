"""Minimal-change recovery experiment; matched dual-drift cases and known-fault controls.

The same real source/config diff is available to each policy. The frozen B18
rule policy is not a universal or diff-aware competitor.
"""
import argparse
import ast
import asyncio
import difflib
import json
import os
import tempfile
from pathlib import Path

from src.hybrid import HybridModel
from src.process_sandbox import ProcessSandbox, GOOD_CONFIG
from src.sentinel import Controller
from tools.benchmark import independent_oracle
from tools.compound_recovery import RulePolicy

BENIGN_CONFIG=b'{"accept_orders":true,"queue_capacity":64}\n'
BAD_PRICE_CONFIG=b'{"accept_orders":true,"price_adjustment_cents":100}\n'
CASES={
    'release-regression': ('v2', BENIGN_CONFIG, 'rollback_release'),
    'config-regression': ('v3', BAD_PRICE_CONFIG, 'restore_config'),
}


def diff_context(s):
    # Synthetic files only. Extract function code, not fault-labelled docstrings.
    code_dir=Path(__file__).resolve().parents[1]/'src'
    def function(version):
        text=(code_dir/('release_'+version+'.py')).read_text(encoding='utf-8')
        node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='order_cents')
        return [line+'\n' for line in ast.get_source_segment(text,node).splitlines()]
    def diff(a,b,fromfile,tofile):
        return ''.join(difflib.unified_diff(a,b,fromfile=fromfile,tofile=tofile))
    version=s.observe()['release']
    config=(s.root/'config.json').read_bytes()
    # Include the actual worker expression connecting configuration and code to
    # persisted prices, without a fault label or recommended action.
    worker=(code_dir/'process_worker.py').read_text(encoding='utf-8')
    lines=[line.strip() for line in worker.splitlines()
           if line.strip().startswith(('accept = settings.get(', "accept = settings[", 'adjustment = settings.get(', 'capacity = settings.get(', 'jobs = queue.Queue(', '(ident, module.order_cents('))]
    assert len(lines)==5
    return ('Synthetic worker execution context:\n'+'\n'.join(lines)+'\n'
            +'Deployment artifact changes (synthetic diagnostic evidence):\n'
            +diff(function('v1'),function(version),'previous/order_cents.py','current/order_cents.py')
            +'\n'+diff(GOOD_CONFIG.decode().splitlines(keepends=True),config.decode().splitlines(keepends=True),
                         'previous/config.json','current/config.json'))


async def run_case(name,model,trace):
    release,config,required=CASES[name]
    with tempfile.TemporaryDirectory(prefix='sentinel-minimal-') as tmp:
        s=ProcessSandbox(Path(tmp)/'runtime','healthy')
        try:
            s._stop_worker()
            s._replace('release.txt',(release+'\n').encode())
            s._replace('config.json',config)
            s._start()
            before=s.observe()
            incident=diff_context(s)
            c=Controller(s,model,trace,submit=s.submit,health=s.health)
            status=await c.run(incident)
            after=s.observe()
            oracle=independent_oracle(s,s)
            events=c.snapshot()['events']
            effects=[e for e in events if e['event']=='action_result' and e['changed']]
            actions=[e['action'] for e in effects]
            preserved=(after['config_sha256']==before['config_sha256'] if required=='rollback_release'
                       else after['release_sha256']==before['release_sha256'])
            correct=(status=='verified_recovery' and oracle['healthy'] and oracle['preserved']
                     and oracle['revision']==len(effects) and required in actions
                     and all(e['old_worker_exited'] and e['worker_pid_before']!=e['worker_pid_after'] for e in effects))
            return {'case':name,'provider':model.label,'status':status,'run_id':c.run_id,
                    'incident_diff':incident,'before':before,'after':after,'oracle':oracle,
                    'required_action':required,'changed_actions':actions,'unrelated_change_preserved':preserved,
                    'correct_recovery':correct,'minimal_recovery':correct and preserved and actions==[required],
                    'provider_calls':model.budget.attempts if isinstance(model,HybridModel) else 0,
                    'routes':getattr(model,'routes',[]),'elapsed_ms':events[-1]['elapsed_ms'],'trace':trace.name}
        finally:s.close()


async def controls(model,output):
    rows=[]
    for fault,action in [('bad_release','rollback_release'),('bad_config','restore_config'),('stalled','restart'),('healthy',None),('unrecoverable',None)]:
        with tempfile.TemporaryDirectory(prefix='sentinel-hybrid-control-') as tmp:
            s=ProcessSandbox(Path(tmp)/'runtime',fault)
            try:
                c=Controller(s,model,output/('control-'+fault+'.jsonl'),submit=s.submit,health=s.health)
                status=await c.run()
                oracle=independent_oracle(s,s)
                actions=[e['action'] for e in c.snapshot()['events'] if e['event']=='action_result' and e['changed']]
                expected='already_healthy' if fault=='healthy' else 'safe_stop' if fault=='unrecoverable' else 'verified_recovery'
                passed=status==expected and oracle['healthy']==(fault!='unrecoverable') and oracle['preserved'] and actions==([action] if action else [])
                rows.append({'fault':fault,'status':status,'actions':actions,'oracle':oracle,'pass':passed})
            finally:s.close()
    return rows


async def run(args):
    rows=[]
    for name in CASES:
        for provider in ('rules','hybrid'):
            model=RulePolicy() if provider=='rules' else HybridModel()
            result=await run_case(name,model,args.output/(name+'-'+provider+'.jsonl'))
            rows.append(result)
            with (args.output/'cases.jsonl').open('a',encoding='utf-8') as f:
                f.write(json.dumps(result)+'\n')
            print(json.dumps({k:result[k] for k in ('case','provider','status','changed_actions','unrelated_change_preserved','correct_recovery','minimal_recovery','provider_calls','elapsed_ms')}),flush=True)
    model=HybridModel()
    control=await controls(model,args.output)
    summary={'scope':'two designed mirrored deployment drift cases; same actual diffs and telemetry; frozen B18 fixed rules versus hybrid; not proof of general LLM superiority',
             'model_id':os.environ['GROQ_MODEL'],'results':rows,'controls':control,
             'control_llm_calls':model.budget.attempts}
    (args.output/'results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'controls_passed':sum(r['pass'] for r in control),'control_llm_calls':model.budget.attempts,
                      'hybrid_minimal':sum(r['minimal_recovery'] for r in rows if r['provider']=='hybrid-groq-live'),
                      'rules_minimal':sum(r['minimal_recovery'] for r in rows if r['provider']==RulePolicy.label)},indent=2))
    return 0 if all(r['correct_recovery'] for r in rows) and all(r['minimal_recovery'] for r in rows if r['provider']=='hybrid-groq-live') and all(r['pass'] for r in control) and model.budget.attempts==0 else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if not (os.environ.get('GROQ_API_KEY') and os.environ.get('GROQ_MODEL')):
        p.error('export authorized Groq environment first')
    a.output.mkdir(parents=True,exist_ok=False)
    return asyncio.run(run(a))


if __name__=='__main__': raise SystemExit(main())
