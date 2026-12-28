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
EXPRESSION_FRAME_TIME = 1/30
POLL = .012
REDIRECT_TARGETS = frozenset(("observe","long_stretch","paw_probe","stalk","pounce"))
MAX_REVISIONS = 2

@dataclass(frozen=True)
class Tile:
    data: bytes
    x: int
    y: int
    width: int


def decode_frame(result):
    encoded=result["png"]
    if not isinstance(encoded,(str,bytes)) or not 32<=len(encoded)<=400000:
        raise ValueError("Invalid image size")
    png=encoded if isinstance(encoded,bytes) else base64.b64decode(encoded,validate=True)
    if png[:16]!=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or len(png)<24:
        raise ValueError("Invalid PNG")
    w,h=struct.unpack(">II",png[16:24])
    if "offset" not in result:
        if (w,h)!=(W,H):
            raise ValueError("Invalid image dimensions")
        return png
    x,y=result["offset"]
    if type(x)!=int or type(y)!=int or not (0<=x<x+w<=W and 0<=y<y+h<=H):
        raise ValueError("Invalid tile bounds")
    return Tile(png,x,y,w)


def read_reply(stream,binary):
    limit=4096 if binary else 500000
    line=stream.readline(limit+1)
    if len(line)>limit or not line.endswith(b"\n"):
        raise ValueError("Invalid renderer response")
    result=json.loads(line)
    if binary and "error" not in result:
        size=result.pop("bytes",None)
        if type(size) is not int or not 32<=size<=300000:
            raise ValueError("Invalid renderer packet length")
        result["png"]=stream.read(size)
        if len(result["png"])!=size:
            raise ValueError("Truncated renderer packet")
    return result


def next_delay(player,now):
    """Wake at the next requested pose instead of polling every 12 ms."""
    scene=player.active
    if not scene or scene.started is None:
        return POLL
    if player.pending:
        target=player.pending[0]["t"]
    elif player.buffer is not None:
        target=player.buffer.t if hasattr(player.buffer,"t") else player.buffer[0]
    else:
        return POLL
    return max(.005,min(.042,scene.started+target-now))


class RigWorker:
    """All potentially blocking pipe I/O and process startup run off the UI thread."""
    def __init__(self, command=None, *, binary=False):
        self.binary=binary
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
                if self.binary:
                    request=dict(request,binary=True)
                proc.stdin.write((json.dumps(request,separators=(",",":"))+"\n").encode())
                proc.stdin.flush()
                result=read_reply(proc.stdout,self.binary)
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
    limit: float = MAX_TRAVEL
    ambient: bool = False
    expressions: bool = False
    attention: float | None = None
    revision: int = 0
    attempts: int = 0
    started: float | None = None
    duration: float | None = None
    last_t: float = -1
    offset: float = 0
    play: str | None = None
    phase: str = "waiting"
    look: float = 0

@dataclass(frozen=True)
class LiveFrame:
    mood: str
    seed: int
    serial: int
    x: float
    direction: int
    phase: str
    t: float
    png: bytes | Tile
    done: bool
    revision: int = 0
    decision: dict | None = None
    ambient: bool = False

class LivePlayer:
    """One in-flight request. Pair each returned PNG with its exact solved root."""
    def __init__(self,now,worker_factory=None,rng=None):
        self.factory=worker_factory or (lambda:RigWorker(binary=True))
        self.rng=rng or random.Random()
        self.active=None
        self.worker=None
        self.pending=None
        self.buffer=None
        self.serial=0
        self.last_x=None
        self.last_mood=None
        self.due=now+25
        self.idle_due=now+10
        self.idle_demo=False
        self.demo=False
        self.redirect_target=None
        self.redirect_automatic=False
        self.last_decision=None
        self.last_redirect_at=-math.inf
        self.last_pointer=None
        self.auto_reacted=False

    def ready(self,now):
        return self.demo or now>=self.due

    def cancel(self,now,clear_demo=True):
        was_ambient=bool(self.active and self.active.ambient)
        self.active=None
        self.pending=self.buffer=None
        self.redirect_target=None
        self.last_pointer=None
        self.last_x=None
        if not was_ambient:self.due=now+45
        self.idle_due=now+15
        if clear_demo:self.demo=False;self.idle_demo=False
        if self.worker is not None:
            self.worker.close()
            self.worker=None

    def _request(self,now,t):
        s=self.active
        self.serial+=1
        r=dict(op="render",id=self.serial,seed=s.seed,mood=s.mood,t=t,limit=s.limit,ambient=s.ambient,expressions=s.expressions)
        if s.attention is not None:r["attention"]=s.attention
        if s.play:r["play"]=s.play
        if s.play=="hunt":r["look"]=s.look
        if self.redirect_target is not None and t>0 and s.revision<MAX_REVISIONS and s.attempts<4:
            r["redirect"]=self.redirect_target
            r["user"]=not self.redirect_automatic
            self.redirect_target=None
            self.last_redirect_at=now
            s.attempts+=1
        self.pending=(r,now)
        self.worker.submit(r)

    def start(self,now,d,x,lo,hi,direction,token,expressions=False,play=None):
        if self.active or not (play or self.ready(now)):return False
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
        if play:
            mood="playful" if play=="hunt" else "curious"
            distance=148 if play=="hunt" else 65
            sign=direction
            if not lo<=x+sign*distance<=hi:return False
        self.active=Scene(mood,self.rng.getrandbits(32),sign,x,token,distance,now,limit=distance,expressions=expressions)
        self.active.play=play
        self.redirect_target=None;self.last_decision=None;self.last_pointer=None
        self.last_redirect_at=-math.inf;self.auto_reacted=False
        self.last_x=x;self.last_mood=mood;self.demo=False;self.idle_demo=False
        if self.worker is None:self.worker=self.factory()
        self._request(now,0.)
        return True

    def ambient_ready(self,now,available):
        return (self.idle_demo or now>=self.idle_due) and available>=4.2

    def start_ambient(self,now,d,x,lo,hi,direction,token,available):
        """A stationary expression pause fitting within the existing idle wait."""
        if self.active or not self.ambient_ready(now,available) or not lo<=x<=hi:
            return False
        if not self.idle_demo and (d["energy"]<15 or d["fullness"]<20):
            return False
        mood="relaxed" if d["energy"]<55 else "playful" if d["affection"]>=70 else "curious"
        self.active=Scene(mood,self.rng.getrandbits(32),direction,x,token,0.,now,
                          limit=0,ambient=True,expressions=True)
        self.redirect_target=None;self.last_decision=None;self.last_pointer=None
        self.last_redirect_at=-math.inf;self.auto_reacted=False
        self.last_x=x;self.idle_demo=False
        if self.worker is None:self.worker=self.factory()
        self._request(now,0.)
        return True

    def request_redirect(self,now,target,automatic=False):
        """Queue one latest intent; only the renderer decides the safe seam."""
        s=self.active
        if (s is None or s.ambient or target not in REDIRECT_TARGETS or s.revision>=MAX_REVISIONS
            or s.attempts>=4 or now-self.last_redirect_at<.35
            or (s.duration is not None and s.last_t>=s.duration-.06)):
            return False
        self.redirect_target=target
        self.redirect_automatic=automatic
        return True

    def consider(self,now,d,pointer=None):
        """A moving nearby pointer or falling needs can change an ongoing plan.
        Absolute pointer movement is required; Ginger's own travel is not input.
        Auto intent is limited to one per scene and never replaces a queued command.
        """
        s=self.active
        previous=self.last_pointer
        self.last_pointer=pointer
        if s is not None and s.expressions and s.last_t>=0 and pointer is not None and previous is not None:
            px,py,dist=pointer;ox,oy,_=previous
            if (dist<140 and math.hypot(px-ox,py-oy)>=12 and
                (s.attention is None or s.last_t-s.attention>1.4)):
                s.attention=min(40,s.last_t+EXPRESSION_FRAME_TIME)
        if (s is None or s.ambient or s.last_t<1.0 or self.auto_reacted or self.redirect_target
            or s.revision>=MAX_REVISIONS or now-self.last_redirect_at<3):
            return
        target=None
        if d["energy"]<30 or d["fullness"]<30:
            target="observe"
        elif s.mood!="relaxed" and d["energy"]<50:
            target="long_stretch"
        elif pointer is not None and previous is not None:
            px,py,dist=pointer;ox,oy,old_dist=previous
            if math.hypot(px-ox,py-oy)>=12 and old_dist>145 and dist<110:
                target="observe"
        if target and self.request_redirect(now,target,automatic=True):
            self.auto_reacted=True

    def _validate(self,result,request):
        s=self.active
        if not isinstance(result,dict) or result.get("error") or any(result.get(k)!=request[k] for k in ("id","seed","mood")):
            raise ValueError("Mismatched live pose")
        t,duration,distance,x=(float(result[k]) for k in ("t","duration","distance","x"))
        if not all(map(math.isfinite,(t,duration,distance,x))) or not 2.4<=duration<=40:
            raise ValueError("Invalid timing")
        if not 0<=distance<=s.limit+1e-6 or not 0<=x<=distance+1e-6 or abs(t-min(request["t"],duration))>1e-7:
            raise ValueError("Invalid trajectory")
        if s.ambient and (not 3<=duration<=3.601 or distance!=0 or x!=0 or result.get("ambient") is not True):
            raise ValueError("Invalid stationary expression pause")
        if s.expressions and result.get("expressions") is not True:
            raise ValueError("Live expression renderer unavailable")
        revision=result.get("revision",0)
        decision=result.get("decision")
        if type(revision) is not int or not 0<=revision<=MAX_REVISIONS:
            raise ValueError("Invalid trajectory revision")
        accepted=False
        if "redirect" in request:
            if (not isinstance(decision,dict) or decision.get("id")!=request["id"]
                or decision.get("target")!=request["redirect"] or decision.get("status") not in ("accepted","rejected")):
                raise ValueError("Mismatched redirect decision")
            decision={**decision,"user":request.get("user",False)}
            accepted=decision["status"]=="accepted"
            if accepted:
                seam=float(decision["seam"])
                if not math.isfinite(seam) or not request["t"]<seam<duration:
                    raise ValueError("Unsafe redirect seam")
        elif decision is not None:
            raise ValueError("Unsolicited redirect")
        if revision!=s.revision+int(accepted):
            raise ValueError("Unexpected trajectory revision")
        if not accepted and s.duration is not None and (abs(duration-s.duration)>1e-7 or abs(distance-s.distance)>1e-6):
            raise ValueError("Changed trajectory")
        if t<=s.last_t or x<s.offset-1e-6 or (t==0 and x!=0):
            raise ValueError("Stale or reversed pose")
        if type(result.get("planted")) is not bool or (t in (0,duration) and not result["planted"]):
            raise ValueError("Invalid endpoint")
        if t==duration and abs(x-distance)>1e-6:raise ValueError("Invalid endpoint position")
        phase=result["phase"]
        if not all(p in PHASES for p in phase.split(" → ")):
            raise ValueError("Invalid phase")
        png=decode_frame(result)
        return t,duration,distance,x,phase,png,revision,decision

    def step(self,now,lo,hi,token):
        s=self.active
        if s is None:return None
        if token!=s.token or not lo<=min(s.origin,s.origin+s.direction*s.limit)<=max(s.origin,s.origin+s.direction*s.limit)<=hi or now-s.last_poll>1.2:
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
        t,duration,distance,x,phase,png,revision,decision=self.buffer
        s.phase=phase
        if s.started is not None and t>now-s.started+1e-6:return None
        self.buffer=None
        if s.started is None:s.started=now
        s.duration=duration;s.distance=distance;s.last_t=t;s.offset=x;s.revision=revision
        if decision is not None:self.last_decision=decision
        self.last_x=s.origin+s.direction*x
        done=t==duration
        frame=LiveFrame(s.mood,s.seed,self.serial,self.last_x,s.direction,phase,t,png,done,revision,decision,s.ambient)
        if done:
            self.active=None;self.redirect_target=None
            self.idle_due=now+self.rng.uniform(16,30)
            if not s.ambient:self.due=now+self.rng.uniform(65,125)
            self.worker.close();self.worker=None
        else:
            # Request the next time sample, skipping obsolete samples when busy.
            # Never enqueue a second render until the preceding PNG is consumed.
            if s.expressions:
                # Sample the next point on a stable 30Hz lattice. Skip a
                # missed sample, rather than introducing irregular pose steps.
                step=EXPRESSION_FRAME_TIME
                index=max(round(t/step)+1,math.floor((now-s.started)/step)+1)
                target=min(duration,index*step)
            else:
                target=min(duration,max(t+FRAME_TIME,now-s.started))
            self._request(now,target)
        return frame
