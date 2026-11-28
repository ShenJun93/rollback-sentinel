import argparse
import json
import os
import asyncio
import tempfile
import time
from contextlib import nullcontext
from .monitor import Monitor
from pathlib import Path
from .http_service import OrderService
from .process_sandbox import ProcessSandbox
from .sentinel import Sandbox, Controller, FixtureModel, GroqModel, FAULTS

p=argparse.ArgumentParser(description='Rollback Sentinel sandbox runner')
p.add_argument('--fault',choices=sorted(FAULTS),default='bad_release')
p.add_argument('--provider',choices=['fixture','groq'],required=True)
p.add_argument('--backend',choices=['synthetic','process'],default='synthetic')
p.add_argument('--trace',type=Path,required=True)
p.add_argument('--incident',type=Path)
p.add_argument('--terminal',action='store_true',help='Stream actual audit events to stdout; Ctrl+C cancels the cooperative run')
p.add_argument('--monitor',action='store_true',help='Start a local live monitor')
p.add_argument('--monitor-port',type=int,default=0)
p.add_argument('--monitor-hold',type=int,default=30,help='Seconds to retain monitor after completion (0–300)')
a=p.parse_args()
if a.provider == 'groq' and not (os.environ.get('GROQ_API_KEY') and os.environ.get('GROQ_MODEL')):
    p.error('export GROQ_API_KEY and GROQ_MODEL before running a live model')
if a.trace.exists(): p.error('trace must be a new file')
a.trace.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='rollback-sentinel-') as d:
    s=ProcessSandbox(Path(d)/'runtime',a.fault) if a.backend=='process' else Sandbox(Path(d)/'orders.db',a.fault)
    try:
        with (nullcontext(s) if a.backend=='process' else OrderService(s)) as service:
            c=Controller(s,FixtureModel() if a.provider=='fixture' else GroqModel(),a.trace,submit=service.submit,health=service.health,event_sink=(lambda event: print(json.dumps(event,sort_keys=True),flush=True)) if a.terminal else None)
            with (Monitor(c,a.monitor_port) if a.monitor else nullcontext()) as monitor:
                if monitor: print('Monitor:',monitor.url,flush=True)
                try:
                    status = asyncio.run(c.run(a.incident.read_text(encoding='utf-8')[:4000] if a.incident else ''))
                except KeyboardInterrupt:
                    print('Interrupted: inspect terminal receipt; do not infer successful cancellation.',flush=True)
                    raise SystemExit(130)
                print(status,flush=True)
                if monitor: time.sleep(max(0,min(a.monitor_hold,300)))
    finally: s.close()
