"""Repeatable visible Tk/Node profile using the in-memory production preview."""
import ctypes
import json
import os
import statistics
import time
import tkinter as tk

from developer_preview import DeveloperPreview, ProcessMetrics


class Profile(DeveloperPreview):
    def __init__(self, root):
        self.times = []
        self.cpu = []
        self.node = []
        self.paint = []
        self.memory = []
        self.counter = ProcessMetrics()
        super().__init__(root)
        self.live.rng.seed(22)
        self.start_test("cycle")
        self.root.after(20000, self.close)

    def display_body_frame(self, stamp, raw, direction):
        start = time.monotonic()
        super().display_body_frame(stamp, raw, direction)
        self.paint.append(1000*(time.monotonic()-start))
        self.times.append(start)
        self.cpu.append(time.process_time())
        if len(self.times)%15 == 1 and self.counter.get_memory:
            self.memory.append(self.counter.get_memory())
            reading = self.counter.worker_stats(self.live.worker, start).split()
            if len(reading)==6 and reading[2].endswith("%"):
                self.node.append((float(reading[2][:-1]),float(reading[4])))
        if not self.live.active:
            self.root.after_idle(self.close)

    def report(self):
        if len(self.times)<50 or self.problem:
            raise RuntimeError("Incomplete live profile")
        elapsed = self.times[-1]-self.times[0]
        gaps = [(b-a)*1000 for a,b in zip(self.times,self.times[1:])]
        stats = dict(frames=len(self.times),fps=len(gaps)/elapsed,
                     gap_p95_ms=statistics.quantiles(gaps,n=100)[94],
                     paint_mean_ms=statistics.mean(self.paint),
                     python_cpu=100*(self.cpu[-1]-self.cpu[0])/elapsed)
        if self.node:
            stats.update(node_cpu=statistics.mean(x for x,_ in self.node),
                         node_peak_mib=max(y for _,y in self.node),
                         python_peak_mib=max(self.memory))
        print(json.dumps({k:round(v,2) for k,v in stats.items()}))


if __name__=="__main__":
    if os.name=="nt":
        ctypes.windll.user32.SetProcessDPIAware()
    app=Profile(tk.Tk())
    app.root.mainloop()
    app.report()
