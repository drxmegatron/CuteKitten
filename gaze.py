"""Small offline gaze controller, adapted from the original Ginger pointer math."""
import math
import json
from motion import ART

try:
    PATCHES=json.loads((ART/"gaze.json").read_text(encoding="utf-8"))
except (OSError,ValueError):
    PATCHES={}

class Gaze:
    def __init__(self):
        self.x=self.y=0.
        self.last=None
        self.keys=(0,0)
        self.pointer=None
        self.moved_at=0.

    def step(self,now,dx=0,dy=0,enabled=True):
        if not enabled:
            self.x=self.y=0.;self.last=now;self.keys=(0,0);self.pointer=None
            return self.keys
        dt=.09 if self.last is None else max(.01,min(.2,now-self.last))
        self.last=now
        if self.pointer is None or math.hypot(dx-self.pointer[0],dy-self.pointer[1])>7:
            self.pointer=(dx,dy);self.moved_at=now
        interest=max(0.,min(1.,1-(now-self.moved_at-7)/4))
        dx*=interest;dy*=interest
        # Ginger's modest bounded gaze, now eased rather than instant.
        a=1-math.exp(-dt/.11)
        def bounded(v):return max(-1.,min(1.,v))
        self.x+=a*(bounded(dx/120)-self.x)
        self.y+=a*(bounded(dy/105)-self.y)
        def quant(v,old):
            # Small hysteresis avoids flicker at cell boundaries.
            if v > (.18 if old==1 else .30):return 1
            if v < (-.18 if old==-1 else -.30):return -1
            return 0
        self.keys=(quant(self.x,self.keys[0]),quant(self.y,self.keys[1]))
        return self.keys

def patch_info(clip,frame,gx,gy):
    if gx==gy==0:return None
    return PATCHES.get(clip,{}).get(str(frame),{}).get(f"{gx}_{gy}")

def display_clip(motion,key):
    return motion.sit_view if key=="sit" else key

def display_frame(motion,key,frame):
    # The scheduler owns the posture. Render its nested action if active.
    detail=motion.posture
    if detail.name and ((key=="sit" and detail.name.startswith("seat_")) or
                        (key=="sleep" and detail.name=="sleep_stir")):
        return detail.name,detail.frame
    return display_clip(motion,key),frame

def mirrored_box(box,direction,width=304):
    x,y,w,h=box
    return (x if direction>0 else width-x-w,y,w,h)
