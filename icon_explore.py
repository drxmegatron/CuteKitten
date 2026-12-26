"""Stage 17: short, reversible stepping-stone excursions using actual physics."""
from math import sqrt
from desktop_world import IconPerch, AIR_CLEARANCE, GRAVITY, clamp
from intelligent_explore import Journey, Waypoint, zone

MAX_RISE=175
MAX_SIDE=225
MAX_HOPS=3
ENERGY=65
FOOD=45

def center(p):return (p.lo+p.hi)/2

def arc_clear(w,rects,x,y,tx,target,*,source=None):
    dy=target.top-y
    transfer = source is not None and (source.id > 0 or target.id > 0)
    if abs(dy)>MAX_RISE or abs(tx-x)>(340 if transfer else MAX_SIDE):return False
    apex=max(w.work[1]+AIR_CLEARANCE,min(y,target.top)-65)
    if apex>=min(y,target.top)-4:return False
    vy=-sqrt(2*GRAVITY*(y-apex))
    duration=(-vy+sqrt(max(0,vy*vy+2*GRAVITY*dy)))/GRAVITY
    if not .25<=duration<=1.8:return False
    # Continuous swept conservative visual footprint; small time slices are
    # expanded by the motion across the slice, including near the apex.
    for i in range(25):
        u=duration*i/24
        px=x+(tx-x)*u/duration;py=y+vy*u+.5*GRAVITY*u*u
        pad=abs(tx-x)/24+2;vpad=(abs(vy)+GRAVITY*duration)*duration/24+2
        box=(px-105-pad,py-173-vpad,px+105+pad,py+vpad)
        for r in rects:
            if transfer and r.id in (source.id,target.id):
                if r.left < px < r.right and py > r.top + 1:return False
            elif box[0]<r.right and box[2]>r.left and box[1]<r.bottom and box[3]>r.top:
                return False
    # Existing ledges could catch a descending arc before its intended target.
    for p in w.surfaces:
        if isinstance(p,IconPerch) or p==target or not apex<=p.top<target.top:continue
        cross=(-vy+sqrt(max(0,vy*vy+2*GRAVITY*(p.top-y))))/GRAVITY
        if 0<cross<duration and p.contains(x+(tx-x)*cross/duration):return False
    return True

def plan(w,rects,data,rng):
    if not w.support or w.support.id!=0 or w.flight or data['energy']<ENERGY or data['fullness']<FOOD:return None
    icons=[p for p in w.surfaces if isinstance(p,IconPerch)]
    # Find a short upward chain. Each edge is checked in BOTH directions,
    # so returning down the same stones never depends on a speculative drop.
    # Keep search bounded: at most 48*48*3 edge checks, memoized.
    options=[];cache={}
    def both(a,x,b,tx):
        k=(a,x,b,tx)
        if k not in cache:cache[k]=arc_clear(w,rects,x,a.top,tx,b) and arc_clear(w,rects,tx,b.top,x,a)
        return cache[k]
    def visit(path,launch,cost):
        p=path[-1];x=center(p);z=zone(w.work,x,p.top)
        score=2*len(path)+(w.ground.top-p.top)/180+2/(1+.35*data['explore_visits'][z])-.002*cost+rng.uniform(0,.12)
        options.append((score,launch,tuple(path)))
        if len(path)>=MAX_HOPS:return
        for q in sorted((q for q in icons if 24<p.top-q.top<=MAX_RISE and abs(center(q)-x)<=MAX_SIDE),key=lambda q:abs(center(q)-x)+abs(p.top-q.top))[:6]:
            if both(p,x,q,center(q)):visit(path+[q],launch,cost+abs(center(q)-x))
    # Cap candidate expansion to 8 closest feasible first perches, then use
    # a deterministic bounded beam of reachable next levels.
    roots=sorted((p for p in icons if 24<=w.ground.top-p.top<=MAX_RISE),key=lambda p:abs(center(p)-w.x))[:8]
    for p in roots:
        launch=clamp(center(p)-65 if center(p)>w.x else center(p)+65,w.ground.lo,w.ground.hi)
        if abs(launch-w.x)>320 or not 24<=w.ground.top-p.top<=MAX_RISE:continue
        if both(w.ground,launch,p,center(p)):visit([p],launch,abs(launch-w.x))
    return max(options,key=lambda x:x[0],default=None)

class IconTrip(Journey):
    def clear(self,w,rects,source,x,target,tx):
        return arc_clear(w,rects,x,source.top,tx,target)

    def __init__(self,choice,w,now,token):
        super().__init__(None,now,token)
        _,self.launch,path=choice
        self.high=path[-1]
        self.stops=[(p,center(p)) for p in (*path,*reversed(path[:-1]))]+[(w.ground,self.launch)]
        self.index=0;self.prepare_at=None
        self.landed_at=None;self.completed_high=False;self.original_work=w.work;self.route_geometry=None
    def next(self,w,data,rng,now,token,rects=()):
        if token!=self.token or now>=self.deadline or w.work!=self.original_work:return 'abort',None
        if not w.support or w.flight:return 'wait',None
        if self.index==len(self.stops):return ('arrived',None) if now>=self.ready_at else ('wait',None)
        if any(p not in w.surfaces for p,x in self.stops[self.index:]):return 'abort',None
        if self.index==0 and abs(w.x-self.launch)>3:
            if w.support.id!=0:return 'abort',None
            if self.last_x is None or abs(w.x-self.last_x)>1:self.last_progress=now;self.last_x=w.x
            elif now-self.last_progress>5:return 'abort',None
            self.waypoint=Waypoint('walk',self.launch,w.support)
            return 'walk',self.waypoint
        if now<self.ready_at:return 'wait',None
        p,x=self.stops[self.index]
        # Geometry changes invalidate the *remaining return itinerary* as well
        # as the next hop. Never knowingly continue upward into a dead end.
        signature=(self.index,tuple(rects),tuple(w.surfaces))
        if signature!=self.route_geometry:
            sx,source=w.x,w.support
            for dest,tx in self.stops[self.index:]:
                if not self.clear(w,rects,source,sx,dest,tx):return 'abort',None
                sx,source=tx,dest
            self.route_geometry=signature
        if not self.clear(w,rects,w.support,w.x,p,x):return 'abort',None
        # Revalidate after the anticipation, before launch.
        if self.prepare_at is None:self.prepare_at=now
        if now-self.prepare_at<.38:return 'prepare',Waypoint('jump',x,p)
        return 'jump',Waypoint('jump',x,p)
    def launched(self,token):
        super().launched(token);self.prepare_at=None;self.landed_at=None
    def landed(self,now,w=None):
        super().landed(now);self.landed_at=now
        if w is None or self.index>=len(self.stops) or w.support!=self.stops[self.index][0]:
            self.deadline=now;return
        if w.support==self.high:self.completed_high=True
        self.index+=1
        self.ready_at=now+.65
