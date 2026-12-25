"""Original lightweight toy, pointer and movement model.
Inspired by publicly documented OpenPets separation of movement/game state.
No OpenPets source or assets are included. All coordinates are desktop pixels.
"""
from dataclasses import dataclass
import math

def clamp(v,a,b):return max(a,min(b,v))

def approach_velocity(current,goal,dt,accel=300.):
    change=clamp(goal-current,-accel*dt,accel*dt)
    return current+change

def release_velocity(samples,now):
    """Recent pointer samples only. A held or stale release becomes a drop."""
    recent=[(t,x,y) for t,x,y in samples if now-.14<=t<=now]
    if len(recent)<2 or now-recent[-1][0]>.07:return 0.,0.
    a,b=recent[0],recent[-1];dt=b[0]-a[0]
    if dt<.025:return 0.,0.
    return clamp((b[1]-a[1])/dt,-440,440),clamp((b[2]-a[2])/dt,-310,170)

@dataclass(frozen=True)
class PlayFrame:
    clip:str
    index:int
    x:float
    direction:int
    ball_x:float
    ball_y:float
    done:bool=False

class ToyGame:
    """A physics-driven roll/chase/pounce game. One owner of coordinates.
    Existing jump artwork supplies a playful hop, not a fabricated pickup.
    A ball is only nudged after the pet actually reaches its contact zone.
    """
    def __init__(self,now,x,lo,hi,floor,rounds=2):
        if hi-lo<210:raise ValueError("Not enough room for a rolling toy.")
        self.start=self.last=now
        self.lo,self.hi,self.floor=lo,hi,floor
        self.x=clamp(x,lo,hi);self.direction=1 if hi-self.x>=self.x-lo else -1
        self.ball=clamp(self.x+self.direction*145,lo-60,hi+60)
        self.vball=self.direction*110.;self.v=0.;self.gait=0.
        self.stage="chase";self.phase=now;self.rounds=rounds;self.hits=0
        self.ball_lift=0.;self.hop=0.;self.done=False
    def rebase(self,lo,hi,floor,offset=0.):
        if hi-lo<210:return False
        self.x=clamp(self.x+offset,lo,hi)
        self.ball=clamp(self.ball+offset,lo-60,hi+60)
        self.lo,self.hi,self.floor=lo,hi,floor
        return True
    def step(self,now,clips):
        dt=clamp(now-self.last,0.,.10);self.last=now
        if now-self.start>25:self.done=True
        # Ball has independent inertia and rebounds gently at screen/ledge ends.
        if self.stage in ("chase","settle"):
            self.ball+=self.vball*dt
            for edge,sign in ((self.lo-60,1),(self.hi+60,-1)):
                if (self.ball-edge)*sign<0:
                    self.ball=edge;self.vball=sign*abs(self.vball)*.62
            self.vball*=math.exp(-dt*1.45)
        if self.hop>0:
            self.hop=max(0.,self.hop-dt)
        self.ball_lift=21*math.sin(math.pi*self.hop/.44) if self.hop else 0
        if self.stage=="chase" and not self.done:
            delta=self.ball-self.x
            # Contact is forward of centre; avoid pursuing through the toy.
            face=1 if delta>=0 else -1
            target=clamp(self.ball-face*66,self.lo,self.hi)
            error=target-self.x
            goal=math.copysign(min(111.,math.sqrt(2*300*abs(error))),error) if abs(error)>2 else 0.
            self.v=approach_velocity(self.v,goal,dt)
            step=self.v*dt
            if abs(step)>abs(error) and step*error>=0:self.v=0.;step=error
            old=self.x;self.x=clamp(self.x+step,self.lo,self.hi)
            moved=self.x-old
            self.gait+=abs(moved)/57.1
            if abs(moved)>.15:self.direction=1 if moved>0 else -1
            if abs(error)<7 and abs(self.v)<22 and abs(self.ball-self.x)<=86:
                self.direction=face;self.stage="pounce";self.phase=now;self.vball=0.;self.v=0.
        elif self.stage=="pounce" and not self.done:
            age=now-self.phase
            if age>=clips["jump"]["len"]:
                # Check contact again, especially after a window has changed.
                if abs(self.ball-self.x)<=86:
                    self.hits+=1
                    if self.hits>=self.rounds:
                        self.stage="settle";self.phase=now
                        self.vball=self.direction*175.;self.hop=.44
                    else:
                        # Kick away from the nearest edge to keep play reachable.
                        side=1 if self.hi-self.x>self.x-self.lo else -1
                        # Direction of the kick can rebound immediately at a boundary.
                        self.vball=side*345.;self.hop=.44
                        self.stage="chase";self.phase=now
                else:self.stage="chase";self.phase=now
        if self.stage=="settle" and now-self.phase>=.85:self.done=True
        if self.stage=="pounce":
            clip="jump";index=min(clips[clip]["n"]-1,int(max(0,now-self.phase)*clips[clip]["fps"]))
        else:
            clip="walk" if abs(self.v)>7 else "idle"
            index=int((self.gait if clip=="walk" else now-self.start)*clips[clip]["fps"])%clips[clip]["n"]
        return PlayFrame(clip,index,self.x,self.direction,self.ball,self.floor-13-self.ball_lift,self.done)
