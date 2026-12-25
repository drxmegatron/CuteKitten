"""Import the approved v7.3 artwork from an existing installation, once."""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED = ("art", "head_art", "coat_art.zip")


def fingerprint(path):
    """Hash names and file contents deterministically, across platforms."""
    path = Path(path)
    h = hashlib.sha256()
    total = 0
    files = sorted((p for p in path.rglob("*") if p.is_file()),
                   key=lambda p: p.relative_to(path).as_posix()) if path.is_dir() else [path]
    for p in files:
        rel = p.relative_to(path).as_posix() if path.is_dir() else path.name
        h.update(rel.encode("utf-8") + b"\0")
        fh = hashlib.sha256()
        with p.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                fh.update(block)
                total += len(block)
        h.update(fh.digest())
    return {"files": len(files), "bytes": total, "sha256": h.hexdigest()}


def import_assets(source, destination=ROOT):
    source = Path(source).expanduser().resolve()
    destination = Path(destination).resolve()
    expected = json.loads((destination / "asset_fingerprints.json").read_text())
    pending = []
    for name in REQUIRED:
        target = destination / name
        if target.exists():
            if fingerprint(target) != expected[name]:
                raise ValueError(f"Existing {name} differs; move it out of the project first. Nothing overwritten.")
            print(f"{name}: already verified.")
            continue
        src = source / name
        if not src.exists() or fingerprint(src) != expected[name]:
            raise ValueError(f"{name} is missing or different. Select the complete v7.3 or v7.3.1 SilverKitten folder.")
        pending.append(name)
    if not pending:
        return
    with tempfile.TemporaryDirectory(prefix=".asset-import-", dir=destination) as temp:
        staging = Path(temp)
        for name in pending:
            print(f"Copying {name}...", flush=True)
            src, target = source / name, staging / name
            if src.is_dir():
                shutil.copytree(src, target)
            else:
                shutil.copy2(src, target)
            if fingerprint(target) != expected[name]:
                raise ValueError(f"Copy verification failed for {name}.")
        for name in pending:
            target = destination / name
            if target.exists():
                raise ValueError(f"Unexpected existing {name}; refusing to overwrite.")
            (staging / name).rename(target)


def main():
    try:
        source = sys.argv[1] if len(sys.argv) > 1 else input(
            "Enter (or drag in) your existing v7.3 / v7.3.1 SilverKitten folder: ")
        import_assets(source.strip().strip('"'))
        print("Artwork ready. Run Start_Pet.cmd or Update_and_Run.cmd.")
    except (OSError, ValueError) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
