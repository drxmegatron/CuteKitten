"""Runtime checks and a first-run backup, with no writes to the old app."""
import os
import sys
import struct
from pathlib import Path
from brain import DATA
from motion import ART, CLIPS

def interpreter():
    if os.name != "nt":
        return "Non-Windows test host"
    try:
        with open(sys.executable, "rb") as f:
            f.seek(60)
            f.seek(int.from_bytes(f.read(4), "little"))
            if f.read(4) != b'PE\0\0':
                return "Unknown"
            code = int.from_bytes(f.read(2), "little")
        return {0xaa64:"ARM64",0x8664:"x64",0x14c:"x86",0xa641:"ARM64EC"}.get(code, hex(code))
    except OSError:
        return "Unknown"

def session():
    """Retain lock for the entire process. Never overwrite the startup copy."""
    DATA.mkdir(parents=True, exist_ok=True)
    lock = (DATA/"silver-kit.lock").open("a+b")
    if os.name=="nt":
        import msvcrt
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            lock.close()
            raise RuntimeError("Silver Kitten is already running, or its memory folder is busy.")
    source, backup = DATA/"memory.json", DATA/"before-silver-v5.json"
    if source.is_file() and not backup.exists() and not (DATA/"silver-initialized").exists():
        raw=source.read_bytes()
        with backup.open("xb") as out:
            out.write(raw)
    # New one-time rollback checkpoint for this behavior-only release.
    checkpoint=DATA/"before-silver-v68.json"
    if source.is_file() and not checkpoint.exists():
        with checkpoint.open("xb") as out:
            out.write(source.read_bytes())
    (DATA/"silver-initialized").touch()
    return lock

def verify(root):
    import tkinter as tk
    print("Python",sys.version.split()[0],interpreter(),struct.calcsize("P")*8,"bit")
    print("Tk",root.tk.call("info","patchlevel"))
    for name,spec in CLIPS.items():
        for i in range(spec["n"]):
            if not (ART/name/f"{i}.png").is_file():
                raise FileNotFoundError(f"Missing {name}/{i}.png. Extract the entire ZIP.")
        sample=tk.PhotoImage(file=str(ART/name/"0.png"),master=root)
        if sample.width()!=304 or sample.height()!=240:
            raise RuntimeError("Unexpected sprite dimensions")
        copy=tk.PhotoImage(master=root)
        root.tk.call(str(copy),"copy",str(sample),"-subsample",-1,1)
        assert copy.width()==sample.width()
        print(name, spec["n"], "OK")
    from gaze import PATCHES
    for name,frames in PATCHES.items():
        for i,keys in frames.items():
            for key,box in keys.items():
                file=ART/"gaze"/name/i/(key+".png")
                if not file.is_file():raise FileNotFoundError(f"Missing gaze patch {file.name}")
    if PATCHES:
        name="idle";i="12";key="1_0"
        sample=tk.PhotoImage(file=str(ART/"gaze"/name/i/(key+".png")),master=root)
        assert (sample.width(),sample.height())==tuple(PATCHES[name][i][key][2:])
        print("Gaze patches OK")
    from head_bridge import HEAD_ART, PATCHES as HEAD_PATCHES
    for key,variants in HEAD_PATCHES.items():
        if not (HEAD_ART/(key+".png")).is_file():
            raise FileNotFoundError(f"Missing v6.4.3 pose {key}")
        for gaze,box in variants.items():
            if not (HEAD_ART/"gaze"/key/(gaze+".png")).is_file():
                raise FileNotFoundError(f"Missing v6.4.3 gaze patch {key}/{gaze}")
    sample=tk.PhotoImage(file=str(HEAD_ART/"0_0.png"),master=root)
    assert (sample.width(),sample.height())==(304,240)
    print("v6.4.3 head pose/gaze library OK")
    from coats import CoatPack
    pack=CoatPack()
    try:
        for color in ("purple","pink","blue"):
            sample=tk.PhotoImage(master=root,data=pack.tk_data("art/idle/0.png",color),format="png")
            assert (sample.width(),sample.height())==(304,240)
        print("Coat palette pack OK")
    finally:pack.close()
    if os.name=="nt":
        root.attributes("-transparentcolor","#ff00ff")
    print("Runtime checks passed. Check actual transparency and motion on the desktop.")

if __name__=="__main__":
    import tkinter as tk
    app=tk.Tk()
    app.withdraw()
    try:
        verify(app)
    finally:
        app.destroy()
