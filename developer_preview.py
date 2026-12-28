"""Windowed test scene for the desktop pet runtime. Run after prepare_assets.py."""
import ctypes
from ctypes import wintypes
import math
import os
import random
import time
import tkinter as tk
from tkinter import ttk
import traceback

from brain import PetState
from desktop_icons import perches
from desktop_world import FOOT, HALF, WindowRect, surfaces_from_rects
from icon_explore import IconTrip
from connected import ConnectedTrip
from playful import Play, SCENARIOS
from daily import SCENES, simulate
from motion import CLIPS, Motion
from pet import JUMP_CONTACT, Pet


TITLE = "Cute Kitten | Developer Testing Mode (Stage 22)"
CONNECTED = ("Connected Adventure", "Moving obstacle", "Interrupted climb", "Lost landing")
TOWER = WindowRect(3, 410, 350, 790, 648)
WALL = WindowRect(4, 410, 338, 790, 648)
MOUNT_STONES = ((124, 614, 220, 645), (214, 574, 310, 606))
STONES = ((148, 556, 244, 598), (168, 470, 264, 512), (197, 385, 293, 427))
WORK = (0, 0, 820, 648)
LEDGE = WindowRect(1, 410, 530, 790, WORK[3])
ADVENTURE_WINDOW = WindowRect(2, 350, 350, 760, WORK[3])
TEST_ICONS = ((148, 556, 244, 598), (192, 470, 288, 512), (227, 385, 323, 427))
START_X = 330
LEDGE_X = (LEDGE.left + LEDGE.right) / 2
LANDING_FRAME = 49


class PreviewState(PetState):
    """Use the production defaults and behaviour without reading or saving memory."""

    def load(self):
        pass

    def save(self):
        pass

    def __init__(self):
        super().__init__()
        self.data.update(energy=100, fullness=100, desktop_awareness=True,
                         desktop_explore=False, toy_auto=False, topmost=False)


class PreviewGeometry:
    """Supply a synthetic window ledge to the real desktop geometry and physics."""

    ok = True
    rects = (LEDGE,)
    last = 0.0

    def scan(self, now, work, force=False):
        self.last = now
        return surfaces_from_rects(self.rects, work)


class PreviewIcons:
    """Validate fixed icon rectangles through the production perch filter."""

    supported = True
    raw = TEST_ICONS

    def scan(self, now, work, rects, enabled):
        return perches(self.raw, work, rects) if enabled else []

    def clear(self):
        pass


class ProcessMetrics:
    """Sample this process's CPU time and Windows working set."""

    def __init__(self):
        self.sampled_at = time.monotonic()
        self.cpu = time.process_time()
        self.frames = 0
        self.get_memory = None
        if os.name == "nt":
            class MemoryCounters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                    (name, ctypes.c_size_t) for name in (
                        "peak_working_set", "working_set", "peak_paged_pool", "paged_pool",
                        "peak_nonpaged_pool", "nonpaged_pool", "pagefile", "peak_pagefile")
                ]

            kernel = ctypes.WinDLL("kernel32")
            kernel.GetCurrentProcess.restype = wintypes.HANDLE
            process = kernel.GetCurrentProcess()
            memory = ctypes.WinDLL("psapi").GetProcessMemoryInfo
            memory.argtypes = (wintypes.HANDLE, ctypes.POINTER(MemoryCounters), wintypes.DWORD)
            memory.restype = wintypes.BOOL
            counters = MemoryCounters()
            counters.cb = ctypes.sizeof(counters)

            def working_set(handle=process):
                if memory(handle, ctypes.byref(counters), counters.cb):
                    return counters.working_set / (1024 ** 2)
                return None

            self.get_memory = working_set
            self.kernel = kernel
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.c_void_p]*4
            self.previous_worker = None

    def worker_stats(self, worker, now):
        proc = worker.process if worker else None
        if not proc or not self.get_memory:
            return "Node idle"
        handle = self.kernel.OpenProcess(0x410, False, proc.pid)
        if not handle:
            return "Node unavailable"
        try:
            times = [ctypes.c_ulonglong() for _ in range(4)]
            ram = self.get_memory(handle)
            if ram is None or not self.kernel.GetProcessTimes(handle, *map(ctypes.byref, times)):
                return "Node unavailable"
            cpu = (times[2].value + times[3].value) / 1e7
            previous = self.previous_worker
            self.previous_worker = proc.pid, now, cpu
            usage = "…" if not previous or previous[0] != proc.pid else (
                f"{100*(cpu-previous[2])/(now-previous[1]):.1f}%")
            return f"Node CPU {usage}   RAM {ram:.1f} MiB"
        finally:
            self.kernel.CloseHandle(handle)

    def sample(self, now):
        elapsed = now - self.sampled_at
        if elapsed < 0.5:
            return None
        cpu = time.process_time()
        fps, usage = self.frames / elapsed, 100 * (cpu - self.cpu) / elapsed
        ram = self.get_memory() if self.get_memory is not None else None
        self.sampled_at, self.cpu, self.frames = now, cpu, 0
        return fps, usage, ram


class DeveloperPreview(Pet):
    def __init__(self, root):
        self.metrics = ProcessMetrics()
        self.landing_at = None
        self.previous_visual = None
        self.previous_animation = None
        self.rig_requested = False
        self.scenario = None
        self.changed = False
        self.summit = None
        super().__init__(root, state=PreviewState())
        self.start_test("reset")

    def create_canvas(self):
        self.root.title(TITLE)
        content = ttk.Frame(self.root, padding=(12,6))
        content.pack()
        header = ttk.Frame(content)
        header.pack(fill="x")
        self.worker_label = ttk.Label(header, text="Node idle")
        self.worker_label.pack(side="right")
        ttk.Label(header, text="Developer Testing Mode",
                  font=("Segoe UI", 16, "bold")).pack(side="left")

        metrics = ttk.Frame(content)
        metrics.pack(fill="x", pady=(3, 4))
        self.fps_label = ttk.Label(metrics, width=18, text="FPS  …")
        self.cpu_label = ttk.Label(metrics, width=22, text="Preview CPU  …")
        self.ram_label = ttk.Label(metrics, width=23, text="Preview RAM  …")
        self.animation_label = ttk.Label(metrics, width=43, text="Animation  Initializing")
        for label in (self.fps_label, self.cpu_label, self.ram_label, self.animation_label):
            label.pack(side="left")

        _, _, width, height = WORK
        floor = height - 4
        canvas = tk.Canvas(content, width=width, height=height, bg="#eaf0f6",
                           highlightthickness=0)
        canvas.pack()
        canvas.create_line(2, 15, 2, floor, fill="#526a83", width=4)
        canvas.create_text(15, 16, text="Climb wall", fill="#31485f", anchor="nw",
                           font=("Segoe UI", 10))
        for ledge, tag, label in ((LEDGE, "ledge", "Test ledge"),
                                  (ADVENTURE_WINDOW, "adventure", "Test window")):
            canvas.create_rectangle(ledge.left, ledge.top, ledge.right, floor,
                                    fill="#d7e2ee", outline="", tags=tag)
            canvas.create_line(ledge.left, ledge.top, ledge.right, ledge.top,
                               fill="#526a83", width=2, tags=tag)
            canvas.create_text(ledge.right - 12, ledge.top + 10, text=label,
                               fill="#31485f", anchor="ne", font=("Segoe UI", 10), tags=tag)
        for i, (left, top, right, bottom) in enumerate(TEST_ICONS, start=1):
            canvas.create_rectangle(left, top, right, bottom, fill="#d7e2ee",
                                    outline="#526a83", tags="icons")
            canvas.create_text((left + right) / 2, (top + bottom) / 2,
                               text=f"Test icon {i}", fill="#31485f", tags="icons")
        canvas.itemconfigure("adventure", state="hidden")
        canvas.itemconfigure("icons", state="hidden")
        canvas.create_line(0, floor, width, floor, fill="#526a83", width=2)

        controls = ttk.Frame(content)
        controls.pack(fill="x", pady=(4, 2))
        for index, (label, test) in enumerate((
            ("Walk", "walk"), ("Run", "run"), ("Climb", "climb"), ("Jump", "jump"),
            ("Drop & Land", "land"), ("Explore", "explore"),
            ("Window Adventure", "adventure"), ("Icon Adventure", "icons"),
            ("Head Tracking", "head"), ("Live Rig", "rig"), ("Reset", "reset"),
        )):
            row, column = divmod(index, 6)
            controls.columnconfigure(column, weight=1)
            ttk.Button(controls, text=label, command=lambda test=test: self.start_test(test)
                       ).grid(row=row, column=column, sticky="ew", padx=2, pady=2)
        scenarios = ttk.Frame(content)
        scenarios.pack(fill="x")
        for name in CONNECTED:
            ttk.Button(scenarios, text=name, command=lambda name=name: self.start_test(name)
                       ).pack(side="left", expand=True, fill="x", padx=2)
        play = ttk.Frame(content)
        play.pack(fill="x", pady=3)
        for key, label in SCENARIOS.items():
            ttk.Button(play, text=label, command=lambda key=key: self.start_test(key)
                       ).pack(side="left", expand=True, fill="x", padx=2)
        routines = ttk.Frame(content)
        routines.pack(fill="x")
        for key, label in SCENES.items():
            ttk.Button(routines, text=label, command=lambda key=key: self.start_test(key)
                       ).pack(side="left", expand=True, fill="x", padx=2)
        self.scenario_label = ttk.Label(content, wraplength=width)
        self.scenario_label.pack(fill="x")
        self.message_label = ttk.Label(content, wraplength=width)
        self.message_label.pack(fill="x")
        return canvas

    def work_area(self):
        return WORK

    def window_source(self):
        return PreviewGeometry()

    def icon_source(self):
        return PreviewIcons()

    def bind_canvas(self):
        # The preview accepts input through its test buttons.
        pass

    def hunt_passthrough(self, enabled):
        # This is a normal window. Keep the scenario controls interactive.
        return True

    def pointer(self):
        x, y = super().pointer()
        if (x, y) == (-1, -1):
            return x, y
        x, y = x - self.canvas.winfo_rootx(), y - self.canvas.winfo_rooty()
        if self.scenario == "cycle":
            return 455,597
        if self.scenario == "hunt" and not (0 <= x <= WORK[2] and 0 <= y <= WORK[3]):
            return 455, 597
        return x, y

    def position(self):
        x, y = round(self.x), round(self.y)
        if (x, y) == self.last_geometry:
            return
        if self.last_geometry is not None:
            old_x, old_y = self.last_geometry
            self.canvas.move(self.eye_sprite, x - old_x, y - old_y)
        self.canvas.coords(self.sprite, x, y + 54)
        self.last_geometry = x, y

    def place_eyes(self, x, y):
        self.canvas.coords(self.eye_sprite, round(self.x) + x, round(self.y) + 54 + y)

    def caption(self, now):
        message = self.problem or (self.bubble if now < self.bubble_until else "")
        if message != self.last_label:
            self.message_label.configure(text=message)
            self.last_label = message

    def callback_error(self, kind, exc, tb):
        self.problem = f"{kind.__name__}: {exc}"
        self.caption(time.monotonic())
        traceback.print_exception(kind, exc, tb)

    def start_test(self, test):
        now = time.monotonic()
        self.cancel_climb(now)
        self.live.cancel(now)
        self.interaction_id += 1
        self.route = self.air_action = self.air_started = self.air_kind = self.air_direction = None
        self.landing_at = None
        self.rig_requested = False
        self.problem = self.bubble = ""
        self.scenario = test
        self.playful = Play(now)
        self.summit = None
        self.changed = False
        connected = test in CONNECTED
        self.simulation = None
        self.motion = Motion(now, random.Random(18) if connected else
                             random.Random(20) if test in SCENES else None, daily=test in SCENES)
        if connected:
            self.state.data["explore_visits"] = [0]*9
            self.state.data["temperament"] = 100
        direct = test in ("Connected Adventure", "Interrupted climb")
        self.icons.raw = MOUNT_STONES if direct else STONES if connected else TEST_ICONS
        self.canvas.delete("fixture")
        self.motion.first = False
        self.motion.direction = 1
        self.head.fixed = None
        explore = connected or test in ("explore", "adventure", "icons")
        self.state.data.update(energy=100, fullness=100,
                               edge_climb=connected or test in ("climb", "adventure"),
                               live_rig=False, desktop_explore=explore,
                               icon_explore=connected or test == "icons")
        self.windows.rects = (ADVENTURE_WINDOW if test == "adventure" else LEDGE,)
        for tag, visible in (("ledge", test != "adventure"),
                             ("adventure", test == "adventure"), ("icons", test == "icons")):
            self.canvas.itemconfigure(tag, state="normal" if visible and not connected else "hidden")
        if connected:
            self.windows.rects = (WALL if direct else TOWER,)
            self.draw_fixture()
            self.icon_due = self.climb.window_due = now
            self.climb.due = now + 100
        w = self.world
        w.x = 237 if direct else 261 if connected else {"climb": 212, "icons": 261}.get(test, START_X)
        w.snap_ground()
        w.landed = False
        w.sync(self.work(), self.desktop_platforms(now, force=True), now)
        w.next_explore = now if explore else math.inf
        if test == "adventure":
            self.climb.window_due = now
            self.climb.due = now + 90
        elif test == "icons":
            self.icon_due = now
        self.x, self.y = w.x - HALF, w.y - FOOT

        if test in SCENES:
            self.scenario_label.configure(text={
                "rise":"Waking from a nap. Watch the first choice after standing.",
                "cycle":"Stalk the practice dot, pounce, then settle.",
                "unwind":"Investigate the edge near nap time, then rest.",
                "interrupt":"A petting request interrupts a seated hold after four seconds.",
                "daily":"Free choice with desktop exploration and live play enabled.",
                "long":"Accelerated scheduler simulation. The kitten rests in real time."
            }[test])
            self.canvas.itemconfigure("ledge",state="hidden")
            self.windows.rects = (TOWER,) if test in ("daily","unwind") else ()
            self.icons.raw = MOUNT_STONES if test=="daily" else ()
            self.draw_fixture()
            w.x = 240 if test=="cycle" else 280
            w.snap_ground()
            self.x = w.x-HALF
            self.state.data.update(live_rig=test in ("cycle","daily","unwind"),
                                   desktop_explore=test=="daily",icon_explore=test=="daily",
                                   edge_climb=test=="daily",affection=78,temperament=100)
            self.live.due, self.live.idle_due = now+45, now+30
            if test in ("rise","long"):
                self.motion.enter("sleep",now)
                self.motion.auto = True
                self.motion.nap_end = now+(1.5 if test=="rise" else 120)
                if test=="long":
                    self.simulation = simulate()
                    self.root.after(10,self.sim_batch,self.simulation)
            elif test=="interrupt":
                self.motion.request("sit",now,auto=True)
                self.interrupt_at = now+4
            elif test=="daily":
                w.next_explore = now+15
                self.playful.due = now+1
            else:
                self.playful.request = "hunt" if test=="cycle" else "investigate"
                self.playful.due = now+.45
                self.motion.decide = now+3
                if test=="cycle":
                    self.canvas.create_oval(449,591,461,603,fill="#bf5c36",outline="",tags="fixture")
                else:
                    self.state.data["energy"] = 44
                    self.motion.nap_due = now+1
            self.prompt()
            return
        if test in SCENARIOS:
            self.playful.request = None if test=="auto" else test
            # Render the starting stance before reserving the asynchronous rig.
            self.playful.due = now + .45
            self.state.data.update(live_rig=True, affection=78)
            self.windows.rects = (TOWER,) if test in ("hide","auto") else ()
            self.icons.raw = ((332,584,428,636),) if test in ("investigate","probe") else ()
            self.canvas.itemconfigure("ledge", state="hidden")
            self.draw_fixture()
            w.x = 280 if self.windows.rects else 240
            w.snap_ground()
            self.x = w.x-HALF
            self.scenario_label.configure(text=SCENARIOS[test] if test!="hunt" else
                "Move the pointer near the kitten. The dot is the target when the pointer leaves the scene.")
            if test=="hunt":
                self.canvas.create_oval(449,591,461,603,fill="#bf5c36",outline="",tags="fixture")
            self.prompt()
            return
        self.live.due, self.live.idle_due = now+25, now+10
        scenario = test if connected else {
            "reset": "Choose a test. Each button starts a fresh scene.",
            "walk": "Walk across the floor using the original walk cycle.",
            "run": "Run across the floor using the original run cycle.",
            "climb": "Approach the left wall, climb using the skeletal rig, and return to the floor.",
            "jump": "Jump from the floor to the test ledge.",
            "land": "Drop onto the ledge and play the landing recovery.",
            "explore": "Autonomous exploration is on. Reset stops it.",
            "adventure": "Stage 16. Climb the test window, rest, then take the natural return leap.",
            "icons": "Stage 17. Explore the test icons and retrace the route to the floor.",
            "head": "Move the pointer around the seated kitten to test v6.4.3 head tracking.",
            "rig": "Run an existing live skeletal routine on the floor.",
        }[test]
        self.scenario_label.configure(text=scenario)
        if test in ("walk", "run"):
            self.motion.request(test, now)
        elif test == "climb":
            self.problem = "" if self.climb.start(w, self.windows.rects, -1, now,
                                                  self.interaction_id) else "Climb could not start."
        elif test == "jump":
            ledge = next(surface for surface in w.surfaces if surface.id == LEDGE.id)
            if not self.start_flight(now, ledge, LEDGE_X):
                self.problem = "The test ledge could not be reached."
        elif test == "land":
            w.drop(now, LEDGE_X, LEDGE.top - 106)
            self.air_started, self.air_kind = now, "fall"
        elif test == "head":
            self.motion.next_sit_view = "sit_front"
            self.motion.request("sit", now)
            self.motion.hold_until = math.inf
        elif test == "rig":
            self.live.demo = self.rig_requested = self.state.data["live_rig"] = True
        self.prompt()

    def sim_batch(self, simulation):
        if simulation is not self.simulation or self.closed:
            return
        seconds, counts = next(simulation)
        self.scenario_label.configure(text=f"Simulated {seconds/3600:.2f} / 24 h    "
            f"{sum(counts.values())} clip starts    {counts['sleep']} naps    {len(counts)} different clips")
        if seconds < 86400:
            self.root.after(5,self.sim_batch,simulation)

    def desktop_platforms(self, now, force=False):
        if self.scenario in ("investigate","probe"):
            return self.icons.scan(now,self.work(),(),True)
        return super().desktop_platforms(now,force)

    def draw_fixture(self):
        self.canvas.delete("fixture")
        for rect in self.windows.rects:
            self.canvas.create_rectangle(rect.left, rect.top, rect.right, rect.bottom,
                                         fill="#d7e2ee", outline="#526a83", tags="fixture")
        for box in self.icons.raw:
            self.canvas.create_rectangle(*box, fill="#bedbd5", outline="#39786d", tags="fixture")
        self.canvas.tag_lower("fixture", self.sprite)

    def change_scene(self):
        if self.changed or self.scenario not in CONNECTED:
            return
        route = self.route
        if self.scenario == "Interrupted climb" and self.climb.active and self.climb.active.rise > 45:
            self.windows.rects = ()
        elif isinstance(route, ConnectedTrip) and route.index == 2:
            if self.scenario == "Moving obstacle" and not self.world.flight:
                self.windows.rects = (WindowRect(3, 480, 350, 800, 648),)
            elif self.scenario == "Lost landing" and self.world.flight:
                self.icons.raw = STONES[:2]
            else:
                return
        else:
            return
        self.changed = True
        self.draw_fixture()
        self.scenario_label.configure(text=self.scenario + " · geometry changed")

    def physics_tick(self, now, data):
        # Hold the exact contact point for the existing jump clip's recovery
        # frames. The base physics still handles collision and route bookkeeping.
        if self.landing_at is None:
            if isinstance(self.route, IconTrip):
                return super().physics_tick(now, data)
            airborne = self.world.flight is not None
            override = super().physics_tick(now, data)
            if not (airborne and self.world.flight is None and self.world.landed_at == now):
                return override
            self.landing_at = now
        jump = CLIPS["jump"]
        frame = LANDING_FRAME + int((now - self.landing_at) * jump["fps"])
        if frame >= jump["n"]:
            self.landing_at = None
            return super().physics_tick(now, data)
        self.motion.account(now, data)
        self.motion.last = now
        self.x = self.world.x - HALF
        self.y = self.world.y - 54 - JUMP_CONTACT[frame]
        return "jump", frame, 1 / jump["fps"]

    def animation_state(self):
        if self.climb.active:
            climb = self.climb.active
            action = {"ledge": "Window climb", "ledgejump": "Window return"}.get(climb.style, "Climb")
            return f"{action} · {climb.stage} · {climb.rise:.0f} px"
        if self.live.active:
            return f"Live rig · {self.live.active.phase}"
        if self.playful.stage:
            return self.playful.stage.title()
        clip, frame, _ = self.last_stamp or ("idle", 0, 1)
        if self.landing_at is not None:
            return f"Landing · frame {frame}"
        if self.world.flight:
            clip = "Jump airborne" if self.world.flight.kind == "jump" else "Falling"
        if isinstance(self.route, ConnectedTrip):
            state = "Retreat" if self.route.recovering else "Connected"
            return f"{state} · {clip.capitalize()} · {frame}"
        if isinstance(self.route, IconTrip):
            return f"Icon trip · {clip.capitalize()} · frame {frame}"
        if clip == "head643":
            return f"v6.4.3 head tracking · {frame}"
        return f"{clip.replace('_', ' ').capitalize()} · frame {frame}"

    def step(self):
        now = time.monotonic()
        if self.scenario=="interrupt" and not self.changed and now>=self.interrupt_at:
            self.changed = True
            self.perform("pet")
        if self.scenario in SCENARIOS:
            self.live.due = self.live.idle_due = math.inf
            if self.playful.last:
                if self.scenario=="auto":
                    self.playful.due = min(self.playful.due, now+15)
                else:
                    self.playful.due = math.inf
        self.change_scene()
        if self.scenario in CONNECTED and self.world.support and self.world.support == self.summit:
            self.motion.decide = now + 2
        ascending = self.climb.active and self.climb.active.style == "ledge"
        if (not self.state.data["desktop_explore"] and self.motion.clip == "idle"
                and not self.motion.sequence and self.scenario!="auto" and self.scenario not in SCENES):
            # The regular scheduler remains active for the exploration test.
            self.motion.decide = now + 7
        super().step()
        if ascending and not self.climb.active and self.world.support and self.world.support.id > 0:
            self.summit = self.world.support
            if self.scenario in CONNECTED:
                self.world.next_explore = now + 3
        if self.rig_requested and not (self.live.demo or self.live.active):
            self.rig_requested = self.state.data["live_rig"] = False
        visual = (self.last_stamp, self.last_eye_stamp, self.last_geometry)
        if visual != self.previous_visual:
            self.metrics.frames += 1
            self.previous_visual = visual
        animation = self.animation_state()
        if self.previous_animation != animation:
            self.animation_label.configure(text=f"Animation  {animation}")
            self.previous_animation = animation
        sample = self.metrics.sample(time.monotonic())
        if sample is not None:
            self.worker_label.configure(text=self.metrics.worker_stats(self.climb.worker or self.live.worker, now))
            fps, cpu, ram = sample
            self.fps_label.configure(text=f"FPS  {fps:.1f}")
            self.cpu_label.configure(text=f"Preview CPU  {cpu:.1f}%")
            ram_readout = f"{ram:.1f} MiB" if ram is not None else "unavailable"
            self.ram_label.configure(text=f"Preview RAM  {ram_readout}")


def main():
    if os.name == "nt":
        ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    DeveloperPreview(root)
    root.mainloop()


if __name__ == "__main__":
    main()
