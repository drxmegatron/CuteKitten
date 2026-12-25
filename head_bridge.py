"""Render selection for the unchanged 6.4.3 pose library.

The original full-body scheduler remains authoritative. Only compatible
front-facing seated look/breathe phases may use the head library.
"""
import json
from head_motion import HeadMotion, ART as HEAD_ART
from motion import CLIPS
PATCHES=json.loads((HEAD_ART/'gaze.json').read_text(encoding='utf-8'))
ELIGIBLE=('seat_front_breathe','seat_front_look')
NEUTRAL=(0,0,0,0)
class HeadBridge:
    def __init__(self):
        self.model=HeadMotion()
        self.phase=None
        self.direction=None
        self.fixed=None
        self.fixed_until=0.
    def reset(self):
        self.model=HeadMotion();self.phase=None;self.direction=None
    def select(self,now,clip,phase_start,direction,dx,dy,allowed,remaining=None):
        """Return (pose key, gaze x/y, refresh seconds) or None.
        Deactivate before other sprites take over. All art is pre-baked.
        """
        if self.fixed is not None and now>=self.fixed_until:self.fixed=None
        if not allowed or clip not in ELIGIBLE:
            if self.phase is not None:self.reset()
            return None
        if self.direction!=direction:
            self.reset();self.direction=direction
        # Adjacent compatible phases may continue current movement.
        self.phase=clip
        if self.fixed is not None:
            target=self.fixed
        elif dx is None:
            target=NEUTRAL
        else:
            target=self.model.pointer_target(now,dx,dy)
        # Ease back to neutral before posture finishes, so next action
        # retains the existing animation rather than cutting from an extreme.
        tail=phase_start+CLIPS[clip]['len']-now
        if remaining is not None:tail=min(tail,remaining)
        if tail<1.3:target=NEUTRAL
        y,p,gx,gy=self.model.update(now,*target)
        # Neutral body frame is already in the source seated library.
        # Preserve old breathing/blinking whenever no motion is requested.
        if (y,p,gx,gy)==NEUTRAL and all(abs(t)<.01 for t in target):
            return None
        key=f'{y}_{p}'
        moving=(abs(self.model.yaw-target[0])>2 or abs(self.model.pitch-target[1])>1
                or abs(self.model.yaw_v)>1 or abs(self.model.pitch_v)>1)
        return key,gx,gy,.02 if moving else .066
