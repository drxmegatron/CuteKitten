"""Small deterministic interaction layer; never executes arbitrary model output."""
import re, math
PLAN_ACTIONS=frozenset(('walk','run','jump','play','stretch','groom','yawn','sit','sleep'))
ALIASES={'take a walk':'walk','walk around':'walk','play with butterfly':'play','play with the butterfly':'play','sit down':'sit','clean yourself':'groom','take a nap':'sleep','nap':'sleep','zoomies':'run','wake up':'wake','follow me':'chase','chase cursor':'chase','give me company':'sit','sit with me':'sit','keep me company':'sit','have a nap':'sleep'}
def normalize(text):
    cmd=' '.join(text.lower().strip().lstrip('/').rstrip('!.? ').split())
    for prefix in ('cute kitten, ','cute kitten ','ginger, ','ginger ','please ','can you ','could you ','would you '):
        if cmd.startswith(prefix):cmd=cmd[len(prefix):]
    cmd=cmd.removesuffix(' please')
    return ALIASES.get(cmd,cmd)
def validate_plan(actions):
    if not isinstance(actions,(tuple,list)) or not 1<=len(actions)<=4:return None
    if any(not isinstance(a,str) or a not in PLAN_ACTIONS for a in actions):return None
    if 'sleep' in actions[:-1] or len(set(actions))!=len(actions):return None
    return list(actions)
def parse_plan(text):
    cmd=normalize(text)
    if not re.search(r'\s+then\s+|,\s*',cmd):return None
    return validate_plan([normalize(x) for x in re.split(r'\s+(?:and\s+)?then\s+|,\s*',cmd)])
def suggested_plan(d):
    if d['energy']<40:return ['stretch','sleep']
    if d['affection']>=65:return ['play','groom','sit']
    return ['stretch','walk','sit'] if d.get('roam') else ['stretch','groom','sit']
class Attention:
    """A deliberate nearby moving cursor earns one glance, not constant chasing."""
    def __init__(self):
        self.previous=None;self.near_since=None;self.next_at=0.;self.active_until=0.
    def update(self,now,dx,dy,allowed):
        if not allowed:
            self.previous=None;self.near_since=None;self.active_until=0.;return False
        near=math.hypot(dx,dy)<130
        moved=self.previous is None or math.hypot(dx-self.previous[0],dy-self.previous[1])>7
        self.previous=(dx,dy)
        if not near:self.near_since=None;return False
        if moved and self.near_since is None:self.near_since=now
        if self.near_since is not None and now-self.near_since>=.45 and now>=self.next_at:
            self.next_at=now+22;self.active_until=now+3;self.near_since=None;return True
        return False
def study_request(text):
    cmd=normalize(text)
    if cmd in ('study','study together','focus','start focus'):return 25
    m=re.fullmatch(r'(?:study|focus)(?: for)? (\d{1,3})(?: min(?:ute)?s?)?',cmd)
    if m:return max(1,min(90,int(m.group(1))))
    return None
