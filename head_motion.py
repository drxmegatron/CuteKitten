"""Silver Kitten two-axis head prototype, standard Python/Tk only."""
import json
import math
from pathlib import Path

ART=Path(__file__).resolve().parent/'head_art'
W,H=304,240
KEY='#ff00ff'
YAW_MIN,YAW_MAX=-30.,90.
PITCH_MIN,PITCH_MAX=-40.,40.
YAW_STEP,PITCH_STEP=3,2

def clamp(v,a,b):return min(b,max(a,v))

def quant(v,old):
    if v>(.18 if old==1 else .30):return 1
    if v<(-.18 if old==-1 else -.30):return -1
    return 0

class HeadMotion:
    """Independent continuous head and small gaze control, with bounded rates."""
    def __init__(self):
        self.yaw=self.pitch=self.eye_x=self.eye_y=0.
        self.last=None
        self.yaw_v=self.pitch_v=0.
        self.gaze=(0,0)
        self.pointer=None
        self.moved_at=None
    def update(self,now,target_yaw,target_pitch,eye_x=0.,eye_y=0.):
        dt=1/30 if self.last is None else clamp(now-self.last,0.,.1)
        self.last=now
        # Critically damped motion: continuous velocity through target changes.
        self.yaw,self.yaw_v=self.spring(self.yaw,self.yaw_v,clamp(target_yaw,YAW_MIN,YAW_MAX),dt,105.,YAW_MIN,YAW_MAX)
        self.pitch,self.pitch_v=self.spring(self.pitch,self.pitch_v,clamp(target_pitch,PITCH_MIN,PITCH_MAX),dt,70.,PITCH_MIN,PITCH_MAX)
        b=1-math.exp(-dt/.08)
        self.eye_x+=b*(clamp(eye_x,-1.,1.)-self.eye_x)
        self.eye_y+=b*(clamp(eye_y,-1.,1.)-self.eye_y)
        self.gaze=(quant(self.eye_x,self.gaze[0]),quant(self.eye_y,self.gaze[1]))
        return round(self.yaw/YAW_STEP),round(self.pitch/PITCH_STEP),*self.gaze
    @staticmethod
    def spring(pos,vel,target,dt,rate,lo,hi):
        omega=10.
        # Limit distance of spring target to produce a bounded peak speed.
        goal=pos+clamp(target-pos,-rate*.27,rate*.27)
        e=pos-goal;c=vel+omega*e;d=math.exp(-omega*dt)
        q=goal+(e+c*dt)*d
        v=(vel-omega*c*dt)*d
        q=clamp(q,lo,hi);v=clamp(v,-rate,rate)
        if (q==lo and v<0) or (q==hi and v>0):v=0.
        if abs(q-target)<.07 and abs(v)<.4:q,v=target,0.
        return q,v
    def pointer_target(self,now,dx,dy):
        """Near pointer -> eyes, far pointer -> head + residual gaze.
        Stationary targets gradually lose attention after eight seconds."""
        if self.pointer is None or math.hypot(dx-self.pointer[0],dy-self.pointer[1])>4:
            self.pointer=(dx,dy);self.moved_at=now
        idle=max(0,now-self.moved_at)
        interest=clamp(1-(idle-8)/3,0.,1.)
        distance=math.hypot(dx,dy)
        # Smooth dead zone around the face, rather than violently snapping.
        w=clamp((distance-55)/90,0.,1.);w=w*w*(3-2*w)
        yaw=clamp(90*math.tanh(dx/115)*w,YAW_MIN,YAW_MAX)
        pitch=clamp(-40*math.tanh(dy/80)*w,PITCH_MIN,PITCH_MAX)
        ex=clamp((dx-yaw*1.15)/48,-1,1)
        ey=clamp((dy+pitch*1.8)/45,-1,1)
        return yaw*interest,pitch*interest,ex*interest,ey*interest
    @staticmethod
    def demo_target(t):
        # Horizontal, vertical, diagonal sweeps, then small independent gaze.
        keys=[(0,0,0,0,0),(1,0,0,0,0),(2.4,0,40,0,-.7),
              (3.3,0,40,0,0),(4.8,0,-40,0,.7),(5.7,0,-40,0,0),
              (7,0,0,0,0),(8.7,80,35,.7,-.5),(9.6,80,35,0,0),
              (11.2,65,-35,.4,.5),(12.1,65,-35,0,0),
              (13.7,-27,-35,-.5,.5),(14.6,-27,-35,0,0),
              (16.2,-27,35,-.5,-.5),(17,-27,35,0,0),
              (18.4,0,0,0,0),(19,0,0,1,0),(20,0,0,-1,0),
              (21,0,0,0,-1),(22,0,0,0,1),(23,0,0,0,0)]
        t=t%23
        for a,b in zip(keys,keys[1:]):
            if t<=b[0]:
                u=clamp((t-a[0])/(b[0]-a[0]),0,1);u=u*u*(3-2*u)
                return tuple(x+(y-x)*u for x,y in zip(a[1:],b[1:]))
        return (0,0,0,0)

