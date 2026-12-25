"""Short, seam-aligned actions nested within the existing posture scheduler."""

class Posture:
    def __init__(self):
        self.reset()
    def reset(self):
        self.name=None
        self.frame=0
        self.start=0.
        self.order=[]
        self.pending=None
        self.nap_at=None
        self.sleep_base=None
        self.retract=None
        self.counts={}
    def clear(self):
        self.name=None
        self.frame=0
        self.order=[]
        self.pending=None
        self.nap_at=None
        self.sleep_base=None
        self.retract=None
    def begin(self,name,now):
        self.name=name
        self.start=now
        self.frame=0
        self.counts[name]=self.counts.get(name,0)+1
    def unwind(self,now):
        if not self.name or not self.name.startswith('seat_'):
            self.name=None
            return 0.
        self.retract=(now,self.frame)
        return .28
    def retreat(self,now,specs):
        if not self.retract or not self.name:return None
        t,f=self.retract
        a=min(1,max(0,(now-t)/.28))
        if a>=1:
            self.name=None
            self.retract=None
            return None
        # Retreat towards the nearest shared neutral endpoint.
        n=specs[self.name]['n']-1
        end=0 if f<n/2 else n
        self.frame=round(f+(end-f)*a)
        return self.name,self.frame,.035
    def seated(self,now,view,specs,rng,quiet=False):
        prefix='seat_'+{'sit_front':'front','sit_three':'three','sit':'side'}[view]+'_'
        if self.pending and self.name and not self.retract:
            self.unwind(now)
        if self.retract:
            detail=self.retreat(now,specs)
            if detail:return detail
        if not self.name or not self.name.startswith(prefix):
            action=self.pending or 'breathe'
            self.pending=None
            self.begin(prefix+action,now)
            if action=='groom':
                self.order=['wash','breathe','look','yawn']
            else:
                self.order=rng.choice([
                    ['look','groom','wash','breathe','yawn'],
                    ['look','yawn','groom','wash','breathe'],
                    ['look','breathe','groom','wash','yawn']])
        elif now-self.start>=specs[self.name]['len']:
            if self.pending:
                action,self.pending=self.pending,None
            elif quiet:
                action='look' if rng.random()<.25 else 'breathe'
            else:
                if not self.order:
                    self.order=['breathe','look','breathe','groom','wash','yawn']
                    if rng.random()<.5:self.order[1:3]=['breathe','look']
                action=self.order.pop(0)
            self.begin(prefix+action,now)
        sp=specs[self.name];elapsed=max(0,now-self.start)
        self.frame=min(sp['n']-1,int(elapsed*sp['fps']))
        return self.name,self.frame,max(.001,(self.frame+1)/sp['fps']-elapsed)
    def sleeping(self,now,start,specs,rng):
        if self.sleep_base is None:self.sleep_base=start
        if self.nap_at is None:self.nap_at=now+rng.uniform(17,32)
        if self.name=='sleep_stir':
            sp=specs[self.name];elapsed=now-self.start
            if elapsed<sp['len']:
                self.frame=max(0,min(sp['n']-1,int(elapsed*sp['fps'])))
                return self.name,self.frame,max(.001,(self.frame+1)/sp['fps']-elapsed)
            self.name=None
            self.sleep_base=now
            self.nap_at=now+rng.uniform(24,48)
        # Begin a stir at the normal sleeping loop seam.
        if now>=self.nap_at and (now-self.sleep_base)%specs['sleep']['len']<.22:
            self.begin('sleep_stir',now)
            return self.name,0,1/specs[self.name]['fps']
        sp=specs['sleep']
        elapsed=max(0,now-self.sleep_base)%sp['len']
        i=min(sp['n']-1,int(elapsed*sp['fps']))
        return 'sleep',i,max(.001,(i+1)/sp['fps']-elapsed)
