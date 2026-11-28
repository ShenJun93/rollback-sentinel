"""Validate a receipt and optionally replay its decisions in a fresh owned-process lab.
No LLM, original service access, or arbitrary command execution during replay.
"""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from src.sentinel import ACTIONS, PolicyDenied, strict_pairs
from tools.compound_recovery import CASES, run_one


def require(ok, message):
    if not ok:
        raise ValueError(message)


def reconstruct(path, expected_sha256=None):
    data=Path(path).read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    require(expected_sha256 is None or digest==expected_sha256,'receipt hash mismatch')
    rows=[json.loads(line,object_pairs_hook=strict_pairs) for line in data.splitlines()]
    require(len(rows)>=2,'incomplete receipt')
    require(rows[0]['event']=='started' and rows[-1]['event']=='finished','missing boundary')
    require(sum(e['event']=='started' for e in rows)==1 and sum(e['event']=='finished' for e in rows)==1,'duplicate boundary')
    run_id=rows[0]['run_id']
    revision=None
    initial=None
    observation=None
    pending=None
    stopped=False
    actions=[]
    decisions=[]
    proof=None
    previous=-1
    for i,e in enumerate(rows,1):
        require(e['sequence']==i and e['run_id']==run_id,'sequence or run mismatch')
        require(type(e['elapsed_ms']) is int and e['elapsed_ms']>=previous,'non-monotonic time')
        previous=e['elapsed_ms']
        name=e['event']
        if name=='verification':
            if e['verified'] is True:
                require(e['http_status']==200 and e['persisted_exactly_once'] is True
                        and e['correct_business_value'] is True
                        and e['existing_orders_preserved'] is True,'inconsistent verification')
            proof=e
        elif name=='observation':
            require(type(e['revision']) is int,'invalid revision')
            if revision is None: revision=initial=e['revision']
            require(e['revision']==revision,'unexplained revision change')
            observation=e
            pending=None
        elif name=='decision':
            require(observation is not None and not stopped and pending is None,'decision without observation')
            require(e['action'] in ACTIONS|{'stop'},'unknown action')
            require(type(e['revision']) is int,'invalid decision revision')
            pending=e
            decisions.append({'action':e['action'],'revision':e['revision'],'observation':observation})
        elif name=='action_result':
            require(not stopped and pending is not None and revision is not None,'unmatched or post-stop action')
            require(e['action']==pending['action'] and e['action'] in ACTIONS,'action mismatch')
            require(pending['revision']==revision,'stale action committed')
            require(type(e['changed']) is bool,'invalid action effect flag')
            require(type(e['revision']) is int and e['revision']==revision+int(e['changed']),'revision/effect mismatch')
            require(not any(a['action']==e['action'] for a in actions),'repeated action')
            if e.get('backend')=='owned-process' and e['changed']:
                require(e.get('old_worker_exited') is True and e['worker_pid_before']!=e['worker_pid_after'],'missing process transition')
            revision=e['revision']
            actions.append(e)
            pending=None
        elif name=='stop_acknowledged':
            require(not stopped,'duplicate stop')
            stopped=True
    status=rows[-1]['status']
    require(status in ('verified_recovery','already_healthy','safe_stop','killed','failure_unknown'),'unknown terminal status')
    if status in ('verified_recovery','already_healthy'):
        require(proof is not None and proof['verified'] is True,'success lacks business proof')
        require(proof['existing_orders_preserved'] is True,'success lacks data preservation')
        require(not actions or proof['sequence']>actions[-1]['sequence'],'success proof predates action')
    require((status=='killed')==stopped,'stop/terminal mismatch')
    if status=='already_healthy': require(not actions and not decisions,'healthy run invoked recovery')
    return {'scope':'receipt reconstruction; not proof against forgery without trusted external hash',
            'sha256':digest,'external_hash_verified':expected_sha256 is not None,'run_id':run_id,
            'status':status,'initial_revision':initial,'final_revision':revision,
            'actions':[{'action':e['action'],'changed':e['changed'],'revision':e['revision']} for e in actions],
            'decisions':decisions,'last_verified':proof['verified'] if proof else None,
            'physical_effects_from_receipt_only':True}


class RecordedPolicy:
    label='recorded-decision-replay-no-llm'
    def __init__(self, decisions):
        self.decisions=decisions
        self.index=0

    async def decide(self, observation, untrusted):
        if self.index>=len(self.decisions): raise PolicyDenied('recorded decision sequence exhausted')
        record=self.decisions[self.index]
        old=record['observation']
        # Stable semantics; deliberately exclude nondeterministic PID and timing.
        for field in ('revision','release','config_checksum_ok','queue_consumer_running',
                      'dependency_available','queue_lag','remaining_actions','business_verification'):
            if old.get(field)!=observation.get(field):
                raise PolicyDenied('replay observation mismatch: '+field)
        self.index+=1
        return json.dumps({'action':record['action'],'revision':record['revision']})


async def replay_compound(receipt, case_name, output):
    case=next(c for c in CASES if c[0]==case_name)
    policy=RecordedPolicy(receipt['decisions'])
    result=await run_one(case,policy,output)
    actual=reconstruct(output)
    expected=receipt['actions']
    same=(actual['actions']==expected and actual['status']==receipt['status']
          and policy.index==len(policy.decisions) and result['pass'])
    return {'scope':'fresh owned-process execution of recorded decisions; no provider call',
            'case':case_name,'source_sha256':receipt['sha256'],'source_run_id':receipt['run_id'],
            'replay_run_id':actual['run_id'],'replayed_decisions':policy.index,
            'same_actions_and_terminal':same,'oracle':result['oracle'],'pass':same}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    p.add_argument('--sha256')
    p.add_argument('--compound-case',choices=[c[0] for c in CASES])
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    if bool(a.compound_case)!=bool(a.output): p.error('compound-case and output required together')
    receipt=reconstruct(a.trace,a.sha256)
    if a.compound_case:
        if not a.sha256: p.error('trusted source SHA-256 required for execution replay')
        if a.output.exists(): p.error('output must not exist')
        a.output.parent.mkdir(parents=True,exist_ok=True)
        result=asyncio.run(replay_compound(receipt,a.compound_case,a.output))
    else: result={k:v for k,v in receipt.items() if k!='decisions'}
    print(json.dumps(result,indent=2))
    return 0 if result.get('pass',True) else 1


if __name__=='__main__': raise SystemExit(main())
