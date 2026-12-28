"""Isolated, real-time developer preview. No screen capture or saved pet state."""
import argparse
import json
import os
from pathlib import Path
import ctypes
import time
import tkinter as tk

from developer_preview import DeveloperPreview, ProcessMetrics

# All movements use production paths. Only the scene, pointer and stimuli are scripted.
REVIEW = (("walk",6),("run",5),("jump",5),("land",4),("climb",18),
          ("Window Adventure",30),("icons",24),("cycle",18),("groom",7),
          ("stretch",7),("unwind",32),("rise",13),("interrupt",10),
          ("Interrupted climb",18),("Moving obstacle",20),("Lost landing",20))
SOAK = (("daily",1200),)+REVIEW+(("daily",1800),)


class Watch:
    def __init__(self):
        self.last = None
        self.since = 0
        self.baseline = {}
        self.children = {}

    def observe(self, now, proc):
        if proc is not None:
            self.children[proc] = now

    def checks(self, now, phase, signature, ram):
        if signature!=self.last:
            self.last,self.since = signature,now
        flags=[]
        if now-self.since>30:
            flags.append("unchanged_animation")
        if ram is not None:
            baseline=self.baseline.setdefault(phase,ram)
            if ram>baseline+64:
                flags.append("memory_growth")
        for proc,seen in list(self.children.items()):
            if proc.poll() is not None:
                del self.children[proc]
            elif now-seen>5:
                flags.append("worker_still_running")
        return flags


class Stability(DeveloperPreview):
    def __init__(self, root, log, review, hours):
        self.log=log
        self.watch=Watch()
        self.meter=ProcessMetrics()
        self.started=time.monotonic()
        self.program=REVIEW if review else SOAK
        self.review=review
        self.index=0
        self.exceptions=0
        self.reported=False
        self.finished=False
        self.phase="startup"
        self.issue=False
        super().__init__(root)
        self.root.title("Cute Kitten | Stage 22 stability test")
        self.root.after(50,self.advance_scene)
        self.root.after(2000,self.sample)
        if not review:
            self.root.after(hours*3600000,self.complete)

    def pointer(self):
        return (455,597) if self.scenario=="cycle" else (640,410)

    def record(self,event,**values):
        row=dict(seconds=round(time.monotonic()-self.started,2),event=event,
                 scene=self.phase,exceptions=self.exceptions,**values)
        self.log.write(json.dumps(row,allow_nan=False)+"\n")
        self.log.flush()

    def callback_error(self,kind,exc,tb):
        self.exceptions+=1
        self.issue=True
        self.record("exception",kind=kind.__name__)

    def advance_scene(self):
        if self.index==len(self.program):
            if self.review:
                self.complete()
                return
            self.index=0
        self.phase,seconds=self.program[self.index]
        self.index+=1
        key={"Window Adventure":"adventure","groom":"reset","stretch":"reset"}.get(self.phase,self.phase)
        self.start_test(key)
        if self.phase in ("groom","stretch"):
            self.motion.request(self.phase,time.monotonic())
            self.scenario_label.configure(text=self.phase.title())
        self.reported=False
        self.record("begin")
        self.root.after(seconds*1000,self.advance_scene)

    def step(self):
        before=self.previous_visual
        super().step()
        if self.previous_visual!=before:
            self.meter.frames+=1
        worker=self.climb.worker or self.live.worker
        if worker:
            self.watch.observe(time.monotonic(),worker.process)
        if self.problem and not self.reported:
            self.reported=self.issue=True
            self.record("runtime_warning")

    def sample(self):
        now=time.monotonic()
        fps,cpu,ram=self.meter.sample(now)
        worker=self.climb.worker or self.live.worker
        stats=self.meter.worker_stats(worker,now).split()
        flags=self.watch.checks(now,self.phase,self.previous_visual,ram)
        if flags:
            self.issue=True
        self.record("sample",clip=self.motion.clip,fps=round(fps,2),cpu=round(cpu,2),
                    ram_mib=round(ram,2) if ram is not None else None,
                    worker="active" if len(stats)==6 else stats[1],
                    worker_cpu=float(stats[2][:-1]) if len(stats)==6 and stats[2].endswith("%") else None,
                    worker_mib=float(stats[4]) if len(stats)==6 else None,flags=flags)
        self.root.after(2000,self.sample)

    def complete(self):
        self.finished=True
        self.close()

    def close(self):
        if self.closed:
            return
        workers=[w for w in (self.live.worker,self.climb.worker) if w]
        super().close()
        for worker in workers:
            if worker.thread:
                worker.thread.join(3)
                if worker.thread.is_alive():
                    self.issue=True
        remaining=sum(p.poll() is None for p in self.watch.children)
        self.issue |= remaining>0
        self.record("complete" if self.finished else "stopped",workers_remaining=remaining,
                    review_needed=self.issue)


def main():
    if os.name=="nt":
        ctypes.windll.user32.SetProcessDPIAware()
    parser=argparse.ArgumentParser()
    parser.add_argument("--hours",type=int,choices=(2,3,4),default=2)
    parser.add_argument("--review",action="store_true")
    options=parser.parse_args()
    folder=Path(os.environ.get("LOCALAPPDATA",Path.home()))/"CuteKittenDiagnostics"
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/f"preview-{time.time_ns()}.jsonl"
    print("Diagnostics",path,flush=True)
    with path.open("x",encoding="utf-8") as log:
        app=Stability(tk.Tk(),log,options.review,options.hours)
        app.root.mainloop()
        return int(app.issue or not app.finished)


if __name__=="__main__":
    raise SystemExit(main())
