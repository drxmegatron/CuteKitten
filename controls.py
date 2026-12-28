"""Compact Tk controls shared by the desktop pet and its isolated preview."""
from pathlib import Path
import subprocess
import shutil
import sys
import time
import math
import tkinter as tk
from tkinter import ttk

from coats import LABELS

BG = "#f2f5fb"
INK = "#192e49"
MUTED = "#4d6380"
ACCENT = "#215ba8"
MODES = ("Autonomous", "Study", "Quiet")
ACTIONS = ("Pet", "Feed", "Play", "Talk", "Sleep", "Explore")
GROUPS = {
    "Appearance and size": (("Always on top","topmost"), ("Eye tracking","tracking"),
                            ("Head tracking","head_tracking")),
    "Movement and exploration": (("Roaming","roam"), ("Desktop awareness","desktop_awareness","desktop"),
        ("Auto explore","desktop_explore","explore"), ("Smart routes","intelligent_explore","intelligent"),
        ("Icon perches","icon_explore","icons"), ("Edge climbing","edge_climb","climb"),
        ("Automatic ball","toy_auto","toy"), ("Gentle throws","gentle_throw")),
    "Local AI and voice": (("Local AI","ai"),),
    "Manual animations": (),
    "Performance": (("Smooth motion","smooth_motion"), ("Live rig","live_rig","live"),
                    ("Expressions","live_expressions","live expressions"),
                    ("Cached motion","lifelike_motion","lifelike")),
}
MANUAL = ("Walk","Run","Jump","Stretch","Sit","Groom","Yawn","Chase","Surprise me",
          "Ball","Climb demo","Live demo","Live idle","Lifelike demo","Jump down")


def mode(pet):
    return "Study" if pet.focus_end else "Quiet" if pet.state.data["quiet"] else "Autonomous"


def select_mode(pet, name):
    if name == "Study":
        if pet.state.data["quiet"]:
            pet.toggle("quiet")
        if not pet.focus_end:
            pet.focus()
    else:
        if pet.focus_end or pet.break_end:
            pet.command("cancel focus")
        if pet.state.data["quiet"] != (name=="Quiet"):
            pet.toggle("quiet")
        if name=="Autonomous" and not pet.state.data["roam"]:
            pet.toggle("roam")


class Controls:
    def __init__(self, pet, window):
        self.pet, self.window = pet, window
        self.notice = ""
        self.until = 0
        self.large = False
        self.previous = None
        self.pages = {}
        self.switches = []
        window.configure(bg=BG)
        window.resizable(False,False)
        window.protocol("WM_DELETE_WINDOW",window.withdraw)
        window.bind("<Escape>",lambda e: self.back())
        self.style = ttk.Style(window)
        if "Kitten.border" not in self.style.element_names():
            self.style.element_create("Kitten.border","from","clam","Button.border")
        self.styles()
        top = tk.Frame(window,bg=INK)
        top.pack(fill="x")
        self.nav = self.button(top,"Settings",lambda:self.open("Settings") if self.page=="Home" else self.back())
        self.nav.pack(side="right",padx=12,pady=10)
        self.title = tk.Label(top,font=("Segoe UI",13,"bold"),fg="white",bg=INK)
        self.title.pack(side="left",padx=14,pady=10)
        self.body = tk.Frame(window,bg=BG)
        self.body.pack(fill="both",padx=12,pady=(10,0))
        self.footer = tk.Label(window,bg=BG,fg=MUTED,justify="left",anchor="w",
                               font=("Segoe UI",9),wraplength="240p",height=2)
        self.footer.pack(fill="x",padx=15,pady=(4,8))
        home = self.make_page("Home")
        self.mood = self.label(home,"",11)
        self.mood.pack(anchor="w",padx=4,pady=(0,6))
        stats = tk.Frame(home,bg=BG)
        stats.pack(fill="x")
        self.stats = {}
        for i,(key,color) in enumerate((("energy","#138375"),("fullness","#356ac3"),("affection","#bb4773"))):
            card = tk.Frame(stats,bg="white")
            card.pack(side="left",expand=True,fill="both",padx=3)
            value = tk.Label(card,bg="white",fg=INK,font=("Segoe UI",12,"bold"))
            value.pack(pady=(5,0))
            tk.Label(card,text=key.title(),bg="white",fg=MUTED,font=("Segoe UI",9)).pack()
            track = tk.Frame(card,bg="#e1e8f2",height=4)
            track.pack(fill="x",padx=9,pady=(5,9))
            bar = tk.Frame(track,bg=color)
            self.stats[key] = value,bar
        self.section(home,"Everyday")
        self.actions = self.grid(home,[(a,lambda a=a:self.action(a)) for a in ACTIONS],3)
        self.section(home,"Behaviour")
        self.modes = self.grid(home,[(n,lambda n=n:self.choose(n)) for n in MODES],3)
        settings = self.make_page("Settings")
        self.grid(settings,[(n,lambda n=n:self.open(n)) for n in GROUPS]+[
            ("Developer Testing Mode",self.developer),("Exit Cute Kitten",pet.close)],1)
        for name, entries in GROUPS.items():
            page = self.make_page(name)
            buttons = self.grid(page,[(row[0],lambda row=row:self.switch(*row)) for row in entries],2)
            self.switches.extend((buttons[row[0]],row[0],row[1]) for row in entries)
        page = self.pages["Appearance and size"]
        self.section(page,"Coat")
        self.grid(page,[(label,lambda k=k:self.tell(pet.set_coat(k))) for k,label in LABELS.items()],2)
        self.section(page,"Panel size · kitten stays at original scale")
        self.grid(page,[("Standard",lambda:self.resize(False)),("Large",lambda:self.resize(True))],2)
        page = self.pages["Movement and exploration"]
        self.grid(page,[("Resume roaming",pet.resume),("Return to taskbar",pet.dock),
                        ("Explore icons",lambda:self.run("icons now")),("Find routes",lambda:self.run("desktop map"))],2)
        page = self.pages["Local AI and voice"]
        self.label(page,"Use Speak in Talk for local voice input.").pack(pady=8)
        self.grid(page,[("Talk and voice",pet.open_chat)],1)
        page = self.pages["Manual animations"]
        self.grid(page,[(a,lambda a=a:self.run(a.lower())) for a in MANUAL],3)
        self.section(page,"Timer")
        self.grid(page,[("Study 25 min",self.study25),("Break",lambda:self.run("break"))],2)
        self.open("Home")
        window.update_idletasks()
        window.minsize(window.winfo_reqwidth(),1)

    def styles(self):
        for key,bg,fg,hover in (("Pet","white",INK,"#dceaff"),("Active",ACCENT,"white","#184a8e")):
            name = key+".TButton"
            self.style.layout(name,[("Kitten.border",{"sticky":"nswe","children":[
                ("Button.focus",{"sticky":"nswe","children":[("Button.padding",{"sticky":"nswe",
                 "children":[("Button.label",{"sticky":"nswe"})]})]})]})])
            self.style.configure(name,font=("Segoe UI",11 if self.large else 10),
                padding=("6p","6p" if self.large else "4p"),background=bg,foreground=fg,
                bordercolor="#ccd8e9",lightcolor=bg,darkcolor=bg,anchor="center")
            self.style.map(name,background=[("pressed","#739dd3"),("active",hover)],
                           foreground=[("disabled","#78889e"),("!disabled",fg)])

    def resize(self, large):
        self.large = large
        self.styles()

    def button(self,parent,label,action):
        return ttk.Button(parent,text=label,command=action,style="Pet.TButton",width=-10)

    def label(self,parent,text,size=10):
        return tk.Label(parent,text=text,bg=BG,fg=INK,font=("Segoe UI",size,"bold"))

    def section(self,parent,text):
        self.label(parent,text).pack(anchor="w",padx=4,pady=(9,2))

    def grid(self,parent,items,columns):
        row = tk.Frame(parent,bg=BG)
        row.pack(fill="x")
        result = {}
        for i,(name,callback) in enumerate(items):
            row.columnconfigure(i%columns,weight=1,uniform="cell")
            result[name] = self.button(row,name,callback)
            result[name].grid(row=i//columns,column=i%columns,padx=3,pady=3,sticky="ew")
        return result

    def make_page(self,name):
        page = self.pages[name] = tk.Frame(self.body,bg=BG)
        return page

    def open(self,name):
        for page in self.pages.values():
            page.pack_forget()
        self.page = name
        self.pages[name].pack(fill="x")
        self.title.configure(text={"Home":"Cute Kitten","Movement and exploration":"Movement"}.get(name,name))
        self.nav.configure(text={"Home":"Settings","Settings":"Done"}.get(name,"Back"))
        self.notice = ""
        self.previous = None
        self.refresh()

    def back(self):
        if self.page=="Home":
            self.window.withdraw()
        else:
            self.open("Settings" if self.page in GROUPS else "Home")

    def tell(self,message):
        self.notice = message or ""
        self.until = time.monotonic()+5
        self.refresh()

    def run(self,cmd):
        if cmd in ("live on","live demo","live idle","climb on","climb demo"):
            tools=Path(__file__).parent/"tools"
            if not shutil.which("node") or not (tools/"kitten.png").is_file():
                self.tell("Live motion needs Node.js 22+ and Setup_Live_Rig.cmd.")
                return
        self.tell(self.pet.command(cmd))

    def switch(self,label,key,cmd=None):
        if cmd:
            self.run(cmd+(" off" if self.pet.state.data[key] else " on"))
        else:
            self.pet.toggle(key)
            self.tell("")

    def choose(self,name):
        select_mode(self.pet,name)
        self.tell("")

    def study25(self):
        if self.pet.state.data["quiet"]:
            self.pet.toggle("quiet")
        self.run("study 25")

    def action(self,name):
        if name=="Talk":
            self.pet.open_chat()
        elif name=="Explore":
            if not self.pet.world:
                self.open("Movement and exploration")
                self.tell("Enable Desktop awareness to explore windows.")
            else:
                self.run("explore now")
        else:
            self.run("wake" if name=="Sleep" and self.pet.motion.sleeping else name.lower())

    def developer(self):
        preview=Path(__file__).with_name("developer_preview.py")
        if not preview.is_file():
            self.tell("Developer preview missing. Check the installation.")
            return
        try:
            if not getattr(self,"process",None) or self.process.poll() is not None:
                self.process = subprocess.Popen([sys.executable,str(preview)],
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            self.tell("Developer Testing Mode is open.")
        except OSError:
            self.tell("Unable to launch the developer preview.")

    def refresh(self):
        p = self.pet
        d = p.state.data
        m = p.motion
        now = time.monotonic()
        current = mode(p)
        status = ("Playing" if p.toy else "Exploring" if p.route or p.climb_active()
                  else "Live motion" if p.live.active else "Resting" if m.sleeping else m.clip.title())
        note = ("Study  ·  %d min left" % max(1,math.ceil((p.focus_end-now)/60)) if p.focus_end else
                "Break" if p.break_end else "Roaming paused" if not d["roam"] else "")
        if self.page=="Local AI and voice":
            note = "Model  ·  "+d["ai_model"]
        note = p.problem or (self.notice if self.notice and now<self.until else note)
        snapshot = (status,m.emotion,current,note,m.sleeping,*(d[k] for k in self.stats),
                    *(d[k] for _,_,k in self.switches),d["coat"])
        if snapshot==self.previous:
            return
        self.previous = snapshot
        self.mood.configure(text=f"{m.emotion.title()}   ·   {status}")
        self.footer.configure(text=note)
        for key,(value,bar) in self.stats.items():
            value.configure(text=f"{d[key]:.0f}%")
            bar.place(x=0,y=0,relheight=1,relwidth=max(0,min(1,d[key]/100)))
        for name,b in self.modes.items():
            b.configure(style="Active.TButton" if name==current else "Pet.TButton")
        self.actions["Sleep"].configure(text="Wake" if m.sleeping else "Sleep")
        for b,label,key in self.switches:
            b.configure(text=label+("  ·  On" if d[key] else "  ·  Off"),
                        style="Active.TButton" if d[key] else "Pet.TButton")
