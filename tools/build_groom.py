"""Bake only the changed foreleg region. Run from the project root."""
from pathlib import Path
import subprocess,tempfile,zipfile
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['node','tools/groom.cjs',tmp],check=True)
    with zipfile.ZipFile('groom.zip','w') as out:
        for p in sorted(Path(tmp).glob('*.png')):
            out.writestr(zipfile.ZipInfo(p.name),p.read_bytes())
