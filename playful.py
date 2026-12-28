"""Idle opportunities on the desktop floor. No capture, input or persistent locations."""
from collections import deque
from dataclasses import dataclass
import math

from desktop_world import IconPerch

SCENARIOS = {"investigate": "Investigate", "probe": "Forepaw", "hunt": "Cursor hunt",
             "hide": "Hide & peek", "burst": "Play burst", "auto": "Autonomous play"}


@dataclass(frozen=True)
class Interest:
    kind: str
    x: float
    y: float
    cover: object = None

    @property
    def cell(self):
        return round(self.x/80), round(self.y/80)


def interests(world, rects):
    if not world or world.support != world.ground or world.flight:
        return
    for surface in world.surfaces:
        if isinstance(surface, IconPerch):
            yield Interest("icon", (surface.lo+surface.hi)/2, surface.top)
    for index, rect in enumerate(rects):
        if rect.bottom < world.y-150 or rect.top > world.y:
            continue
        for side, x in ((1, rect.left), (-1, rect.right)):
            if not world.ground.contains(x) or (x-world.x)*side <= 0:
                continue
            if any(r.left <= x <= r.right and r.bottom > world.y-180 for r in rects[:index]):
                continue
            cover = (rect if rect.top <= world.y-220 and rect.bottom >= world.y
                     and rect.right-rect.left >= 304 else None)
            yield Interest("edge", x, max(rect.top, world.y-95), cover)


class Play:
    def __init__(self, now):
        self.due = now+12
        self.recent = deque(maxlen=6)
        self.last = None
        self.request = None
        self.target = None
        self.stage = None
        self.token = None
        self.pointer = None
        self.moved = -math.inf
        self.last_tick = now
        self.window = None
        self.distracted = False

    def track(self, now, pointer):
        if pointer and self.pointer and math.dist(pointer, self.pointer) >= 5:
            self.moved = now
        self.pointer = pointer

    def choose(self, now, data, motion, world, rects, pointer):
        forced = self.request
        if now < self.due or data["energy"] < 40 or data["fullness"] < 35:
            return None
        rng = motion.rng
        self.due = now+rng.uniform(5, 11)
        drive = (data["energy"]/100 * data["fullness"]/100 *
                 (data.get("temperament") or 100)/100 * (.7+data["affection"]/150))
        if motion.emotion == "playful":
            drive *= 1.6
        if not forced and (motion.emotion in ("startled","sleepy") or rng.random() > min(.95,drive)):
            return None
        options = []
        def offer(action, target, weight):
            if forced and forced != action:
                return
            if not forced and any(cell == target.cell and now < expiry for cell, expiry in self.recent):
                return
            options.append((action, target, weight*(.15 if self.last == action else 1)))
        for target in interests(world, rects):
            delta = target.x-world.x
            distance = abs(delta)
            if 95 <= distance <= 205 and 0 <= world.y-target.y <= 175:
                offer("investigate", target, 1+motion.curiosity)
                if distance <= 165 and world.y-target.y <= 85:
                    offer("probe", target, .85*drive)
            if (target.cover and 120 <= distance <= 144 and
                    world.ground.contains(world.x+math.copysign(275,delta))):
                offer("hide", target, .6)
        if data["energy"] >= 58:
            if pointer and data["tracking"] and (forced or now-self.moved < 2):
                x, y = pointer
                if (145 <= abs(x-world.x) <= 285 and abs(y-world.y) < 185 and
                        world.ground.contains(world.x+math.copysign(148,x-world.x))):
                    offer("hunt", Interest("cursor",x,y), 4*drive)
            direction = 1 if world.ground.hi-world.x > world.x-world.ground.lo else -1
            if world.ground.contains(world.x+direction*280):
                offer("burst", Interest("floor",world.x+direction*280,world.y), drive)
        if not options:
            return None
        action, target, _ = rng.choices(options, weights=[o[2] for o in options])[0]
        self.request = None
        self.last = action
        self.distracted = action == "hunt" and not forced and rng.random() < .14
        self.recent.append((target.cell,now+145))
        self.due = now+rng.uniform(48,105)
        return action, target

    def hide(self, now, motion, target, token):
        self.target = target
        self.stage = "hiding"
        self.token = token
        self.last_tick = now
        motion.request("walk", now, auto=True)

    def update_hide(self, now, pet):
        if not self.stage:
            return
        motion, world = pet.motion, pet.world
        if (not world or world.support != world.ground or self.target.cover not in pet.windows.rects
                or self.token != pet.interaction_id or pet.blocked() or pet.drag is not None
                or motion.clip not in ("walk","idle") or not pet.state.data["live_rig"]):
            self.stage = None
            if motion.clip == "walk" and motion.auto:
                motion.stop_walking(now)
            return
        if motion.clip == "idle":
            if self.stage == "hiding":
                self.stage = "waiting"
                self.reveal = now+motion.rng.uniform(.5,1.3)
                motion.decide = self.reveal+2
            elif self.stage == "waiting" and now >= self.reveal:
                self.stage = "peeking"
                motion.direction *= -1
                motion.request("walk",now,auto=True)
            elif self.stage == "peeking":
                self.stage = None
        elif self.stage == "peeking":
            # Ease the walk clock near the first glimpse of the face. Feet and
            # root always sample the same instant of the original walk.
            depth = (self.target.x-world.x)*motion.direction
            motion.start += min(.1,now-self.last_tick)*.82*math.exp(-((depth-50)/29)**2)
        self.last_tick = now

    def visible_span(self, left, width):
        rect = self.target.cover
        if self.target.x == rect.left:
            return 0, max(0, min(width, round(rect.left-left)))
        return max(0, min(width, round(rect.right-left))), width
