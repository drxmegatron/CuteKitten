"""Visible-art screen limits; independent of Tk, colour and the behaviour engine."""
import json
from pathlib import Path

ART_Y=54
# Two physical pixels leave the anti-aliased edge visible.
TOP_GAP=2
TOPS=json.loads((Path(__file__).resolve().parent/'sprite_tops.json').read_text(encoding='utf-8'))

def art_top(stamp=None):
    if stamp is None:stamp=('idle',0,1)
    clip,index,_=stamp
    return ART_Y+TOPS.get(clip,{}).get(str(index),0)

def top_limit(work_top,stamp=None):
    return work_top+TOP_GAP-art_top(stamp)

def clamp_top(y,work_top,work_bottom,height,stamp=None):
    return max(top_limit(work_top,stamp),min(y,work_bottom-height))

def geometry(width,height,x,y):
    # Tcl/Tk + defines a left/top-referenced offset; + followed by a
    # negative number remains absolute, unlike "-N" (right/bottom offset).
    return f"{width}x{height}+{round(x)}+{round(y)}"
