"""Package rendered Stage 10 frames without expanding or replacing original art."""
from pathlib import Path
import sys
import zipfile

source=Path(sys.argv[1] if len(sys.argv)>1 else "lifelike_frames")
output=Path(sys.argv[2] if len(sys.argv)>2 else "CuteKitten_Stage10_Motion_Pack.zip")
if not (source/"manifest.json").is_file():
    raise SystemExit("Render motion pack first.")
temp=output.with_suffix(".tmp")
with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_STORED) as z:
    for f in sorted(source.rglob("*")):
        if f.is_file():
            z.write(f,f.relative_to(source).as_posix())
with zipfile.ZipFile(temp) as z:
    if z.testzip() is not None:raise SystemExit("CRC mismatch")
temp.replace(output)
