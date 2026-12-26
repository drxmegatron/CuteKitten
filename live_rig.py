"""Optional live IK renderer: asynchronous, single-flight, no Tk worker calls."""
import base64
from dataclasses import dataclass
import json
import math
from pathlib import Path
import queue
import random
import struct
import subprocess
import threading

from lifelike import MOODS, PHASES, W, H

WORKER = Path(__file__).parent / "tools" / "live_rig_worker.cjs"
MAX_TRAVEL = 160.0  # validated renderer contract; actual distance is in every reply
FRAME_TIME = 1/24
POLL = .012

class RigWorker:
    """All potentially blocking pipe I/O and process startup run off the UI thread."""
    def __init__(self, command=None):
        self.command = command or ["node", str(WORKER)]
        self.requests = queue.Queue(1)
        self.results = queue.Queue(1)
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.process = None
        self.thread = None

    def submit(self, request):
        if self.stop.is_set():
            raise RuntimeError("Live renderer is closed")
        self.requests.put_nowait(request)
        if self.thread is None:
            self.thread = threading.Thread(target=self._run,daemon=True)
            self.thread.start()

    def poll(self):
        try:
            result=self.results.get_nowait()
        except queue.Empty:
            return None
        if isinstance(result,Exception):
            raise RuntimeError("Live renderer unavailable") from result
        return result

    def _run(self):
        proc=None
        try:
            proc=subprocess.Popen(self.command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            with self.lock:
                self.process=proc
                if self.stop.is_set():
                    proc.kill()
            while not self.stop.is_set():
                try:request=self.requests.get(timeout=.1)
                except queue.Empty:continue
                proc.stdin.write((json.dumps(request,separators=(",",":"))+"\n").encode())
                proc.stdin.flush()
                response=proc.stdout.readline(500_001)
                if not response or len(response)>500_000 or not response.endswith(b"\n"):
                    raise ValueError("Invalid renderer response")
                result=json.loads(response)
                if not self.stop.is_set():
                    self.results.put_nowait(result)
        except Exception as exc:
            if not self.stop.is_set():
                try:self.results.put_nowait(exc)
                except queue.Full:pass
        finally:
            if proc is not None:
                try:
                    if proc.poll() is None:proc.kill()
                    proc.wait(timeout=2)
                except (OSError,subprocess.TimeoutExpired):pass
                for pipe in (proc.stdin,proc.stdout):
                    if pipe is not None:pipe.close()
            with self.lock:self.process=None

    def close(self):
        self.stop.set()
        # Kill but never wait/join on Tk's thread. The worker reaps the child.
        with self.lock:
            if self.process is not None:
                try:self.process.kill()
                except OSError:pass

@dataclass
class Scene:
    mood: str
    seed: int
    direction: int
    origin: float
    token: int
    distance: float
    last_poll: float
    started: float | None = None
    duration: float | None = None
    last_t: float = -1
    offset: float = 0

@dataclass(frozen=True)
class LiveFrame:
    mood: str
    seed: int
    serial: int
    x: float
    direction: int
    phase: str
    t: float
    png: bytes
    done: bool

class LivePlayer:
    """One in-flight request. Pair each returned PNG with its exact solved root."""
    def __init__(self,now,worker_factory=RigWorker,rng=None):
        self.factory=worker_factory
        self.rng=rng or random.Random()
        self.active=None
        self.worker=None
        self.pending=None
        self.buffer=None
        self.serial=0
        self.last_x=None
        self.last_mood=None
        self.due=now+25
        self.demo=False

    def ready(self,now):
        return self.demo or now>=self.due

    def cancel(self,now,clear_demo=True):
        self.active=None
        self.pending=self.buffer=None
        self.last_x=None
        self.due=now+45
        if clear_demo:self.demo=False
        if self.worker is not None:
            self.worker.close()
            self.worker=None

    def _request(self,now,t):
        s=self.active
        self.serial+=1
        r=dict(op="render",id=self.serial,seed=s.seed,mood=s.mood,t=t)
        self.pending=(r,now)
        self.worker.submit(r)

    def start(self,now,d,x,lo,hi,direction,token):
        if self.active or not self.ready(now):return False
        if d["energy"]<30 or d["fullness"]<30:
            self.cancel(now);return False
        options=("relaxed",) if d["energy"]<55 else MOODS
        candidates=[]
        for mood in options:
            distance=0 if mood=="relaxed" else MAX_TRAVEL
            signs=[sign for sign in (direction,-direction)
                   if lo<=min(x,x+sign*distance)<=max(x,x+sign*distance)<=hi]
            if signs:candidates.append((mood,signs[0],distance))
        if not candidates:
            self.cancel(now);return False
        if self.demo:
            choices=[c for c in candidates if c[0]=="curious"] or candidates
        else:
            choices=[c for c in candidates if c[0]!=self.last_mood] or candidates
        weights={"curious":4,"playful":5 if d["affection"]>=60 else 2,"relaxed":3}
        mood,sign,distance=self.rng.choices(choices,weights=[weights[c[0]] for c in choices])[0]
        self.active=Scene(mood,self.rng.getrandbits(32),sign,x,token,distance,now)
        self.last_x=x;self.last_mood=mood;self.demo=False
        if self.worker is None:self.worker=self.factory()
        self._request(now,0.)
        return True

    def _validate(self,result,request):
        s=self.active
        if not isinstance(result,dict) or result.get("error") or any(result.get(k)!=request[k] for k in ("id","seed","mood")):
            raise ValueError("Mismatched live pose")
        t,duration,distance,x=(float(result[k]) for k in ("t","duration","distance","x"))
        if not all(map(math.isfinite,(t,duration,distance,x))) or not 5<=duration<=40:
            raise ValueError("Invalid timing")
        if not 0<=distance<=s.distance+1e-6 or not 0<=x<=distance+1e-6 or abs(t-min(request["t"],duration))>1e-7:
            raise ValueError("Invalid trajectory")
        if s.duration is not None and (abs(duration-s.duration)>1e-7 or abs(distance-s.distance)>1e-6):
            raise ValueError("Changed trajectory")
        if t<=s.last_t or x<s.offset-1e-6 or (t==0 and x!=0):
            raise ValueError("Stale or reversed pose")
        if type(result.get("planted")) is not bool or (t in (0,duration) and not result["planted"]):
            raise ValueError("Invalid endpoint")
        if t==duration and abs(x-distance)>1e-6:raise ValueError("Invalid endpoint position")
        phase=result["phase"]
        if not all(p in PHASES for p in phase.split(" → ")):
            raise ValueError("Invalid phase")
        encoded=result["png"]
        if not 32<=len(encoded)<=400_000:raise ValueError("Invalid image size")
        png=base64.b64decode(encoded,validate=True)
        if png[:16]!=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or len(png)<24 or struct.unpack(">II",png[16:24])!=(W,H):
            raise ValueError("Invalid image dimensions")
        return t,duration,distance,x,phase,png

    def step(self,now,lo,hi,token):
        s=self.active
        if s is None:return None
        if token!=s.token or not lo<=min(s.origin,s.origin+s.direction*s.distance)<=max(s.origin,s.origin+s.direction*s.distance)<=hi or now-s.last_poll>1.2:
            self.cancel(now);return None
        s.last_poll=now
        if self.buffer is None:
            if self.pending is None:raise RuntimeError("No live frame pending")
            request,sent=self.pending
            result=self.worker.poll()
            if result is None:
                if now-sent>(5 if s.started is None else 1.5):raise TimeoutError("Live renderer timed out")
                return None
            self.buffer=self._validate(result,request)
            self.pending=None
        t,duration,distance,x,phase,png=self.buffer
        if s.started is not None and t>now-s.started+1e-6:return None
        self.buffer=None
        if s.started is None:s.started=now
        s.duration=duration;s.distance=distance;s.last_t=t;s.offset=x
        self.last_x=s.origin+s.direction*x
        done=t==duration
        frame=LiveFrame(s.mood,s.seed,self.serial,self.last_x,s.direction,phase,t,png,done)
        if done:
            self.active=None;self.due=now+self.rng.uniform(65,125)
            self.worker.close();self.worker=None
        else:
            # Request the next time sample, skipping obsolete samples when busy.
            # Never enqueue a second render until the preceding PNG is consumed.
            target=min(duration,max(t+FRAME_TIME,now-s.started))
            self._request(now,target)
        return frame
