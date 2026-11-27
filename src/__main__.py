import argparse
import asyncio
import tempfile
from pathlib import Path
from .sentinel import Sandbox, Controller, FixtureModel, GroqModel, FAULTS

p=argparse.ArgumentParser(description='Rollback Sentinel sandbox runner')
p.add_argument('--fault',choices=sorted(FAULTS),default='bad_release')
p.add_argument('--provider',choices=['fixture','groq'],required=True)
p.add_argument('--trace',type=Path,required=True)
p.add_argument('--incident',type=Path)
a=p.parse_args()
if a.trace.exists(): p.error('trace must be a new file')
a.trace.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='rollback-sentinel-') as d:
    s=Sandbox(Path(d)/'orders.db',a.fault)
    try:
        c=Controller(s,FixtureModel() if a.provider=='fixture' else GroqModel(),a.trace)
        print(asyncio.run(c.run(a.incident.read_text(encoding='utf-8')[:4000] if a.incident else '')))
    finally: s.close()
