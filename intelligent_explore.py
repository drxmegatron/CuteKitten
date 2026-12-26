"""Stage 14B: curiosity, local spatial memory, and safe walk/jump journeys.
Regular graph edges execute separately from approved window adventures.
No input injection or window content access.
"""
from dataclasses import dataclass
from exploration import ExplorationMap
from desktop_world import clamp, IconPerch

MAX_SECONDS=48
MAX_REPLANS=16
WALK_TOL=3.0
GOAL_TOL=15.0

def zone(work,x,y):
    l,t,r,b=work
    return int(clamp((y-t)*3/max(1,b-t),0,2.999))*3+int(clamp((x-l)*3/max(1,r-l),0,2.999))

def remember(data,work,x,y,kind="explore_visits"):
    # Coarse anonymous regions only; do not persist window IDs or titles.
    a=list(data.get(kind,[0]*9))
    if len(a)!=9:a=[0]*9
    i=zone(work,x,y);a[i]=min(1000,a[i]+1);data[kind]=a

def mapping(w):
    if not w.support or w.flight:return None
    return ExplorationMap(w.work,[],w.x,w.y,w.support.id,platforms=[p for p in w.surfaces if not isinstance(p,IconPerch)],include_experimental=False)

def fingerprint(w):
    return (w.work,tuple((s.id,s.left,s.right,s.top,s.origin) for s in w.surfaces))

@dataclass(frozen=True)
class Goal:
    window:int
    relative_x:float
    zone:int

@dataclass(frozen=True)
class Waypoint:
    kind:str
    x:float
    surface:object

def goal_for(g,p):
    s=g.surfaces[p.surface]
    return Goal(s.id,p.x-(s.left if s.origin is None else s.origin),zone(g.work,p.x,p.y))

def path_score(g,p,path,data,rng):
    z=zone(g.work,p.x,p.y)
    visits=data.get("explore_visits",[0]*9)[z]
    fav=data.get("explore_favorites",[0]*9)[z]
    # Curious when energetic; seek acquainted/cuddled locations when tired.
    curiosity=max(.25,min(1.,data["energy"]/100))
    novelty=6*curiosity/(1+.35*visits)
    comfort=(1.5+3*(1-curiosity))*min(1.,fav/3)
    familiarity=min(1.2,visits*.10)*(1-curiosity)
    cost=sum(e.cost for e in path)
    height=max(0,g.points[g.origin].y-p.y)/220
    return novelty+comfort+familiarity+curiosity*height*.8-.32*cost+rng.uniform(0,.65)

def choose_goal(g,data,rng,exclude=None):
    if g is None or g.origin is None:return None
    paths=g.routes()
    start=g.points[g.origin]
    candidates=[]
    for i,path in paths.items():
        p=g.points[i]
        if p.window==exclude or not path or p.surface==start.surface:continue
        if not any(e.kind=="jump" for e in path):continue
        candidates.append((path_score(g,p,path,data,rng),p))
    return goal_for(g,max(candidates,key=lambda q:q[0])[1]) if candidates else None

# Stage 16: select only real, validated climbing corridors. Never execute a
# speculative graph edge (including desktop icons). The controller remains
# the authority on contacts, geometry, PNG frames and cancellation.
AUTO_RANGE=320
AUTO_CLIMB_ENERGY=65
AUTO_CLIMB_FOOD=45

def choose_window_climb(w,rects,data,rng):
    from edge_climb import ledge_plans,jump_plans_from
    if not w.support or w.support.id!=0 or w.flight or data["energy"]<AUTO_CLIMB_ENERGY or data["fullness"]<AUTO_CLIMB_FOOD:return None
    options=[]
    for plan in ledge_plans(w,rects):
        distance,rect,dest,side,cycles,x,height=plan
        if distance>AUTO_RANGE:continue
        end=x+side*303
        if not jump_plans_from(w,rects,dest,end):continue
        z=zone(w.work,end,dest.top)
        visits=data.get("explore_visits",[0]*9)[z]
        fav=data.get("explore_favorites",[0]*9)[z]
        score=6/(1+.35*visits)+min(2.,.6*fav)+.8*height/420-.006*distance-.10*cycles+rng.uniform(0,.25)
        options.append((score,plan))
    return max(options,key=lambda item:item[0])[1] if options else None


class Journey:
    def __init__(self,goal,now,token):
        self.goal=goal;self.deadline=now+MAX_SECONDS;self.token=token
        self.waypoint=None;self.geometry=None;self.replans=0;self.retargeted=False
        self.jumps=0;self.reason="exploring";self.last_progress=now;self.last_x=None;self.ready_at=now

    @classmethod
    def begin(cls,w,data,rng,now,token):
        g=mapping(w);goal=choose_goal(g,data,rng)
        return cls(goal,now,token) if goal else None

    def _resolve(self,g):
        if not g or g.origin is None:return None,None
        paths=g.routes()
        # Preserve the same anonymous window and relative target after a move.
        points=[p for p in g.points if p.window==self.goal.window and p.id in paths]
        if not points:return None,None
        def score(p):
            s=g.surfaces[p.surface];origin=s.left if s.origin is None else s.origin
            return (abs((p.x-origin)-self.goal.relative_x),sum(e.cost for e in paths[p.id]))
        dest=min(points,key=score)
        return dest,paths[dest.id]

    def next(self,w,data,rng,now,token):
        """Return walk/jump/arrived/abort. Never bypass existing World.jump."""
        if token!=self.token or now>=self.deadline or self.replans>=MAX_REPLANS:
            self.reason="cancelled or route budget exhausted";return "abort",None
        if not w.support or w.flight or now<self.ready_at:return "wait",None
        if self.last_x is None or abs(w.x-self.last_x)>1:
            self.last_progress=now;self.last_x=w.x
        elif self.waypoint and self.waypoint.kind=="walk" and now-self.last_progress>5:
            self.reason="no walking progress";return "abort",None
        signature=fingerprint(w)
        if self.waypoint and self.geometry==signature:
            wp=self.waypoint
            if wp.kind=="walk" and wp.surface==w.support and abs(w.x-wp.x)>WALK_TOL:return "walk",wp
        self.waypoint=None;self.geometry=signature
        try:g=mapping(w)
        except ValueError:self.reason="work area changed";return "abort",None
        self.replans+=1
        dest,path=self._resolve(g)
        if dest is None:
            if self.retargeted:self.reason="destination lost";return "abort",None
            goal=choose_goal(g,data,rng,exclude=self.goal.window)
            if not goal:self.reason="destination lost";return "abort",None
            self.goal=goal;self.retargeted=True
            dest,path=self._resolve(g)
        if dest is None:self.reason="no reachable destination";return "abort",None
        if w.support==g.surfaces[dest.surface] and abs(w.x-dest.x)<=GOAL_TOL:
            self.reason="arrived";return "arrived",None
        if not path:self.reason="no path";return "abort",None
        first=path[0]
        if first.experimental or first.kind not in ("walk","jump"):self.reason="unsupported edge";return "abort",None
        # Merge neighbouring same-strip walks into one animation waypoint.
        edge=first
        if first.kind=="walk":
            for e in path[1:]:
                if e.kind!="walk" or e.experimental:break
                edge=e
        p=g.points[edge.end]
        self.waypoint=Waypoint(edge.kind,p.x,g.surfaces[p.surface])
        self.last_progress=now;self.last_x=w.x
        return edge.kind,self.waypoint

    def launched(self,token):
        self.token=token;self.jumps+=1;self.waypoint=None;self.geometry=None

    def landed(self,now):
        self.waypoint=None;self.geometry=None;self.last_progress=now;self.last_x=None;self.ready_at=now+.65

    def limit_walk(self,w,dx):
        # Never teleport to a route point. Apply only the remaining distance
        # from the current animation frame, and never walk the wrong direction.
        if not self.waypoint or self.waypoint.kind!="walk" or self.waypoint.surface!=w.support:return 0.
        remaining=self.waypoint.x-w.x
        return clamp(dx,0,remaining) if remaining>=0 else clamp(dx,remaining,0)
