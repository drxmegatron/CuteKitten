"""Optional read-only Windows desktop icon discovery and bounded virtual perches.

UI Automation is queried only on Explorer's desktop ListView, not other windows.
Only numeric bounding rectangles are returned; no names, selection or input.
Discovery runs off the animation thread and expires failed/stale snapshots.
"""
import ctypes
import json
import math
import os
import queue
import subprocess
import threading
from ctypes import wintypes
from desktop_world import IconPerch, HALF, FOOT

POLL=4.
STALE=9.
MAX_ICONS=48
# A full-size cat needs room for its paws. Small icons and extreme screen
# columns are intentionally excluded rather than shrinking the original art.
MIN_WIDTH=72
_SCRIPT=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]HANDLE)
if($null -eq $root){throw 'Desktop list unavailable'}
$condition=[System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::ListItem)
$items=$root.FindAll([System.Windows.Automation.TreeScope]::Children,$condition)
$out=@()
for($i=0;$i -lt [Math]::Min($items.Count,48);$i++){
    $item=$items.Item($i)
    if($item.Current.IsOffscreen){continue}
    $r=$item.Current.BoundingRectangle
    if(!$r.IsEmpty){$out+= ,@($r.Left,$r.Top,$r.Right,$r.Bottom)}
}
ConvertTo-Json -InputObject @($out) -Compress -Depth 3
"""
def desktop_listview():
    if os.name!='nt':return 0
    u=ctypes.WinDLL('user32',use_last_error=True)
    u.FindWindowW.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR];u.FindWindowW.restype=wintypes.HWND
    u.FindWindowExW.argtypes=[wintypes.HWND,wintypes.HWND,wintypes.LPCWSTR,wintypes.LPCWSTR];u.FindWindowExW.restype=wintypes.HWND
    u.IsWindowVisible.argtypes=[wintypes.HWND];u.IsWindowVisible.restype=wintypes.BOOL
    def find(parent):
        view=u.FindWindowExW(parent,None,'SHELLDLL_DefView',None)
        if not view:return 0
        hwnd=u.FindWindowExW(view,None,'SysListView32',None)
        return int(hwnd) if hwnd and u.IsWindowVisible(hwnd) else 0
    prog=u.FindWindowW('Progman',None)
    if prog:
        h=find(prog)
        if h:return h
    w=None
    for _ in range(128):
        w=u.FindWindowExW(None,w,'WorkerW',None)
        if not w:break
        h=find(w)
        if h:return h
    return 0

def read_rectangles():
    h=desktop_listview()
    if not h:return []
    import base64
    script=_SCRIPT.replace('HANDLE',str(h))
    encoded=base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    exe=os.path.join(os.environ.get('SystemRoot',r'C:\Windows'),'System32','WindowsPowerShell','v1.0','powershell.exe')
    p=subprocess.run([exe,'-NoProfile','-NonInteractive','-EncodedCommand',encoded],
        capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode or len(p.stdout)>32000:return []
    return json.loads(p.stdout.decode('utf-8-sig'))

def sanitize(raw):
    if not isinstance(raw,list):return ()
    out=[]
    for r in raw[:MAX_ICONS]:
        if not isinstance(r,(list,tuple)) or len(r)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>100000 for v in r):continue
        l,t,rr,b=map(round,r)
        if MIN_WIDTH<=rr-l<=160 and 28<=b-t<=160:out.append((l,t,rr,b))
    return tuple(sorted(set(out)))

def perches(raw,work,rects):
    l,t,r,b=work;out=[]
    for a,y,c,bot in sanitize(list(raw)):
        x=(a+c)/2
        if not (l+HALF+4<=x<=r-HALF-4 and t+FOOT+65<=y<=b-30):continue
        if a<l or c>r or bot>b:continue
        # Both the desktop item and the kitten's visible standing footprint
        # need clear space, not just the centre of the icon.
        box=(min(a,x-105),y-175,max(c,x+105),bot)
        if any(box[0]<w.right and box[2]>w.left and box[1]<w.bottom and box[3]>w.top for w in rects):continue
        # Anonymous identity is based only on geometry (never persisted).
        key=-1-((a+100000)*200001+(y+100000))*200001-(c+100000)
        out.append(IconPerch(key,a,c,y))
    return out

class IconReader:
    def __init__(self,reader=None,supported=None):
        self.reader=reader or read_rectangles
        self.supported=os.name=='nt' if supported is None else supported
        self.results=queue.SimpleQueue()
        self.pending=False;self.last=-1e9;self.stamp=-1e9;self.raw=()
        self.enabled=False;self.generation=0
    def clear(self):
        if self.enabled:self.generation+=1
        self.enabled=False;self.raw=();self.stamp=-1e9;self.last=-1e9
    def _read(self,generation):
        try:raw=sanitize(self.reader())
        except Exception:raw=()
        self.results.put((generation,raw))
    def scan(self,now,work,rects,enabled):
        if not enabled or not self.supported:
            self.clear();return []
        self.enabled=True
        while True:
            try:g,raw=self.results.get_nowait()
            except queue.Empty:break
            self.pending=False
            if g==self.generation:self.raw=raw;self.stamp=now
        if not self.pending and now-self.last>=POLL:
            self.last=now;self.pending=True
            threading.Thread(target=self._read,args=(self.generation,),daemon=True).start()
        return perches(self.raw,work,rects) if now-self.stamp<=STALE else []
