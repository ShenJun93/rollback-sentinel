"""Bounded autonomous business watchdog. Single event-loop owner."""
import asyncio
import json
import time
from pathlib import Path

from .sentinel import Controller, Verifier


class Watchdog:
    def __init__(self, sandbox, model, output: Path, *, checks=12, interval=0.5,
                 incident_budget=2, event_sink=None):
        if not 1 <= checks <= 120 or not 0.1 <= interval <= 10 or not 1 <= incident_budget <= 3:
            raise ValueError('watchdog bounds')
        self.sandbox, self.model, self.output = sandbox, model, output
        self.checks, self.interval, self.budget = checks, interval, incident_budget
        self.event_sink = event_sink
        self.verifier = Verifier(sandbox, sandbox.submit)
        self.stopped = asyncio.Event()
        self.active = None
        self.started = False
        self.events = []
        self.start = time.monotonic()
        self.incidents = 0

    def emit(self, event, **fields):
        row = dict(sequence=len(self.events)+1, elapsed_ms=round((time.monotonic()-self.start)*1000),
                   event=event, **fields)
        with (self.output/'watchdog.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps(row, sort_keys=True)+'\n')
        self.events.append(row)
        if self.event_sink: self.event_sink(row.copy())

    def stop(self):
        # Same event loop as run; controller retains its own recovery-admission fence.
        self.stopped.set()
        if self.active is not None: self.active.kill()

    async def run(self):
        if self.started: raise RuntimeError('single-use watchdog')
        self.output.mkdir(parents=True, exist_ok=False)
        self.started = True
        status = 'watch_window_complete'
        self.emit('watch_started', checks=self.checks, incident_budget=self.budget,
                  interval_seconds=self.interval, provider=self.model.label)
        try:
            for i in range(1,self.checks+1):
                if self.stopped.is_set():
                    status='stopped'; break
                proof=self.verifier.check()
                self.emit('watch_probe', check=i, **proof)
                if self.stopped.is_set():
                    status='stopped'; break
                if not proof['verified']:
                    self.emit('incident_detected', check=i)
                    if not proof['existing_orders_preserved'] or self.incidents>=self.budget:
                        status='escalated'; break
                    self.incidents+=1
                    trace=self.output/f'incident-{self.incidents:02}.jsonl'
                    c=Controller(self.sandbox,self.model,trace,submit=self.sandbox.submit,
                                 health=self.sandbox.health)
                    self.active=c
                    try: result=await c.run()
                    finally: self.active=None
                    self.emit('incident_finished', status=result, run_id=c.run_id, trace=trace.name)
                    if self.stopped.is_set():
                        status='stopped'; break
                    if result not in ('verified_recovery','already_healthy'):
                        status='escalated'; break
                    # Continue monitoring; no fault label is supplied to the controller.
                    self.emit('monitoring_resumed', check=i)
                if i<self.checks:
                    try: await asyncio.wait_for(self.stopped.wait(), timeout=self.interval)
                    except asyncio.TimeoutError: pass
            if self.stopped.is_set(): status='stopped'
        except asyncio.CancelledError:
            self.stop()
            self.emit('watch_finished', status='stopped', incidents=self.incidents)
            raise
        except Exception as exc:
            self.emit('watch_error', error_type=type(exc).__name__)
            status='escalated'
        self.emit('watch_finished', status=status, incidents=self.incidents)
        return status
