"""Read-only Win32 window geometry + deterministic, testable desktop physics.
No titles, keystrokes, screenshots, process names, or window contents are read.
Coordinates: desktop pixels, x = pet center, y = virtual paw contact.
"""
from dataclasses import dataclass
import os, math, ctypes
from ctypes import wintypes
from typing import Optional

HALF=152
FOOT=290
# FOOT is the canvas-to-floor baseline, not the visible cat height.
# Airborne frames 22..49 are at most 171px tall. The tallest standing
# art including a butterfly has 223px headroom relative to FOOT.
AIR_CLEARANCE=173
LEDGE_CLEARANCE=225
MARGIN=HALF+3
GRAVITY=1500.
MAX_RISE=220.
MAX_SIDE=340.
POLL=.40

def clamp(x,lo,hi):return max(lo,min(hi,x))

@dataclass(frozen=True)
class Surface:
    id:int
    left:float
    right:float
    top:float
    origin:Optional[float]=None
    @property
    def lo(self):return self.left+MARGIN
    @property
    def hi(self):return self.right-MARGIN
    def contains(self,x):return self.lo<=x<=self.hi

@dataclass(frozen=True)
class IconPerch(Surface):
    """Small temporary virtual foothold; only explicit icon hops may land."""
    @property
    def lo(self):return (self.left+self.right)/2-4
    @property
    def hi(self):return (self.left+self.right)/2+4

@dataclass(frozen=True)
class WindowRect:
    id:int
    left:int
    top:int
    right:int
    bottom:int

def surfaces_from_rects(rects,work):
    """Rects in front-to-back z-order. Split top visible ledges around occluders.
    Restrict this first version to the primary work area; ignore unsafe edges.
    """
    l,t,r,b=work;out=[];above=[]
    for w in rects:
        wl=max(l,w.left);wr=min(r,w.right);yt=w.top
        strips=[(wl,wr)] if wr-wl>=2*MARGIN and t+LEDGE_CLEARANCE+5<=yt<=b-20 else []
        for v in above:
            # A foreground window occupying the ledge OR the character's
            # immediately above-platform space makes that segment unavailable.
            if v.top<yt+3 and v.bottom>yt-LEDGE_CLEARANCE:
                new=[]
                for a,c in strips:
                    if v.right<=a or v.left>=c:new.append((a,c))
                    else:
                        if v.left>a:new.append((a,min(c,v.left)))
                        if v.right<c:new.append((max(a,v.right),c))
                strips=new
        for a,c in strips:
            if c-a>=2*MARGIN:out.append(Surface(w.id,a,c,yt,w.left))
        above.append(w)
    return out

class Win32Windows:
    """Read only top-level geometry via pointer-width-correct ctypes signatures."""
    supported=os.name=="nt"
    def __init__(self):
        self.last=-1e9;self.cache=[];self.rects=[];self.work=None;self.ok=self.supported;self.error=""
        if not self.supported:return
        try:
            self.u=ctypes.WinDLL("user32",use_last_error=True)
            self.d=ctypes.WinDLL("dwmapi",use_last_error=True)
            self.cb=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
            for name,args,result in (
                ("EnumWindows",[self.cb,wintypes.LPARAM],wintypes.BOOL),
                ("IsWindowVisible",[wintypes.HWND],wintypes.BOOL),
                ("IsIconic",[wintypes.HWND],wintypes.BOOL),
                ("GetWindowRect",[wintypes.HWND,ctypes.POINTER(wintypes.RECT)],wintypes.BOOL),
                ("GetWindowThreadProcessId",[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)],wintypes.DWORD),
                ("GetWindowLongW",[wintypes.HWND,ctypes.c_int],ctypes.c_long),
                ("GetShellWindow",[],wintypes.HWND),
                ("GetClassNameW",[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int],ctypes.c_int)):
                f=getattr(self.u,name);f.argtypes=args;f.restype=result
            self.d.DwmGetWindowAttribute.argtypes=[wintypes.HWND,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD]
            self.d.DwmGetWindowAttribute.restype=ctypes.c_long
        except (OSError,AttributeError) as e:self.ok=False;self.error=str(e)
    def scan(self,now,work,force=False):
        if not self.ok:return []
        if not force and work==self.work and now-self.last<POLL:return self.cache
        self.work=work;self.last=now
        rects=[];shell=self.u.GetShellWindow()
        @self.cb
        def visit(hwnd,_):
            try:
                if hwnd==shell or not self.u.IsWindowVisible(hwnd) or self.u.IsIconic(hwnd):return True
                # Explorer's desktop host is the background, not an occluder.
                cls=ctypes.create_unicode_buffer(64)
                if self.u.GetClassNameW(hwnd,cls,len(cls)) and cls.value in ("Progman","WorkerW"):return True
                pid=wintypes.DWORD();self.u.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
                if pid.value==os.getpid():return True
                style=self.u.GetWindowLongW(hwnd,-20) # GWL_EXSTYLE
                if style&0x80 or style&0x08000000:return True # tool / noactivate
                cloak=wintypes.DWORD()
                if self.d.DwmGetWindowAttribute(hwnd,14,ctypes.byref(cloak),ctypes.sizeof(cloak))==0 and cloak.value:return True
                box=wintypes.RECT()
                if self.d.DwmGetWindowAttribute(hwnd,9,ctypes.byref(box),ctypes.sizeof(box))!=0:
                    if not self.u.GetWindowRect(hwnd,ctypes.byref(box)):return True
                if box.right-box.left>=40 and box.bottom-box.top>=30:
                    rects.append(WindowRect(int(hwnd),box.left,box.top,box.right,box.bottom))
                return True
            except Exception:return True
        if not self.u.EnumWindows(visit,0):
            self.cache=[];self.rects=[];self.error="Window enumeration failed.";return []
        self.rects=rects
        self.cache=surfaces_from_rects(rects,work)
        return self.cache

@dataclass
class Flight:
    start:float
    x:float
    y:float
    vx:float
    vy:float
    target:Optional[int]
    duration:float
    kind:str
    destination:Optional[Surface]=None
    previous_t:float=0.
    previous_x:Optional[float]=None
    previous_y:Optional[float]=None

class World:
    """Physics only, independent of Tk and native calls."""
    def __init__(self,work,x,y):
        self.work=work;self.x=x;self.y=y
        self.support=None;self.flight=None;self.last_surface=None
        self.landed=False;self.landed_at=-1e9;self.next_explore=0.
        self.surfaces=[]
        self.snap_ground()
    @property
    def ground(self):
        l,t,r,b=self.work
        return Surface(0,l-3,r+3,b-4)
    def snap_ground(self):
        self.support=self.ground;self.last_surface=self.ground
        self.x=clamp(self.x,self.ground.lo,self.ground.hi);self.y=self.ground.top;self.flight=None
    def sync(self,work,platforms,now):
        self.work=work;self.surfaces=[self.ground,*platforms]
        if self.flight:return
        if self.support is None:return
        old=self.support
        if isinstance(old,IconPerch):
            if old in self.surfaces and old.contains(self.x):return
            self.drop(now,self.x,self.y);return
        matches=[p for p in self.surfaces if p.id==old.id]
        # Preserve relative contact when the entire window moves, if still safe.
        if matches:
            old_left=old.left if old.origin is None else old.origin
            for match in sorted(matches,key=lambda p:abs(p.left-old.left)+abs(p.top-old.top)):
                new_left=match.left if match.origin is None else match.origin
                nx=self.x+(new_left-old_left)
                if match.contains(nx) and abs(match.top-old.top)<=180 and abs(new_left-old_left)<=240:
                    self.x=nx;self.y=match.top;self.support=self.last_surface=match;return
        self.drop(now,self.x,self.y)
    def drop(self,now,x,y):
        self.x=clamp(x,self.ground.lo,self.ground.hi)
        self.y=clamp(y,self.work[1]+AIR_CLEARANCE,self.ground.top)
        self.support=None;self.flight=Flight(now,self.x,self.y,0,0,None,0,"fall",previous_x=self.x,previous_y=self.y)
    def release(self,now,x,y,velocity=None):
        self.x=clamp(x,self.ground.lo,self.ground.hi);self.y=clamp(y,self.work[1]+AIR_CLEARANCE,self.ground.top)
        self.flight=None
        options=[p for p in self.surfaces if not isinstance(p,IconPerch) and p.contains(self.x) and abs(p.top-self.y)<=18]
        if velocity and (abs(velocity[0])>100 or abs(velocity[1])>100):
            self.support=None
            vx,vy=velocity
            self.flight=Flight(now,self.x,self.y,vx,vy,None,0,"fall",previous_x=self.x,previous_y=self.y)
            self.landed=False
        elif options:
            self.support=min(options,key=lambda p:abs(p.top-self.y));self.last_surface=self.support
            self.y=self.support.top;self.landed=True;self.landed_at=now
        else:self.drop(now,self.x,self.y)
    def targets(self,include_ground=True):
        if self.flight:return []
        out=[]
        for p in self.surfaces:
            if isinstance(p,IconPerch):continue
            if not include_ground and p.id==0:continue
            if self.support and p.id==self.support.id:continue
            tx=clamp(self.x,p.lo,p.hi)
            if self.support and p.top>self.y and self.support.contains(tx):
                # Land below only after clearing the current platform's support span.
                choices=[c for c in (self.support.lo-25,self.support.hi+25) if p.contains(c)]
                if not choices:continue
                tx=min(choices,key=lambda c:abs(c-self.x))
            dy=p.top-self.y;dx=tx-self.x
            if -MAX_RISE<=dy<=540 and abs(dx)<=MAX_SIDE:
                # Keep a comfortable horizontal separation even for same-x ledges.
                if abs(dx)<45 and p.hi-p.lo>90 and dy<=0:
                    tx=clamp(self.x+(65 if self.x<(p.lo+p.hi)/2 else -65),p.lo,p.hi)
                # Reject jump whose apex would clip the top edge.
                apex=min(self.y,p.top)-min(65,max(22,min(self.y,p.top)-(self.work[1]+AIR_CLEARANCE+5)))
                if apex>=self.work[1]+AIR_CLEARANCE:
                    out.append((p,tx))
        return sorted(out,key=lambda item:abs(item[0].top-self.y)*.65+abs(item[1]-self.x))
    def approach(self):
        if not self.support or self.flight:return None
        choices=[]
        for p in self.surfaces:
            if isinstance(p,IconPerch) or p.id==0 or p.id==self.support.id:continue
            if not -MAX_RISE<=p.top-self.y<=0:continue
            tx=clamp(self.x,p.lo,p.hi)
            launch=clamp(tx,self.support.lo,self.support.hi)
            if abs(tx-launch)<=MAX_SIDE and abs(launch-self.x)>20:
                choices.append((p,launch,tx))
        return min(choices,key=lambda q:abs(q[1]-self.x),default=None)
    def jump(self,now,target,tx):
        if self.flight or not target.contains(tx):return False
        if not any(p==target for p in self.surfaces):return False
        if abs(tx-self.x)>MAX_SIDE or self.y-target.top>MAX_RISE:return False
        top=min(self.y,target.top);apex=max(self.work[1]+AIR_CLEARANCE,top-65)
        if apex>=top-4:return False
        vy=-math.sqrt(2*GRAVITY*(self.y-apex))
        duration=(-vy+math.sqrt(max(0,vy*vy+2*GRAVITY*(target.top-self.y))))/GRAVITY
        if duration<.25 or duration>1.8:return False
        self.flight=Flight(now,self.x,self.y,(tx-self.x)/duration,vy,target.id,duration,"jump",target,previous_x=self.x,previous_y=self.y)
        self.support=None;self.landed=False
        return True
    def walk(self,dx):
        if self.support and not self.flight:
            nx=clamp(self.x+dx,self.support.lo,self.support.hi)
            hit=abs(nx-(self.x+dx))>.01
            self.x=nx;self.y=self.support.top
            return hit
        return False
    def step(self,now):
        self.landed=False
        f=self.flight
        if not f:return None
        # Analytic trajectory; small internal substeps detect crossing even after scheduling delay.
        t=max(0,now-f.start)
        end=min(t,4.)
        steps=max(1,math.ceil((end-f.previous_t)*60))
        for k in range(1,steps+1):
            u=f.previous_t+(end-f.previous_t)*k/steps
            x=clamp(f.x+f.vx*u,self.ground.lo,self.ground.hi)
            y=max(self.work[1]+AIR_CLEARANCE,f.y+f.vy*u+.5*GRAVITY*u*u)
            py=f.previous_y
            if f.vy+GRAVITY*u>=0 and y>=py:
                hit=[]
                for p in self.surfaces:
                    if isinstance(p,IconPerch) and p!=f.destination:continue
                    if py-1e-6<=p.top<=y+1e-6:
                        frac=(p.top-py)/max(1e-6,y-py)
                        cross=f.previous_x+(x-f.previous_x)*clamp(frac,0,1)
                        if p.contains(cross):hit.append((p,cross))
                if hit:
                    p,cross=min(hit,key=lambda q:q[0].top)
                    self.x=clamp(cross,p.lo,p.hi);self.y=p.top
                    self.support=self.last_surface=p;self.flight=None;self.landed=True;self.landed_at=now
                    return ("land",1.)
            self.x=x;self.y=y;f.previous_x=x;f.previous_y=y
        f.previous_t=end
        if (self.y>=self.ground.top and f.vy+GRAVITY*end>=0) or t>=4:
            self.snap_ground();self.landed=True;self.landed_at=now
            return ("land",1.)
        return (f.kind,clamp(t/max(f.duration,.9),0.,1.))
