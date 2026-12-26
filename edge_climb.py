"""Screen-edge climbing controller: opt-in, paired pose/position, fail closed.
No window input, no artificial desktop platforms, no real window-side climbs yet.
"""
from dataclasses import dataclass
from pathlib import Path
import base64,math,struct
from desktop_world import HALF,FOOT
from exploration import overlaps
from live_rig import RigWorker
WORKER=Path(__file__).parent/"tools"/"edge_climb_worker.cjs"
FRAME=1/30
POLL=.012
STRIDE=28*.58
CYCLE=.82
MOUNT=2.55
PAUSE=.45
HOP_LAUNCH,HOP_GRIP,HOP_SECOND_GRIP=1.12,1.45,1.58
W,H=304,240

def duration(cycles):return 2*MOUNT+2*cycles*CYCLE+PAUSE

def expected_rise(t,cycles):
    D=duration(cycles);up=cycles*CYCLE
    if t<MOUNT or t>D-MOUNT:return 0.
    if t<MOUNT+up:local=t-MOUNT
    elif t<MOUNT+up+PAUSE:return cycles*STRIDE
    else:local=D-MOUNT-t
    edge=.16;local=max(0.,min(up,local))
    def ease(x):return x*x*(2*edge-x)/(edge*edge)
    clock=ease(local) if local<edge else up-ease(up-local) if local>up-edge else local
    return STRIDE*clock/CYCLE

def edge_clear(work,rects,side,cycles):
    l,t,r,b=work
    height=cycles*STRIDE
    if not 3<=cycles<=8 or side not in (-1,1) or r-l<W+10 or b-t<FOOT+height+8:return False
    # Full original overlay footprint, including the rotated body and tail.
    bounds=(l,b-4-FOOT-height,l+W,b) if side<0 else (r-W,b-4-FOOT-height,r,b)
    return not any(overlaps(bounds,(p.left,p.top,p.right,p.bottom)) for p in rects)

@dataclass
class Scene:
    side:int
    cycles:int
    work:tuple
    x:float
    floor:float
    token:int
    issued:float
    style:str="step"
    stage:str="approach"
    started:float|None=None
    last_poll:float=0
    last_t:float=-1
    rise:float=0

@dataclass(frozen=True)
class Frame:
    serial:int
    t:float
    rise:float
    phase:str
    png:bytes
    done:bool

class EdgeClimber:
    def __init__(self,now,worker_factory=None):
        self.factory=worker_factory or (lambda:RigWorker(["node",str(WORKER)]))
        self.active=None;self.worker=None;self.pending=None;self.buffer=None;self.serial=0
        self.due=now+90

    def start(self,w,rects,side,now,token,cycles=6,style="step"):
        if style not in ("step","hop") or self.active or w.flight or not w.support or w.support.id!=0 or not edge_clear(w.work,rects,side,cycles):return False
        x=w.ground.lo if side<0 else w.ground.hi
        self.active=Scene(side,cycles,w.work,x,w.ground.top,token,now,style=style,last_poll=now)
        return True

    def valid(self,w,rects,token,now):
        s=self.active
        if not s or token!=s.token or w.work!=s.work or now-s.last_poll>1.5 or not edge_clear(w.work,rects,s.side,s.cycles):return False
        if s.stage=="approach":return bool(w.support and w.support.id==0 and not w.flight and now-s.issued<30)
        return not w.flight and abs(w.x-s.x)<=2

    def limit_walk(self,w,dx):
        s=self.active
        if not s or s.stage!="approach":return 0.
        remaining=s.x-w.x
        return max(0,min(dx,remaining)) if remaining>=0 else min(0,max(dx,remaining))

    def mount(self,now,w):
        s=self.active
        if not s or s.stage!="approach" or abs(w.x-s.x)>1e-6:return False
        s.stage="climbing";s.last_poll=now;self.worker=self.factory()
        self._request(now,0.)
        return True

    def _request(self,now,t):
        self.serial+=1;s=self.active
        request=dict(op="climb",id=self.serial,cycles=s.cycles,t=t,style=s.style)
        self.pending=(request,now);self.worker.submit(request)

    def _validate(self,r,req):
        s=self.active;D=duration(s.cycles)
        if not isinstance(r,dict) or r.get("error") or r.get("id")!=req["id"] or r.get("cycles")!=s.cycles or r.get("style","step")!=s.style:raise ValueError("Climb response mismatch")
        t=float(r["t"]);d=float(r["duration"]);rise=float(r["rise"]);phase=r["phase"]
        if not all(map(math.isfinite,(t,d,rise))) or abs(d-D)>1e-7 or abs(t-min(req["t"],D))>1e-7 or not 0<=rise<=s.cycles*STRIDE+1e-6 or t<=s.last_t:
            raise ValueError("Invalid climb trajectory")
        if phase not in ("mount","ascend","pause","descend","dismount"):raise ValueError("Invalid climb phase")
        up=s.cycles*CYCLE
        expected="mount" if t<MOUNT else "dismount" if t>D-MOUNT else "ascend" if t<MOUNT+up else "pause" if t<MOUNT+up+PAUSE else "descend"
        if phase!=expected or abs(rise-expected_rise(t,s.cycles))>1e-5:
            raise ValueError("Invalid climb phase displacement")
        if phase=="ascend" and rise+1e-6<s.rise or phase=="descend" and rise>s.rise+1e-6:raise ValueError("Wrong climb direction")
        planted=r["planted"]
        if type(planted) is not int:raise ValueError("Lost wall grip")
        if s.style=="hop" and phase=="mount" and HOP_LAUNCH<=t<HOP_SECOND_GRIP:
            # Zero support is valid only in the bounded launch; one grip
            # is valid only until the second forepaw catches the edge.
            if planted!=(0 if t<HOP_GRIP else 1):raise ValueError("Invalid hop contact")
        elif not 2<=planted<=4 or phase in ("ascend","pause","descend") and planted<3:
            raise ValueError("Lost wall grip")
        encoded=r["png"]
        if not isinstance(encoded,str) or not 32<=len(encoded)<=400000:raise ValueError("Invalid image size")
        png=base64.b64decode(encoded,validate=True)
        if png[:16]!=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or len(png)<24 or struct.unpack(">II",png[16:24])!=(W,H):raise ValueError("Invalid image dimensions")
        return Frame(req["id"],t,rise,phase,png,abs(t-D)<1e-7)

    def step(self,now):
        s=self.active
        if not s or s.stage!="climbing":return None
        s.last_poll=now
        if self.buffer is None:
            req,sent=self.pending;r=self.worker.poll()
            if r is None:
                if now-sent>(5 if s.started is None else 1.5):raise TimeoutError("Climb renderer timed out")
                return None
            self.buffer=self._validate(r,req);self.pending=None
        frame=self.buffer
        if s.started is not None and frame.t>now-s.started+1e-6:return None
        self.buffer=None
        if s.started is None:s.started=now
        s.last_t=frame.t;s.rise=frame.rise
        if not frame.done:
            # Regular sample spacing; cap frame skips rather than teleporting
            # across a long renderer stall.
            elapsed=now-s.started
            index=max(round(frame.t/FRAME)+1,min(round(frame.t/FRAME)+3,math.floor(elapsed/FRAME)+1))
            self._request(now,min(duration(s.cycles),index*FRAME))
        return frame

    def cancel(self,now,w=None):
        s=self.active;self.active=None;self.pending=self.buffer=None
        if self.worker:self.worker.close();self.worker=None
        self.due=now+95
        if w and s and s.stage=="climbing" and not w.flight:
            if s.rise>1:w.drop(now,w.x,w.y)
            else:w.snap_ground()

    def finish(self,now,w):
        self.cancel(now)
        w.snap_ground();self.due=now+120;w.next_explore=now+35
