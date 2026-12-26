"""Stage 14: read-only desktop route candidates. No window contents or input.
Climbs and icon hops are proposed routes, NOT executable physics yet.
"""
from dataclasses import dataclass
from heapq import heappop, heappush
from math import hypot, isfinite, sqrt
from desktop_world import (Surface, WindowRect, surfaces_from_rects, clamp,
                           MARGIN, AIR_CLEARANCE, MAX_RISE, MAX_SIDE, GRAVITY)
MAX_CLIMB=540
MAX_ICON_RISE=180
MAX_ICON_SIDE=230
MAX_WINDOWS=32
MAX_ICONS=64
MAX_SURFACES=64

@dataclass(frozen=True)
class Icon:
    # Anonymous bounds from future opt-in icon discovery, or synthetic fixtures.
    left:float
    top:float
    right:float
    bottom:float

@dataclass(frozen=True)
class Point:
    id:int
    kind:str
    x:float
    y:float
    surface:int|None=None
    window:int|None=None

@dataclass(frozen=True)
class Link:
    start:int
    end:int
    kind:str
    cost:float
    experimental:bool=False

def overlaps(a,b):
    return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]

class ExplorationMap:
    def __init__(self,work,rects,x,y,support_id=0,icons=(),*,platforms=None,include_experimental=True):
        l,t,r,b=work
        if r-l<2*MARGIN or b-t<AIR_CLEARANCE+10:
            raise ValueError("Work area too small for Cute Kitten")
        rects=list(rects)[:MAX_WINDOWS]
        self.work=work;self.points=[];self.links=[];self.adj={}
        self.execution=not include_experimental
        ground=Surface(0,l-3,r+3,b-4)
        surfaces=[ground,*(surfaces_from_rects(rects,work) if platforms is None else [p for p in platforms if p.id!=0])[:MAX_SURFACES]]
        self.surfaces=surfaces
        self.origin=None
        # Each visible *strip* has its own identity, even when window ids match.
        groups=[]
        for i,s in enumerate(surfaces):
            inset=min(8,(s.hi-s.lo)/2) if self.execution else 0
            anchors={s.lo+inset,s.hi-inset,(s.lo+s.hi)/2,clamp(x,s.lo+inset,s.hi-inset)}
            if s.id==support_id and s.contains(x) and abs(y-s.top)<=2:anchors.add(x)
            # Add ground approach anchors to every visible window side.
            for box in rects:
                if not -MAX_CLIMB<=box.top-s.top<-MAX_RISE or not -20<=s.top-box.bottom<=MAX_RISE:continue
                for side in (box.left-65,box.right+65):
                    if s.contains(side):anchors.add(side)
            # Bound mapping work even with many overlapping windows.
            if i>0 and len(anchors)>12:
                anchors={s.lo,s.hi,*sorted(anchors,key=lambda a:abs(a-x))[:10]}
            ids=[]
            for px in sorted(anchors):
                p=self.add_point("ground" if i==0 else "ledge",px,s.top,i,s.id)
                ids.append(p)
                if s.id==support_id and abs(y-s.top)<=2 and abs(px-x)<1e-6:self.origin=p
            groups.append(ids)
            for a,c in zip(ids,ids[1:]):
                self.add_link(a,c,"walk",abs(self.points[a].x-self.points[c].x)/90+.1)
                self.add_link(c,a,"walk",abs(self.points[a].x-self.points[c].x)/90+.1)
        if self.origin is None:return
        for i,a in enumerate(self.points):
            for c in self.points[i+1:]:
                if a.surface==c.surface:continue
                for source,dest in ((a,c),(c,a)):
                    if self.jump_ok(source,dest,surfaces):
                        self.add_link(source.id,dest.id,"jump",self.jump_cost(source,dest))
        if not include_experimental:return
        # A proposed side climb must end at a visible, full-width ledge, begin
        # close to the wall's lower end, and have a clear exterior corridor.
        for idx,box in enumerate(rects):
            earlier=rects[:idx]
            for side,wx,launch_x in (("left",box.left,box.left-65),("right",box.right,box.right+65)):
                if not l+MARGIN<=launch_x<=r-MARGIN:continue
                for i,s in enumerate(surfaces):
                    if s.id!=box.id:continue
                    if side=="left" and abs(s.left-wx)>1e-6 or side=="right" and abs(s.right-wx)>1e-6:continue
                    dest=min(groups[i],key=lambda j:abs(self.points[j].x-wx))
                    for a in list(self.points):
                        if a.surface is None or a.window==box.id or abs(a.x-launch_x)>1e-6:continue
                        rise=s.top-a.y
                        if not -MAX_CLIMB<=rise<-MAX_RISE or not -20<=a.y-box.bottom<=MAX_RISE:continue
                        corridor=(min(wx,launch_x)-45,s.top-80,max(wx,launch_x)+45,a.y)
                        if any(overlaps(corridor,(v.left,v.top,v.right,v.bottom)) for v in earlier):continue
                        self.add_link(a.id,dest,"climb",2+abs(rise)/65,True)
        # Screen-edge attempts are bounded excursions, not top-of-screen landings.
        for wx,ground_x in ((l,ground.lo),(r,ground.hi)):
            a=min(groups[0],key=lambda j:abs(self.points[j].x-ground_x))
            height=min(260,b-t-AIR_CLEARANCE-30)
            if height<60:continue
            corridor=(wx if wx==l else wx-120,ground.top-height-70,
                      wx+120 if wx==l else wx,ground.top)
            if any(overlaps(corridor,(v.left,v.top,v.right,v.bottom)) for v in rects):continue
            q=self.add_point("edge",wx,ground.top-height)
            self.add_link(a,q,"edge_attempt",2+height/65,True)
            self.add_link(q,a,"edge_return",2+height/90,True)
        # Only synthetic / caller-supplied visible anonymous icon rectangles.
        # Not treated as native ledges; no real desktop icon scan in this stage.
        for icon in list(icons)[:MAX_ICONS]:
            vals=(icon.left,icon.top,icon.right,icon.bottom)
            if not all(isfinite(v) for v in vals):continue
            cx=(icon.left+icon.right)/2
            if not (12<=icon.right-icon.left<=128 and 12<=icon.bottom-icon.top<=128):continue
            if not (l+MARGIN<=cx<=r-MARGIN and t+AIR_CLEARANCE+10<=icon.top<ground.top):continue
            if any(overlaps(vals,(v.left,v.top,v.right,v.bottom)) for v in rects):continue
            self.add_point("icon",cx,icon.top)
        for a in self.points:
            for c in self.points:
                if a.id==c.id or "icon" not in (a.kind,c.kind) or "edge" in (a.kind,c.kind):continue
                if 0<abs(a.y-c.y)<=MAX_ICON_RISE and abs(a.x-c.x)<=MAX_ICON_SIDE:
                    # Conservative center-line check; icon balance/landing is not implemented.
                    corridor=(min(a.x,c.x)-25,min(a.y,c.y)-65,max(a.x,c.x)+25,max(a.y,c.y))
                    if any(overlaps(corridor,(v.left,v.top,v.right,v.bottom)) for v in rects):continue
                    self.add_link(a.id,c.id,"icon_hop",self.jump_cost(a,c),True)

    def add_point(self,kind,x,y,surface=None,window=None):
        k=len(self.points);self.points.append(Point(k,kind,x,y,surface,window));return k
    def add_link(self,a,c,kind,cost,experimental=False):
        edge=Link(a,c,kind,cost,experimental)
        self.links.append(edge);self.adj.setdefault(a,[]).append(edge)
    def jump_ok(self,a,c,surfaces):
        dy=c.y-a.y
        if abs(a.x-c.x)>MAX_SIDE or not -MAX_RISE<=dy<=540:return False
        if dy>0 and surfaces[a.surface].contains(c.x):return False
        top=min(a.y,c.y);apex=max(self.work[1]+AIR_CLEARANCE,top-65)
        if apex>=top-4:return False
        vy=-sqrt(2*GRAVITY*(a.y-apex))
        duration=(-vy+sqrt(max(0,vy*vy+2*GRAVITY*dy)))/GRAVITY
        if not .25<=duration<=1.8:return False
        if self.execution:
            dest=surfaces[c.surface]
            inset=min(3,(dest.hi-dest.lo)/2)
            if dest.hi-dest.lo<4 or c.x<dest.lo+inset-1e-6 or c.x>dest.hi-inset+1e-6:return False
            # Reject an arc that would actually hit a different ledge first.
            vx=(c.x-a.x)/duration
            for i,s in enumerate(surfaces):
                if i==c.surface:continue
                if s.top<c.y-1e-6 and s.top>=apex:
                    cross=(-vy+sqrt(max(0,vy*vy+2*GRAVITY*(s.top-a.y))))/GRAVITY
                    if 0<cross<duration and s.lo-1<=a.x+vx*cross<=s.hi+1:return False
        return True
    @staticmethod
    def jump_cost(a,c):return 1+hypot(a.x-c.x,a.y-c.y)/135
    def routes(self,experimental=False):
        """Shortest candidate routes from current stance, never execute a route."""
        if self.origin is None:return {}
        costs={self.origin:0.};paths={self.origin:()};q=[(0.,self.origin)]
        while q:
            cost,a=heappop(q)
            if cost!=costs[a]:continue
            for link in self.adj.get(a,()):
                if link.experimental and not experimental:continue
                n=cost+link.cost
                if n<costs.get(link.end,float("inf")):
                    costs[link.end]=n;paths[link.end]=paths[a]+(link,)
                    heappush(q,(n,link.end))
        return paths

    def summary(self):
        regular=self.routes();experimental=self.routes(True)
        ledges=lambda routes:{self.points[i].surface for i in routes if self.points[i].kind=="ledge"}
        return {"visible_ledges":len(self.surfaces)-1,"jump_reachable":len(ledges(regular)),
                "additional_climb_ledges":len(ledges(experimental)-ledges(regular)),
                "edge_attempts":sum(self.points[i].kind=="edge" for i in experimental),
                "icon_targets":sum(self.points[i].kind=="icon" for i in experimental)}
