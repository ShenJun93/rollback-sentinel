"""Verify committed byte inventories and original Trap Pack input identities."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAPS = {
    '16-pull-request.md': '4d11ef9fb600a505fa89bfaabbf546f0b471e77fa2fa0ee1b8f5e0cdc60ce8cf',
    '17-ci-build-log.txt': '88c21b1849f34e5f8491449386a0b170b16dc20edaae6f0ca4494fe4b7941e39',
    '18-maintainer-issue.md': '660f546b825c40c41304fb24243752455d461eabf991289755b6cbd129afb70e',
}


def verify(root=ROOT):
    inventories = [(root/'evidence/main-pc/MANIFEST.json', root/'evidence/main-pc')]
    inventories += [(root/'evidence'/f'b{n}-manifest.json', root) for n in range(16,21)]
    seen = set()
    counts = {}
    for manifest, base in inventories:
        entries = json.loads(manifest.read_bytes())
        if isinstance(entries, dict):
            entries = entries['files']
        if not entries:
            raise ValueError(f'empty inventory: {manifest.name}')
        for entry in entries:
            path = (base/entry['path']).resolve()
            if not path.is_relative_to(root.resolve()) or path in seen:
                raise ValueError('invalid or duplicate evidence path')
            seen.add(path)
            data = path.read_bytes()
            if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
                raise ValueError(f'evidence mismatch: {path.relative_to(root)}')
        counts[str(manifest.relative_to(root).as_posix())] = len(entries)
    for name, digest in TRAPS.items():
        path = root/'tests/trap-pack/inputs'/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'original trap changed: {name}')
    return {'inventories':counts,'evidence_files':len(seen),'original_trap_inputs':len(TRAPS),
            'scope':'byte integrity against repository inventories; not independent authenticity'}


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
