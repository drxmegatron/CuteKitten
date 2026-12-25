"""Install the bundled, hash-verified artwork on the first launch."""
import hashlib
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from asset_import import fingerprint, REQUIRED

ROOT = Path(__file__).resolve().parent
DEV = ("tools/kitten.png", "tools/vuena_cat.glb")


def ready(root):
    return all((root / p).is_file() for p in
               ("art/manifest.json", "head_art/gaze.json", "coat_art.zip",
                "art/idle/0.png", "head_art/0_0.png"))


def ensure_assets(root=ROOT):
    root = Path(root)
    if ready(root):
        return False
    assets = root / "assets"
    if not (assets / "manifest.json").is_file():
        raise FileNotFoundError("Artwork pack missing. Run git pull, then try again.")
    manifest = json.loads((assets / "manifest.json").read_text(encoding="utf-8"))
    expected = json.loads((root / "asset_fingerprints.json").read_text(encoding="utf-8"))
    print("Installing the bundled kitten artwork (first launch only)...", flush=True)
    with tempfile.TemporaryDirectory(prefix=".asset-import-", dir=root) as temp:
        stage = Path(temp)
        archive = stage / "artwork.zip"
        whole = hashlib.sha256()
        with archive.open("wb") as out:
            for part in manifest["parts"]:
                name = part["file"]
                if Path(name).name != name:
                    raise ValueError("Invalid artwork part name.")
                source = assets / name
                h = hashlib.sha256()
                size = 0
                with source.open("rb") as f:
                    for block in iter(lambda: f.read(1024 * 1024), b""):
                        h.update(block)
                        whole.update(block)
                        size += len(block)
                        out.write(block)
                if size != part["size"] or h.hexdigest() != part["sha256"]:
                    raise ValueError(f"Artwork part failed verification: {name}")
        if whole.hexdigest() != manifest["archive_sha256"]:
            raise ValueError("Artwork archive failed verification.")
        unpack = stage / "unpacked"
        unpack.mkdir()
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                p = PurePosixPath(member.filename)
                if (p.is_absolute() or ".." in p.parts or "\\" in member.filename
                    or ":" in member.filename or not p.parts
                    or (p.parts[0] not in ("art", "head_art") and member.filename not in ("coat_art.zip", *DEV))):
                    raise ValueError(f"Unexpected archive entry: {member.filename}")
            z.extractall(unpack)
        for name in REQUIRED:
            if fingerprint(unpack / name) != expected[name]:
                raise ValueError(f"Unpacked artwork failed verification: {name}")
            target = root / name
            if target.exists() and fingerprint(target) != expected[name]:
                raise ValueError(f"Existing {name} differs. Move it aside before retrying; it was not overwritten.")
        for name in REQUIRED:
            target = root / name
            if not target.exists():
                (unpack / name).rename(target)
        for name in DEV:
            target = root / name
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                (unpack / name).rename(target)
    print("Artwork installed and verified.", flush=True)
    return True


if __name__ == "__main__":
    try:
        ensure_assets()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"Artwork setup failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
