"""Bounded, reversible mixed-surface excursions using the Stage 17 controller."""
from collections import deque

from desktop_world import IconPerch, clamp
from edge_climb import jump_plans_from, ledge_plans
from icon_explore import IconTrip, arc_clear, center
from intelligent_explore import Waypoint, zone


def neighbors(world, source, x):
    candidates = []
    for target in world.surfaces:
        if not target.id or target.id == source.id or abs(target.top-source.top) > 175:
            continue
        # Leave room for substep interpolation at a ledge boundary.
        inset = min(3, (target.hi-target.lo)/2)
        tx = center(target) if isinstance(target, IconPerch) else clamp(x, target.lo+inset, target.hi-inset)
        if abs(tx-x) <= 340:
            candidates.append((target, tx))
    return sorted(candidates, key=lambda pair: abs(pair[1]-x))[:8]


class ConnectedTrip(IconTrip):
    @staticmethod
    def clear(w, rects, source, x, target, tx):
        return (source.contains(x) and target.contains(tx) and
                arc_clear(w, rects, x, source.top, tx, target, source=source))

    @classmethod
    def begin(cls, w, rects, data, rng, now, token):
        if w.flight or w.support != w.ground or data["energy"] < 65 or data["fullness"] < 45:
            return None
        roots = sorted((p for p in w.surfaces if isinstance(p, IconPerch)
                        and 24 <= w.y-p.top <= 175), key=lambda p: abs(center(p)-w.x))
        queue = deque()
        for root in roots[:6]:
            tx = center(root)
            launch = clamp(tx + (65 if tx <= w.x else -65), w.ground.lo, w.ground.hi)
            if abs(launch-w.x) > 320:
                continue
            if cls.clear(w, rects, w.ground, launch, root, tx) and cls.clear(
                    w, rects, root, tx, w.ground, launch):
                queue.append((launch, [(root, tx)]))
        choices = []
        mounts = {}
        # Explicit expansion budget even on crowded desktops.
        for _ in range(32):
            if not queue:
                break
            launch, path = queue.popleft()
            source, x = path[-1]
            if isinstance(source, IconPerch):
                if source not in mounts:
                    mounts[source] = [
                        (rect, side, start) for _, rect, dest, side, _, start, _ in
                        ledge_plans(w, rects, perch=source)
                        if jump_plans_from(w, rects, dest, start+side*303)
                    ]
                for rect, side, start in mounts[source]:
                    previous, px = path[-2] if len(path)>1 else (w.ground, launch)
                    if (cls.clear(w, rects, previous, px, source, start) and
                            cls.clear(w, rects, source, start, previous, px)):
                        choices.append((len(path)+4+rng.random(), launch,
                                        path[:-1]+[(source,start)], (rect,side)))
            else:
                visits = data["explore_visits"][zone(w.work, x, source.top)]
                score = len(path) + rng.uniform(0, 1.3) - min(2, visits * .2)
                choices.append((score, launch, path, None))
            if len(path) >= 5:
                continue
            for target, tx in neighbors(w, source, x):
                if isinstance(target, IconPerch) and target.top >= source.top:
                    continue
                if any(p.id == target.id for p, _ in path):
                    continue
                if cls.clear(w, rects, source, x, target, tx) and cls.clear(
                        w, rects, target, tx, source, x):
                    queue.append((launch, path + [(target, tx)]))
        if not choices:
            return None
        _, launch, path, mount = max(choices, key=lambda choice: choice[0])
        trip = cls((0, launch, [p for p, _ in path]), w, now, token)
        trip.mount = mount
        trip.outbound = len(path)
        trip.stops = path + path[-2::-1] + [(w.ground, launch)]
        trip.recovering = False
        trip.look_until = now + rng.uniform(.25, .65)
        return trip

    def retreat(self, w, rects):
        queue = deque([(w.support, w.x, [])])
        seen = {w.support}
        for _ in range(20):
            if not queue:
                break
            source, x, path = queue.popleft()
            for offset in (0, -170, 170, -320, 320):
                tx = clamp(x+offset, w.ground.lo, w.ground.hi)
                if self.clear(w, rects, source, x, w.ground, tx):
                    return path + [(w.ground, tx)]
            for target, tx in neighbors(w, source, x):
                if target not in seen and self.clear(w, rects, source, x, target, tx):
                    seen.add(target)
                    queue.append((target, tx, path + [(target, tx)]))
        return []

    def next(self, w, data, rng, now, token, rects=()):
        if (token != self.token or now >= self.deadline or w.work != self.original_work
                or not data.get("icon_explore") or not data.get("edge_climb")):
            return "abort", None
        if now < self.look_until:
            return "look", Waypoint("look", self.launch, w.ground)
        if self.mount and self.index == self.outbound and now >= self.ready_at:
            if self.mount[0] in rects and w.support == self.high:
                return "mount", self.mount
            self.mount = None
            self.recovering = True
        action, point = super().next(w, data, rng, now, token, rects)
        if action == "abort" and w.support and w.support.id and self.replans < 3:
            path = self.retreat(w, rects)
            if path:
                self.replans += 1
                self.recovering = True
                self.mount = None
                self.stops = self.stops[:self.index] + path
                self.route_geometry = self.prepare_at = None
                return "wait", None
        if action == "wait" and self.landed_at is not None and now-self.landed_at >= .69:
            if self.index < len(self.stops):
                if self.mount and self.index == self.outbound:
                    return "look", Waypoint("look", w.x+self.mount[1]*148, w.support)
                return "look", Waypoint("look", self.stops[self.index][1], w.support)
        return action, point

    def landed(self, now, w=None):
        super().landed(now, w)
        if w and w.support and self.index < len(self.stops):
            self.ready_at = now + .78
            if self.mount and self.index == self.outbound:
                self.ready_at = now + 1.25
