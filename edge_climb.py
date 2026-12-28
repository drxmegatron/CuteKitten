"""Screen-edge climbing controller: opt-in, paired pose/position, fail closed.
No window input or artificial desktop platforms. Window transfer is explicit opt-in.
"""
from dataclasses import dataclass
from pathlib import Path
import base64,math,struct
from desktop_world import HALF,FOOT,surfaces_from_rects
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
CREST,WALK=3.2,4.32
JUMP_WALK,JUMP_PREP,JUMP_RECOVER,JUMP_APEX,JUMP_GRAVITY,JUMP_STEP,JUMP_TRAVEL=2.4,.86,.72,42,1500,103,310
Y_OFFSETS=(0,-21,-34,-40,-39,-48,-60,-70,-80,-105,-120,-125,-130,-160,-175,-188,-191)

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

def ledge_plans(w,rects,side=None,*,perch=None):
    """Validate the full climb corridor from the floor or a supported perch."""
    l,t,r,b=w.work;floor=perch.top if perch else w.ground.top;options=[]
    surfaces=surfaces_from_rects(rects,w.work)
    for rect in rects:
        height=floor-rect.top;ascent=height-191
        cycles=max(3,min(12,round(ascent/STRIDE)))
        if not 23<=ascent/(cycles*.58)<=33 or rect.bottom<floor-20 or rect.top<t+FOOT+5:continue
        for direction in (-1,1):
            if side is not None and direction!=side:continue
            wall=rect.left if direction>0 else rect.right
            x=wall-direction*148;end=wall+direction*155
            if perch and (not perch.contains(x) or rect.bottom<floor):continue
            if not w.ground.contains(x):continue
            dest=next((p for p in surfaces if p.id==rect.id and p.contains(end)),None)
            if not dest:continue
            bounds=(min(x,end)-HALF,rect.top-FOOT,max(x,end)+HALF,floor+4)
            if bounds[0]<l or bounds[2]>r or any(p.id!=rect.id and overlaps(bounds,(p.left,p.top,p.right,p.bottom)) for p in rects):continue
            options.append((abs(w.x-x),rect,dest,direction,cycles,x,height))
    return options

def ledge_plan(w,rects,side=None):
    return min(ledge_plans(w,rects,side),key=lambda p:p[0],default=None)

def ledge_duration(cycles):return MOUNT+cycles*CYCLE+CREST+WALK

def ledge_expected(t,cycles,height):
    up=cycles*CYCLE;ascent=height-191
    def smooth(v):
        v=max(0,min(1,v));return v*v*(3-2*v)
    if t<MOUNT:return "mount",0.,0.
    if t<MOUNT+up:
        # Same contact clock as the ordinary climb, with calibrated stride.
        return "ascend",expected_rise(t,cycles)*ascent/(cycles*STRIDE),0.
    if t<MOUNT+up+CREST:
        local=t-MOUNT-up;u=max(0,min(16,local/.2));i=min(15,math.floor(u))
        dy=Y_OFFSETS[i]+(Y_OFFSETS[i+1]-Y_OFFSETS[i])*(u-i)
        dx=200*smooth(local/CREST)+12*math.sin(math.pi*max(0,min(1,local/.8)))**2
        return "crest",ascent-dy,dx
    u=max(0,min(6,(t-MOUNT-up-CREST)/.72))
    progress=u*u*(.5-u)/.25**2 if u<.25 else 6-(6-u)**2*(.5-(6-u))/.25**2 if u>5.75 else u
    return "topwalk",height,200+103*progress/6

def jump_flight_time(height):
    return (math.sqrt(2*JUMP_GRAVITY*JUMP_APEX)+math.sqrt(2*JUMP_GRAVITY*(JUMP_APEX+height)))/JUMP_GRAVITY

def jump_duration(height):return JUMP_WALK+JUMP_PREP+jump_flight_time(height)+JUMP_RECOVER

def jump_expected(t,height):
    if t<JUMP_WALK:
        u=max(0,min(6,t/JUMP_WALK*6))
        progress=u*u*(.5-u)/.25**2 if u<.25 else 6-(6-u)**2*(.5-(6-u))/.25**2 if u>5.75 else u
        return "edgewalk",height,JUMP_STEP*progress/6
    if t<JUMP_WALK+JUMP_PREP:return "prepare",height,JUMP_STEP
    tau=t-JUMP_WALK-JUMP_PREP;flight=jump_flight_time(height)
    if t<JUMP_WALK+JUMP_PREP+flight:
        return "flight",height+math.sqrt(2*JUMP_GRAVITY*JUMP_APEX)*tau-.5*JUMP_GRAVITY*tau*tau,JUMP_STEP+(JUMP_TRAVEL-JUMP_STEP)*tau/flight
    return "landing",0.,JUMP_TRAVEL

def jump_plans_from(w,rects,source,x):
    """Pure return-route check, also usable for a hypothetical climb arrival."""
    if not source or source.id==0:return []
    l,t,r,b=w.work;floor=w.ground.top;height=floor-source.top
    if not 160<=height<=540 or source.top<t+FOOT+JUMP_APEX+4:return []
    if source not in surfaces_from_rects(rects,w.work):return []
    options=[]
    for rect in rects:
        if rect.id!=source.id or rect.top!=source.top:continue
        for side in (-1,1):
            wall=rect.right if side>0 else rect.left
            start=wall-side*155;end=start+side*JUMP_TRAVEL
            if not source.contains(start) or not w.ground.contains(end):continue
            bounds=(min(start,end)-HALF,source.top-FOOT-JUMP_APEX,max(start,end)+HALF,floor+4)
            if bounds[0]<l or bounds[2]>r or any(p.id!=rect.id and overlaps(bounds,(p.left,p.top,p.right,p.bottom)) for p in rects):continue
            options.append((abs(x-start),rect,source,side,start,height))
    return options

def jump_plan(w,rects):
    if w.flight:return None
    return min(jump_plans_from(w,rects,w.support,w.x),key=lambda p:p[0],default=None)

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
    target:object=None
    destination:object=None
    height:float=0
    autonomous:bool=False
    return_geometry:tuple|None=None
    perch:object=None

@dataclass(frozen=True)
class Frame:
    serial:int
    t:float
    rise:float
    phase:str
    png:bytes
    done:bool
    dx:float=0

class EdgeClimber:
    def __init__(self,now,worker_factory=None):
        self.factory=worker_factory or (lambda:RigWorker(["node",str(WORKER)]))
        self.active=None;self.worker=None;self.pending=None;self.buffer=None;self.serial=0
        self.due=now+90
        self.window_due=now+35

    def start(self,w,rects,side,now,token,cycles=6,style="step"):
        if style not in ("step","hop") or self.active or w.flight or not w.support or w.support.id!=0 or not edge_clear(w.work,rects,side,cycles):return False
        x=w.ground.lo if side<0 else w.ground.hi
        self.active=Scene(side,cycles,w.work,x,w.ground.top,token,now,style=style,last_poll=now)
        return True

    def start_ledge(self,w,rects,side,now,token,*,target=None,autonomous=False,perch=None):
        if self.active or w.flight or not w.support:return False
        if perch is None:
            if w.support.id!=0:return False
        elif not autonomous or w.support!=perch or perch not in w.surfaces or perch.id>=0:
            return False
        options=ledge_plans(w,rects,side,perch=perch)
        if target is not None:options=[p for p in options if p[1]==target]
        plan=min(options,key=lambda p:p[0],default=None)
        if not plan:return False
        if autonomous and not jump_plans_from(w,rects,plan[2],plan[5]+plan[3]*303):return False
        _,rect,dest,side,cycles,x,height=plan
        if perch:
            # Collision substeps interpolate the crossing a fraction of a pixel
            # before the analytic endpoint. Align without taking a walking step.
            if abs(w.x-x)>.25:return False
            w.x=x
        self.active=Scene(side,cycles,w.work,x,w.y,token,now,style="ledge",last_poll=now,target=rect,destination=dest,height=height,autonomous=autonomous,return_geometry=tuple(rects) if autonomous else None,perch=perch)
        return True

    def start_jump(self,w,rects,now,token,*,autonomous=False):
        if self.active:return False
        plan=jump_plan(w,rects)
        if not plan:return False
        _,rect,source,side,x,height=plan
        self.active=Scene(side,3,w.work,x,w.ground.top,token,now,style="ledgejump",last_poll=now,target=rect,destination=source,height=height,rise=height,autonomous=autonomous)
        return True

    def scene_duration(self):
        s=self.active
        return jump_duration(s.height) if s.style=="ledgejump" else ledge_duration(s.cycles) if s.style=="ledge" else duration(s.cycles)

    def valid(self,w,rects,token,now):
        s=self.active
        if not s or token!=s.token or w.work!=s.work or now-s.last_poll>1.5:return False
        if s.style in ("ledge","ledgejump"):
            # Validate the exact planned window, not a newly selected substitute.
            # Other candidates must not hide the originally selected one.
            if not any(p==s.target for p in rects):return False
            l,t,r,b=s.work;end=s.x+s.side*(JUMP_TRAVEL if s.style=="ledgejump" else 303)
            bounds=(min(s.x,end)-HALF,s.target.top-FOOT-(JUMP_APEX if s.style=="ledgejump" else 0),max(s.x,end)+HALF,s.floor+4)
            if any(p.id!=s.target.id and overlaps(bounds,(p.left,p.top,p.right,p.bottom)) for p in rects):return False
            if s.destination not in surfaces_from_rects(rects,w.work):return False
            if s.autonomous and s.style=="ledge" and s.return_geometry!=tuple(rects):
                if not jump_plans_from(w,rects,s.destination,s.x+s.side*303):return False
                s.return_geometry=tuple(rects)
        elif not edge_clear(w.work,rects,s.side,s.cycles):return False
        if s.stage=="approach":
            expected=s.destination if s.style=="ledgejump" else s.perch or w.ground
            return bool(w.support==expected and not w.flight and now-s.issued<30)
        return not w.flight and (s.style in ("ledge","ledgejump") or abs(w.x-s.x)<=2)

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
        if s.style in ("ledge","ledgejump"):request["height"]=s.height
        self.pending=(request,now);self.worker.submit(request)

    def _validate(self,r,req):
        s=self.active;D=self.scene_duration()
        if not isinstance(r,dict) or r.get("error") or r.get("id")!=req["id"] or r.get("cycles")!=s.cycles or r.get("style","step")!=s.style:raise ValueError("Climb response mismatch")
        t=float(r["t"]);d=float(r["duration"]);rise=float(r["rise"]);phase=r["phase"]
        if not all(map(math.isfinite,(t,d,rise))) or abs(d-D)>1e-7 or abs(t-min(req["t"],D))>1e-7 or not 0<=rise<=(s.height+JUMP_APEX if s.style=="ledgejump" else s.height if s.style=="ledge" else s.cycles*STRIDE)+1e-6 or t<=s.last_t:
            raise ValueError("Invalid climb trajectory")
        dx=0.
        if s.style in ("ledge","ledgejump"):
            expected,erise,edx=jump_expected(t,s.height) if s.style=="ledgejump" else ledge_expected(t,s.cycles,s.height)
            dx=float(r["dx"])
            if r.get("height")!=s.height or not math.isfinite(dx) or phase!=expected or abs(dx-edx)>1e-5 or abs(rise-erise)>1e-5:
                raise ValueError("Invalid ledge trajectory")
        else:
            if phase not in ("mount","ascend","pause","descend","dismount"):raise ValueError("Invalid climb phase")
            up=s.cycles*CYCLE
            expected="mount" if t<MOUNT else "dismount" if t>D-MOUNT else "ascend" if t<MOUNT+up else "pause" if t<MOUNT+up+PAUSE else "descend"
            if phase!=expected or abs(rise-expected_rise(t,s.cycles))>1e-5:
                raise ValueError("Invalid climb phase displacement")
            if phase=="ascend" and rise+1e-6<s.rise or phase=="descend" and rise>s.rise+1e-6:raise ValueError("Wrong climb direction")
        planted=r["planted"]
        if type(planted) is not int:raise ValueError("Lost wall grip")
        if s.style=="ledgejump":
            if phase=="flight":
                if planted!=0:raise ValueError("Invalid airborne contact")
            elif phase=="edgewalk":
                if not 3<=planted<=4:raise ValueError("Invalid approach contact")
            elif phase=="prepare":
                if planted!=(4 if t-JUMP_WALK<.52 else 2):raise ValueError("Invalid launch contact")
            elif phase=="landing":
                if planted!=(2 if t-JUMP_WALK-JUMP_PREP-jump_flight_time(s.height)<.16 else 4):raise ValueError("Invalid landing contact")
        elif s.style=="hop" and phase=="mount" and HOP_LAUNCH<=t<HOP_SECOND_GRIP:
            # Zero support is valid only in the bounded launch; one grip
            # is valid only until the second forepaw catches the edge.
            if planted!=(0 if t<HOP_GRIP else 1):raise ValueError("Invalid hop contact")
        elif not 2<=planted<=4 or phase in ("ascend","pause","descend","topwalk") and planted<3:
            raise ValueError("Lost wall grip")
        encoded=r["png"]
        if not isinstance(encoded,str) or not 32<=len(encoded)<=400000:raise ValueError("Invalid image size")
        png=base64.b64decode(encoded,validate=True)
        if png[:16]!=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or len(png)<24 or struct.unpack(">II",png[16:24])!=(W,H):raise ValueError("Invalid image dimensions")
        return Frame(req["id"],t,rise,phase,png,abs(t-D)<1e-7,dx)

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
            self._request(now,min(self.scene_duration(),index*FRAME))
        return frame

    def cancel(self,now,w=None):
        s=self.active;self.active=None;self.pending=self.buffer=None
        if self.worker:self.worker.close();self.worker=None
        self.due=now+95
        if s and s.style in ("ledge","ledgejump"):
            self.window_due=max(self.window_due,now+95)
            if w and s.autonomous:w.next_explore=max(w.next_explore,now+35)
        if w and s and s.stage=="climbing" and not w.flight:
            if s.rise>1 or s.perch:w.drop(now,w.x,w.y)
            else:w.snap_ground()

    def finish(self,now,w):
        s=self.active
        self.cancel(now)
        if s and s.style=="ledge":
            w.x=s.x+s.side*303;w.y=s.destination.top
            w.support=w.last_surface=s.destination;w.flight=None
        elif s and s.style=="ledgejump":
            w.x=s.x+s.side*JUMP_TRAVEL;w.snap_ground()
        else:w.snap_ground()
        self.due=now+120;w.next_explore=now+35
        if s and s.style in ("ledge","ledgejump"):self.window_due=max(self.window_due,now+120)
