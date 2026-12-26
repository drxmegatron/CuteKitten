"""Opt-in runtime for validated Stage 9 pose caches; no extra dependencies."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import random
import struct
import zipfile

PACK = Path(__file__).with_name("CuteKitten_Stage10_Motion_Pack.zip")
MOODS = ("curious", "playful", "relaxed")
PHASES = {"observe", "stalk", "pounce", "long_stretch", "paw_probe"}
W, H = 304, 240

@dataclass(frozen=True)
class Frame:
    x: float
    phase: str
    planted: bool

@dataclass(frozen=True)
class Story:
    duration: float
    frames: tuple

class MotionPack:
    def __init__(self, path=PACK):
        self.path = Path(path)
        self.stories = {}
        self.archive = None

    def open(self):
        if self.archive is not None:
            return
        z = zipfile.ZipFile(self.path)
        try:
            names = z.namelist()
            if len(names) != len(set(names)) or len(names) > 2000:
                raise ValueError("Unexpected motion pack entries")
            if z.getinfo("manifest.json").file_size > 500_000:
                raise ValueError("Motion manifest too large")
            m = json.loads(z.read("manifest.json"))
            if (m["version"],m["width"],m["height"]) != (1,W,H) or set(m["stories"]) != set(MOODS):
                raise ValueError("Incorrect motion pack version or size")
            stories = {}
            expected = {"manifest.json"}
            for mood, s in m["stories"].items():
                duration = float(s["duration"])
                fs = s["frames"]
                if not 5 <= duration <= 40 or not 100 <= len(fs) <= 801 or abs((len(fs)-1)/duration-20) > .25:
                    raise ValueError("Invalid duration")
                frames = []
                for i, f in enumerate(fs):
                    x = float(f["x"])
                    if not math.isfinite(x) or not 0 <= x <= 160 or type(f["planted"]) is not bool:
                        raise ValueError("Invalid frame")
                    if not all(p in PHASES for p in f["phase"].split(" → ")):
                        raise ValueError("Invalid phase")
                    filename = f"{mood}/{i}.png"
                    info = z.getinfo(filename)
                    if not 24 <= info.file_size <= 300_000:
                        raise ValueError("Invalid image size")
                    with z.open(info) as image:
                        header = image.read(24)
                    if header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or struct.unpack(">II",header[16:24]) != (W,H):
                        raise ValueError("Invalid image dimensions")
                    expected.add(filename)
                    frames.append(Frame(x,f["phase"],f["planted"]))
                if frames[0].x != 0 or not (frames[0].planted and frames[-1].planted) or any(a.x > b.x+1e-6 for a,b in zip(frames,frames[1:])):
                    raise ValueError("Invalid root trajectory")
                if mood=="relaxed" and any(f.x for f in frames):
                    raise ValueError("Relaxed sequence must not move")
                stories[mood]=Story(duration,tuple(frames))
            if set(names)!=expected:
                raise ValueError("Unexpected entries")
        except Exception:
            z.close()
            raise
        self.stories=stories
        self.archive=z

    def png(self,mood,index):
        return self.archive.read(f"{mood}/{index}.png")

    def close(self):
        if self.archive is not None:
            self.archive.close()
        self.archive=None
        self.stories={}

@dataclass(frozen=True)
class Playback:
    mood: str
    index: int
    x: float
    direction: int
    phase: str
    delay: float
    done: bool

class LifelikePlayer:
    def __init__(self,now,pack=None,rng=None):
        self.pack=pack or MotionPack()
        self.rng=rng or random.Random()
        self.due=now+25
        self.active=None
        self.demo=False
        self.last_mood=None
        self.last_x=None

    def cancel(self,now,clear_demo=True):
        self.active=None
        self.last_x=None
        self.due=now+45
        if clear_demo:
            self.demo=False

    def ready(self,now):
        return self.demo or now>=self.due

    def start(self,now,data,x,lo,hi,direction,token):
        """Select only a story whose entire root path fits this ground area."""
        if not self.ready(now):
            return False
        self.pack.open()
        if data["energy"]<30 or data["fullness"]<30:
            self.cancel(now)
            return False
        options=["relaxed"] if data["energy"]<55 else ["curious","playful","relaxed"]
        candidates=[]
        for mood in options:
            distance=max(f.x for f in self.pack.stories[mood].frames)
            dirs=[s for s in (direction,-direction) if lo+distance*(s<0)<=x<=hi-distance*(s>0)]
            if dirs:
                candidates.append((mood,dirs[0]))
        if not candidates:
            self.cancel(now)
            return False
        if self.demo:
            choices=[c for c in candidates if c[0]=="curious"] or candidates
        else:
            choices=[c for c in candidates if c[0]!=self.last_mood] or candidates
        weights={"curious":4,"playful":5 if data["affection"]>=60 else 2,"relaxed":3}
        mood,sign=self.rng.choices(choices,weights=[weights[c[0]] for c in choices])[0]
        self.active=(mood,sign,x,now,self.rng.uniform(.94,1.06),token)
        self.demo=False
        self.last_x=x
        self.last_mood=mood
        return True

    def step(self,now,lo,hi,token):
        if self.active is None:
            return None
        mood,sign,origin,start,rate,old_token=self.active
        story=self.pack.stories[mood]
        distance=story.frames[-1].x
        # Revalidate the entire remaining trajectory after any work-area change.
        if token!=old_token or not lo<=min(origin,origin+sign*distance)<=max(origin,origin+sign*distance)<=hi:
            self.cancel(now)
            return None
        elapsed=max(0,(now-start)*rate)
        n=len(story.frames)-1
        i=min(n,int(elapsed/story.duration*n+1e-9))
        f=story.frames[i]
        done=i==n
        self.last_x=origin+sign*f.x
        if done:
            self.active=None
            self.due=now+self.rng.uniform(65,125)
        return Playback(mood,i,origin+sign*f.x,sign,f.phase,story.duration/n/rate,done)
