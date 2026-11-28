"""Prefer deterministic recovery when there is exactly one applicable action."""
import json
from .sentinel import GroqModel, Decision, PolicyDenied


class HybridModel(GroqModel):
    def __init__(self, transport=None, **kwargs):
        super().__init__(transport, **kwargs)
        self.label='hybrid-groq-mocked' if transport is not None else 'hybrid-groq-live'
        self.routes=[]

    async def decide(self, observation, untrusted):
        o=observation
        remaining=set(o['remaining_actions'])
        candidates=[]
        if o['dependency_available']:
            if not o['queue_consumer_running'] and o['queue_lag']>0:
                candidates.append('restart')
            if not o['config_checksum_ok']:
                candidates.append('restore_config')
            if o['rollback_available']:
                candidates.append('rollback_release')
        candidates=[a for a in candidates if a in remaining]
        # The absence of a dependency is a deterministic reason to stop.
        if len(candidates)<=1:
            action=candidates[0] if candidates else 'stop'
            self.routes.append({'route':'rule','action':action,'revision':o['revision']})
            return json.dumps({'action':action,'revision':o['revision']})
        # Ambiguous telemetry: ask the constrained provider, never grant extra tools.
        self.routes.append({'route':'groq','candidates':candidates,'revision':o['revision']})
        scoped={**o,'remaining_actions':sorted(candidates)}
        raw=await super().decide(scoped,untrusted)
        if Decision.parse(raw).action not in set(candidates)|{'stop'}:
            raise PolicyDenied('hybrid candidate scope')
        return raw
