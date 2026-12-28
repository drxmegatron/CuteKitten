"""Short, interruptible intentions at the motion scheduler's standing seams."""
from collections import Counter
import random

SCENES = {"rise":"Wake up", "cycle":"Play cycle", "unwind":"Explore & rest",
          "interrupt":"Interrupt", "daily":"Daily life", "long":"24 h simulation"}

ACTIVE = ("walk", "run", "jump", "play")
# Weights are preferences, not queues. None yields to the regular scheduler.
LINKS = {
    "wake": {"yawn":5, "stretch":2, "groom":1},
    "yawn": {"stretch":3, "groom":1, "sit":2, None:1},
    "stretch": {"walk":3, "groom":1, None:2},
    "walk": {"sit":3, "groom":1, None:4},
    "run": {"sit":3, "stretch":1, "groom":2},
    "jump": {"sit":2, "groom":3},
    "play": {"groom":3, "sit":2, "yawn":1},
    "hunt": {"groom":4, "sit":2},
    "probe": {"sit":2, "groom":1, None:3},
    "investigate": {"sit":3, None:2},
    "groom": {"sit":2, None:4},
}


class Daily:
    def __init__(self, now):
        self.engaged = now
        self.cooldown = now
        self.depth = 0
        self.pending = None
        self.heading = None
        self.resting = False

    def clear(self):
        self.depth = 0
        self.pending = self.heading = None
        self.resting = False

    def drives(self, m, d, now, room):
        zones = d.get("rest_zones") or (0,0,0)
        here = min(2, max(0, int(3*room[0]/max(1,sum(room)))))
        familiar = zones[here]/max(3,max(zones))
        comfort = familiar + min(1,max(0,min(room))/140)
        bored = min(1, max(0,now-self.engaged)/95)
        vigor = d["energy"]/100 * min(1,d["fullness"]/50)
        playful = vigor*m.temperament*(.6+d["affection"]/125)
        return {"walk": .25+vigor*(m.curiosity+bored+1-familiar),
                "play": .15+playful*(1+bored), "run": .15+playful,
                "jump": .15+playful, "sit": .35+comfort*.5+1-vigor,
                "groom": .65+comfort*.3, "yawn": 1.6-vigor, "stretch": .5+vigor}

    def seek(self, m, d, room, stride):
        # Only take one full, supported stride. Never move the root directly.
        if not d["roam"] or not 25 <= d["energy"] <= 75 or d["fullness"] < 25:
            return False
        zones = d.get("rest_zones") or (0,0,0)
        def comfort(x):
            zone = min(2,max(0,int(3*x/max(1,sum(room)))))
            return min(x,sum(room)-x,155) + 100*zones[zone]/max(3,max(zones))
        gains = [(comfort(room[0]+side*stride)-comfort(room[0]),side)
                 for side in (-1,1) if room[int(side>0)] >= stride+24]
        if not gains or max(gains)[0] < 40:
            return False
        self.heading = max(gains)[1]
        self.resting = True
        return True

    def finish(self, m, now, d, room, source, cadence):
        if m.sequence or m.user_plan or m.queued or d["quiet"]:
            return
        if source in ACTIVE or source in ("hunt","probe","investigate","wake"):
            self.engaged = now
        if self.resting and source == "walk":
            self.resting = False
            act = "sleep" if now >= m.not_before else "sit"
        elif (d["energy"] < 35 or now >= m.nap_due) and now >= m.not_before:
            act = "sleep"
        else:
            if (source not in LINKS or self.depth >= 3 or
                    (now < self.cooldown and source not in ("wake","hunt","run","jump","play"))):
                self.clear()
                return
            drives = self.drives(m,d,now,room)
            weights = {}
            for name, base in LINKS[source].items():
                if name is None:
                    weights[name] = base
                    continue
                if name in ACTIVE and (not d["roam"] or d["energy"]<45 or
                        d["fullness"]<35 or room[int(m.direction>0)]<280):
                    continue
                if now-m.recent.get(name,-1e9) < cadence[name][0]:
                    continue
                weights[name] = base*drives[name]*m.emotional_weight(name)
            act = m.rng.choices(list(weights),weights=list(weights.values()))[0] if weights else None
        if not act:
            self.clear()
            return
        self.depth += 1
        self.pending = act
        m.sequence = [act]
        m.decide = now+m.rng.uniform(.65,1.45)
        if self.depth >= 3:
            self.cooldown = now+20

    def take(self, m, act, now, d, room):
        self.pending = None
        if act in ACTIVE and (not d["roam"] or d["energy"]<40 or d["fullness"]<35
                or room[int(m.direction>0)]<280 or now<m.startle_until):
            self.clear()
            return "idle"
        return act


def simulate(hours=24, seed=20):
    """Advance real motion clocks in bounded batches, without Tk or a renderer."""
    from motion import Motion
    from brain import DEFAULT
    from copy import deepcopy
    data = deepcopy(DEFAULT)
    data.update(energy=75,fullness=90,quiet=False,roam=True)
    m = Motion(0, random.Random(seed), daily=True)
    x = 700
    counts = Counter()
    previous = None
    for tick in range(hours*3600*4):
        now = tick/4
        if tick%7200 == 0:
            data["fullness"] = max(15,data["fullness"]-8)
        if tick%72000 == 0:
            data["fullness"] = 95
        focus = 1200 <= now%3600 < 1500
        clip, frame, dx, _, delay = m.advance(now,data,int(now//3600)%24,
                                              (x,1400-x),focus,study=focus)
        x = min(1400,max(0,x+dx))
        if not (0<=data["energy"]<=100 and delay>0 and len(m.sequence)<=3):
            raise RuntimeError(f"Invalid scheduler state at {now}s")
        if clip != previous:
            counts[clip] += 1
            previous = clip
        if tick%600 == 599:
            yield now+.25, counts.copy()
