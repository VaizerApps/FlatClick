"""Download pinned upstream build inputs, checking SHA-256 before use."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

manifest = json.loads(Path(__file__).with_name('downloads.json').read_text())
destination = Path(sys.argv[1]).resolve()
destination.mkdir(parents=True, exist_ok=True)
for name, entry in manifest.items():
    path = destination / name
    if not path.exists():
        temporary = path.with_suffix(path.suffix + '.part')
        subprocess.run(['curl', '-fL', '--retry', '2', '-o', str(temporary), entry['url']], check=True)
        temporary.replace(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != entry['sha256']:
        raise SystemExit(f'Sha256 eltérés: {name}. Ellenőrizd a letöltést és a manifestet.')
    print('OK', name)
