"""Cute Kitten desktop overlay. Python 3.11+; only standard library."""
import ctypes
import base64
from lifelike import LifelikePlayer
from live_rig import LivePlayer, POLL as LIVE_POLL
import shutil
import traceback
import sys
from brain import DATA
import math
import json
from companion import normalize, parse_plan, validate_plan, suggested_plan, Attention, study_request
import os
import queue
from functools import lru_cache
from motion import Motion, ART, W, H as SPRITE_HEIGHT, CLIPS, CADENCE
from gaze import Gaze, patch_info, display_clip, display_frame, mirrored_box
from head_bridge import HeadBridge, HEAD_ART, PATCHES as HEAD_PATCHES
from support import session, interpreter
from desktop_world import World, Win32Windows, IconPerch, FOOT, HALF, MAX_SIDE
from desktop_icons import IconReader
from icon_explore import IconTrip, plan as plan_icon_trip
from connected import ConnectedTrip
from playful import Play, interests
from exploration import ExplorationMap
from intelligent_explore import Journey, remember, choose_window_climb
from edge_climb import EdgeClimber, edge_clear, POLL as CLIMB_POLL
from play_world import ToyGame, release_velocity
from coats import CoatPack, STYLES, LABELS, ROOT as COAT_ROOT
from screen_bounds import geometry, clamp_top
from pathlib import Path
JUMP_CONTACT=json.loads((Path(__file__).resolve().parent/"jump_contact.json").read_text())
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from brain import PetState, local_ai, valid_model, PET_NAME
from whisper_input import PreferredVoiceInput

KEY = "#ff00ff"
H = SPRITE_HEIGHT + 54

def rect_workarea(root):
    if os.name == "nt":
        from ctypes import wintypes
        r = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0):
            return r.left, r.top, r.right, r.bottom
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()-45

class Pet:
    def __init__(self, root, *, state=None):
        self.root = root
        self.state = state if state is not None else PetState()
        self.coats=CoatPack()
        if self.state.data["coat"]!="silver":
            try:self.coats.ensure()
            except Exception:self.state.data["coat"]="silver"
        self.canvas = self.create_canvas()
        self.x0, self.y0, self.x1, self.y1 = self.work_area()
        self.x = float(max(self.x0, self.x1-W-36))
        self.y = float(max(self.y0, self.y1-H))
        self.motion=Motion(time.monotonic(),daily=True)
        self.lifelike=LifelikePlayer(time.monotonic())
        self.live=LivePlayer(time.monotonic())
        self.playful=Play(time.monotonic())
        self.climb=EdgeClimber(time.monotonic())
        self.windows=self.window_source()
        self.icons=self.icon_source()
        self.icon_due=time.monotonic()+45
        self.world=None
        self.air_action=None
        self.route=None
        self.air_started=None
        self.air_kind=None
        self.air_direction=None
        self.toy=None;self.toy_window=None;self.toy_canvas=None;self.toy_geo=None
        self.toy_pending=None;self.toy_due=time.monotonic()+95
        self.drag_samples=[];self.drag_target_y=None
        if self.state.data["desktop_awareness"] and self.windows.ok:self.enable_desktop()
        self.sprite=self.canvas.create_image(0,54,anchor="nw")
        self.eye_sprite=self.canvas.create_image(0,54,anchor="nw",state="hidden")
        self.gaze=Gaze()
        self.head=HeadBridge()
        self.attention=Attention()
        self.interaction_id=0
        self.focus_started=None
        self.break_end=None
        self.focus_duration=25
        self.last_eye_stamp=None
        self.eye_photo=None
        self.last_stamp=self.timer=self.last_label=None
        self.status_at=0
        self.bubble=""
        self.bubble_until=0
        self.important=False
        self.drag = None
        self.dragged = False
        self.focus_end = None
        self.last_min = time.monotonic()
        self.controls=None
        self.popup=None
        self.problem=""
        self.failures=0
        self.panel = None
        self.chatbox = None
        self.history = []
        self.results = queue.Queue()
        self.ai_busy = False
        self.voice = PreferredVoiceInput()
        self.voice_button = self.voice_hint = None
        self.closed = False
        self.last_geometry = None
        self.bind_canvas()
        self.root.report_callback_exception=self.callback_error
        self.root.bind("<Escape>", lambda e: self.close())
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.say("Hey, " + self.state.data["owner"] + "!")
        self.tick()

    def create_canvas(self):
        self.root.title(PET_NAME)
        self.root.overrideredirect(True)
        self.root.configure(bg=KEY)
        self.root.attributes("-topmost", self.state.data["topmost"])
        if os.name == "nt":
            self.root.attributes("-transparentcolor", KEY)
        canvas = tk.Canvas(self.root, width=W, height=H, bg=KEY, highlightthickness=0)
        canvas.pack()
        return canvas

    def bind_canvas(self):
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Button-3>", self.menu)
        self.canvas.bind("<Double-Button-1>", self.show_controls)
        self.root.bind("<F2>", self.show_controls)

    def work_area(self):
        return rect_workarea(self.root)

    def window_source(self):
        return Win32Windows()

    def icon_source(self):
        return IconReader()

    def pointer(self):
        return self.root.winfo_pointerxy()

    def save(self):
        try:
            self.state.save()
        except OSError as e:
            self.say("Could not save memory.",5,True)
            print("Memory save error:", e)

    def say(self,msg,seconds=4,important=False):
        self.bubble=msg[:72]
        self.bubble_until=time.monotonic()+seconds
        self.important=important

    def blocked(self):
        return bool(self.dragged or self.focus_end or (self.state.data["quiet"] and not self.motion.manual))

    def work(self):
        return (self.x0,self.y0,self.x1,self.y1)

    def desktop_platforms(self,now,force=False):
        work=self.work()
        ledges=self.windows.scan(now,work,force=force)
        d=self.state.data
        pads=self.icons.scan(now,work,self.windows.rects,
            d.get("icon_explore",False) and d.get("desktop_explore",True)
            and d.get("intelligent_explore",True) and self.world is not None)
        return [*ledges,*pads]

    def begin_icon_trip(self,now,d,force=False):
        if not d.get("icon_explore",False) or (not force and now<self.icon_due):return False
        if not self.can_explore(d,require_idle=True):return False
        choice=plan_icon_trip(self.world,self.windows.rects,d,self.motion.rng)
        if not choice:return False
        self.route=IconTrip(choice,self.world,now,self.interaction_id)
        self.icon_due=now+100
        return True

    def enable_desktop(self):
        if not self.windows.ok:return False
        now=time.monotonic()
        self.world=World(self.work(),self.x+HALF,self.y+FOOT)
        self.world.sync(self.work(),self.desktop_platforms(now,force=True),now)
        self.world.next_explore=now+22
        self.x=self.world.x-HALF;self.y=self.world.y-FOOT
        return True

    def stop_toy(self,now=None,reset_motion=True):
        active=self.toy is not None
        self.toy=None;self.toy_pending=None;self.toy_geo=None
        if self.toy_window is not None:
            try:self.toy_window.destroy()
            except tk.TclError:pass
            self.toy_window=None;self.toy_canvas=None
        if active:
            now=time.monotonic() if now is None else now
            self.toy_due=now+110
            if reset_motion:self.motion.enter("idle",now)

    def toy_bounds(self):
        if self.world:
            if self.world.flight or not self.world.support:return None
            p=self.world.support
            return p.lo,p.hi,p.top
        # A manually placed floating overlay is not a floor.
        if abs(self.y-(self.y1-H))>8:return None
        return self.x0+HALF,self.x1-HALF,self.y+FOOT

    def start_toy(self,now):
        bounds=self.toy_bounds()
        if not bounds or bounds[1]-bounds[0]<210:return False
        self.toy=ToyGame(now,self.x+HALF,*bounds)
        self.toy_pending=None;self.route=None
        self.motion.stop_walking(now)
        self.motion.sequence.clear();self.motion.user_plan=False
        self.motion.enter("idle",now)
        self.head.fixed=None
        try:
            p=self.toy_window=tk.Toplevel(self.root)
            p.overrideredirect(True);p.configure(bg=KEY)
            p.attributes("-topmost",self.state.data["topmost"])
            if os.name=="nt":p.attributes("-transparentcolor",KEY)
            c=self.toy_canvas=tk.Canvas(p,width=30,height=30,bg=KEY,highlightthickness=0)
            c.pack()
            c.create_oval(3,3,27,27,fill="#70c7b4",outline="#276b66",width=2)
            c.create_arc(6,5,24,24,start=65,extent=180,style="arc",outline="#e3fff2",width=3)
            c.create_oval(8,7,13,11,fill="#f2fffc",outline="")
            p.bind("<Button-1>",lambda e:self.kick_toy())
            p.bind("<Button-3>",lambda e:self.stop_toy())
            p.bind("<Escape>",lambda e:self.stop_toy())
            self.render_toy(self.toy.ball,self.toy.floor-13)
        except tk.TclError:
            self.stop_toy(now);return False
        return True

    def render_toy(self,x,y):
        if self.toy_window:
            geo=geometry(30,30,x-15,y-15)
            if geo!=self.toy_geo:
                self.toy_window.geometry(geo);self.toy_geo=geo

    def kick_toy(self):
        g=self.toy
        if g and g.stage=="chase":
            g.vball=355 if g.ball<(g.lo+g.hi)/2 else -355
            g.hop=.44
        return "Ball nudged!"

    def set_coat(self,style):
        if style not in STYLES:return "Choose silver, purple, pink or blue."
        if style!="silver":
            try:self.coats.ensure()
            except Exception:return "Colour pack unavailable. Extract the complete update first."
        self.interaction_id+=1
        self.state.data["coat"]=style
        self.image.cache_clear();self.eye_image.cache_clear()
        self.last_stamp=None;self.last_eye_stamp=None
        self.canvas.itemconfigure(self.eye_sprite,state="hidden")
        self.eye_photo=None
        self.save();self.prompt()
        return "Coat: "+LABELS[style]+"."

    def coat_command(self,cmd):
        words=cmd
        for prefix in ("change color to ","change colour to ","change coat to ","set color ","set colour ","color ","colour ","coat "):
            if words.startswith(prefix):
                words=words[len(prefix):].strip();break
        words={"original":"silver","silver blue":"silver","silver-blue":"silver","lavender":"purple","rose":"pink","sky blue":"blue"}.get(words,words)
        if words in STYLES:return self.set_coat(words)
        if cmd in ("colors","colours","coat","color","colour"):
            return "Try color purple, color pink, color blue or color silver."
        if words!=cmd:return "Choose silver, purple, pink or blue."
        return None

    def coat_photo(self,path):
        style=self.state.data.get("coat","silver")
        if style=="silver":return tk.PhotoImage(master=self.root,file=str(path))
        try:return tk.PhotoImage(master=self.root,data=self.coats.tk_data(path.relative_to(COAT_ROOT).as_posix(),style),format="png")
        except Exception:
            self.state.data["coat"]="silver"
            self.image.cache_clear();self.eye_image.cache_clear()
            self.last_stamp=None;self.last_eye_stamp=None
            self.problem="A colour frame could not load; original silver restored."
            return tk.PhotoImage(master=self.root,file=str(path))

    def toy_command(self,cmd):
        if cmd in ("toy on","toy off"):
            self.state.data["toy_auto"]=cmd.endswith("on")
            if cmd=="toy off":self.stop_toy()
            self.save();self.prompt()
            return "Automatic ball play "+("on." if self.state.data["toy_auto"] else "off.")
        if cmd in ("smooth on","smooth off","throw on","throw off"):
            key="smooth_motion" if cmd.startswith("smooth") else "gentle_throw"
            self.state.data[key]=cmd.endswith("on")
            self.save();self.prompt()
            return ("Smooth motion" if key=="smooth_motion" else "Gentle drag momentum (desktop mode only)") + (" on." if self.state.data[key] else " off.")
        if cmd in ("stop ball","stop toy"):
            self.stop_toy();self.prompt();return "Playtime finished."
        if cmd in ("ball","play ball","play with ball","fetch","chase ball"):
            if self.focus_end or self.state.data["quiet"]:return "Let's play during a break."
            if self.drag is not None or not self.toy_bounds():return "Put me on the desktop floor or a wide window ledge first."
            bounds=self.toy_bounds()
            if bounds[1]-bounds[0]<210:return "I need a wider ledge for my ball."
            if self.toy:return "I'm already chasing my ball!"
            now=time.monotonic()
            self.route=None;self.interaction_id+=1
            self.motion.request("idle",now)
            self.motion.sequence.clear();self.motion.user_plan=False
            self.toy_pending=now+12
            self.prompt()
            return "Let's roll a ball!"
        return None

    def toy_tick(self,now,d):
        if self.toy and (self.drag is not None or self.focus_end or d["quiet"]):
            self.stop_toy(now)
        if not self.toy and self.toy_pending is not None:
            if self.focus_end or d["quiet"] or now>self.toy_pending:
                self.toy_pending=None
            elif self.motion.clip=="idle" and self.motion.queued is None:
                self.start_toy(now)
        if (not self.toy and self.toy_pending is None and d["toy_auto"] and d["roam"]
                and not self.blocked() and self.drag is None and not d["quiet"]
                and d["energy"]>=55 and d["fullness"]>=30 and now>=self.toy_due
                and self.motion.clip=="idle" and 1.2<=now-self.motion.start<=8
                and not self.motion.sequence and not self.motion.user_plan
                and not self.motion.chase_end and self.route is None and not self.body_active()):
            self.toy_due=now+150
            self.start_toy(now)
        g=self.toy
        if not g:return None
        bounds=self.toy_bounds()
        offset=self.world.x-g.x if self.world else 0.
        if not bounds or not g.rebase(*bounds,offset=offset):
            self.stop_toy(now);return None
        self.motion.account(now,d);self.motion.last=now
        frame=g.step(now,CLIPS)
        self.motion.direction=frame.direction
        self.x=frame.x-HALF;self.y=bounds[2]-FOOT
        if self.world:self.world.x=frame.x
        self.render_toy(frame.ball_x,frame.ball_y)
        if frame.done:
            hits=g.hits
            self.stop_toy(now)
            if hits:
                d["toy_hits"]+=hits;d["energy"]=max(0,d["energy"]-5)
                d["affection"]=min(100,d["affection"]+3)
                self.motion.request("groom",now,auto=True)
                self.motion.sequence=["sit"]
                self.motion.story_due=now+80
                self.save()
            return None
        return frame.clip,frame.index,1/60 if d.get("smooth_motion",True) else 1/30

    def desktop_command(self,cmd):
        if cmd in ("desktop on","desktop off"):
            self.cancel_climb(time.monotonic())
            self.interaction_id+=1
            self.stop_toy()
            on=cmd.endswith("on")
            if on and not self.enable_desktop():
                return "Desktop awareness needs native Windows window geometry. The normal pet still works."
            if not on:
                self.route=None
                self.world=None
                self.icons.clear()
                self.air_action=None
                self.air_started=None
                self.air_kind=None
                self.air_direction=None
                self.y=self.y1-H
                self.motion.stop_walking(time.monotonic())
            self.state.data["desktop_awareness"]=on
            self.save();self.prompt()
            return "Desktop awareness "+("enabled." if on else "disabled; normal movement restored.")
        if cmd in ("icons on","icons off","icons status","icons now"):
            d=self.state.data;now=time.monotonic()
            if cmd in ("icons on","icons off"):
                on=cmd=="icons on"
                if on and not self.icons.supported:return "Desktop icon discovery needs Windows."
                d["icon_explore"]=on
                if not on:
                    self.icons.clear()
                    if isinstance(self.route,IconTrip):self.route=None;self.motion.stop_walking(now)
                self.save();return "Icon stepping stones enabled; scan takes a few seconds." if on else "Icon stepping stones disabled."
            if not self.world or not d.get("icon_explore"):return "Type desktop on and icons on first."
            if cmd=="icons now":
                if not self.can_explore(d,require_idle=True):return "Wait until I am standing, rested and free to explore."
                self.world.sync(self.work(),self.desktop_platforms(now,force=True),now)
                return "I'll hop across the icons and return." if self.begin_icon_trip(now,d,force=True) else "No safe icon route yet; try exposed, larger desktop icons near the floor."
            count=sum(isinstance(p,IconPerch) for p in self.world.surfaces)
            return f"Icon stepping stones: {count} usable desktop items. No names read."
        if cmd in ("intelligent on","intelligent off"):
            on=cmd.endswith("on")
            self.state.data["intelligent_explore"]=on
            if not on and self.climb_active() and self.climb.active.autonomous:self.cancel_climb(time.monotonic())
            if not on and isinstance(self.route,Journey):
                self.route=None;self.motion.stop_walking(time.monotonic())
            self.save();self.prompt()
            return "Intelligent exploration "+("enabled." if on else "disabled; classic exploration restored.")
        if cmd=="explore now":
            if not self.world:return "Type desktop on first."
            if not self.can_explore(self.state.data,require_idle=True):return "Wait until I am standing, rested and free to explore."
            now=time.monotonic()
            self.world.sync(self.work(),self.desktop_platforms(now,force=True),now)
            if not self.world.support or self.world.flight:return "My platform changed; wait until I land."
            return "I'll explore a reachable spot." if self.begin_exploration(now,self.state.data,force=True) else "No safe new route from here."
        if cmd in ("explore on","explore off"):
            self.state.data["desktop_explore"]=cmd.endswith("on")
            if not self.state.data["desktop_explore"] and self.climb_active() and self.climb.active.autonomous:self.cancel_climb(time.monotonic())
            self.save();self.prompt()
            return "Autonomous platform exploration "+("on." if self.state.data["desktop_explore"] else "off.")
        if cmd in ("perch","jump to window","jump down"):
            if self.climb_active():return "Wait until I finish my current movement."
            self.stop_toy()
            if not self.world:return "Type desktop on first."
            if self.focus_end or self.state.data["quiet"]:return "Finish focus or quiet mode before exploring."
            if self.drag is not None or self.world.flight:return "Wait until I land or finish dragging."
            now=time.monotonic()
            if isinstance(self.route,Journey):self.route=None;self.motion.stop_walking(now)
            self.world.sync(self.work(),self.desktop_platforms(now,force=True),now)
            if self.world.flight:return "My platform changed; wait for me to land."
            if cmd=="jump down" and self.state.data.get("edge_climb",False) and self.state.data.get("coat","silver")=="silver" and self.world.support and self.world.support.id:
                if not self.can_climb(self.state.data,starting=True,from_window=True):
                    return "Let me stand and rest before jumping down."
                if not self.climb.start_jump(self.world,self.windows.rects,now,self.interaction_id):
                    return "No clear window-to-floor jumping path right now."
                return "I'll approach the edge, leap down and land softly."
            targets=self.world.targets(include_ground=cmd=="jump down")
            if cmd=="jump down":targets=[(p,x) for p,x in targets if p.top>self.world.y]
            if not targets:
                approach=self.world.approach() if cmd!="jump down" else None
                if approach:
                    p,launch,x=approach
                    self.route=(p.id,launch,x)
                    self.motion.direction=1 if launch>self.world.x else -1
                    self.motion.request("walk",now)
                    self.prompt()
                    return "I'll walk toward a reachable window, then jump."
                return "No reachable ledge. Try a restored window with space above it, or drag me just above its top edge."
            p,x=targets[0]
            if self.start_flight(now,p,x):
                return "Here I go! I'll settle on a safe ledge."
            return "That ledge is too high or far away."
        if cmd=="desktop map":
            if not self.world:return "Desktop awareness off. Type desktop on."
            if self.world.flight or self.drag is not None:return "Wait until I am standing before mapping."
            now=time.monotonic();work=self.work()
            self.windows.scan(now,work,force=True)
            w=self.world
            if not w.support:return "No stable stance to map."
            try:summary=ExplorationMap(work,self.windows.rects,w.x,w.y,w.support.id).summary()
            except ValueError:return "There is not enough screen space to map."
            return ("Experimental route map (planning only): "
                    f"{summary['visible_ledges']} visible ledges, {summary['jump_reachable']} jump-reachable, "
                    f"{summary['additional_climb_ledges']} more via proposed climbs, "
                    f"{summary['edge_attempts']} screen-edge attempts. "+("Icon stepping stones enabled." if self.state.data.get("icon_explore") else "Icon discovery is off."))
        if cmd=="desktop status":
            if not self.world:return "Desktop awareness off. Type desktop on."
            where="airborne" if self.world.flight else "taskbar floor" if self.world.support and self.world.support.id==0 else "desktop icon" if isinstance(self.world.support,IconPerch) else "window ledge"
            return f"Desktop awareness: {where}; {sum(p.id>0 for p in self.world.surfaces)} visible ledges."
        return None

    def start_flight(self,now,target,x):
        if not self.world.jump(now,target,x):return False
        self.route=None
        self.state.data["energy"]=max(0,self.state.data["energy"]-2)
        self.motion.stop_walking(now)
        self.motion.sequence.clear();self.motion.user_plan=False;self.motion.queued=None
        self.head.fixed=None
        self.air_started=now;self.air_kind="jump";self.air_direction=1 if x>=self.world.x else -1
        self.motion.direction=self.air_direction
        self.motion.enter("idle",now)
        self.interaction_id+=1
        self.world.next_explore=now+35
        self.prompt()
        return True

    def perform(self, action):
        self.cancel_climb(time.monotonic())
        self.stop_toy()
        self.route=None
        now=time.monotonic()
        if self.world and self.world.flight:
            self.air_action=action
            self.interaction_id+=1
            self.say("I'll do that after landing.")
            return
        if action=="sleep" and self.motion.sleeping:
            action="wake"
        self.interaction_id+=1
        self.head.fixed=None
        if action=="pet" and self.world and self.world.support and not self.world.flight:
            remember(self.state.data,self.work(),self.world.x,self.world.y,"explore_favorites")
        self.motion.request(action,now)
        text={"wake":"Mrrp! I'm awake.", "stretch":"Big stretch!",
              "run":"Zoomies!", "jump":"Up I go!", "sit":"I'll sit with you.",
              "groom":"A little tidy-up.", "yawn":"Mrrrow... sleepy!"}.get(action)
        self.say(text or self.state.action(action),2.8)
        self.save()
        self.prompt()

    def stroll(self):
        self.cancel_climb(time.monotonic())
        self.stop_toy()
        self.route=None
        if self.world and self.world.flight:
            self.air_action="walk";self.say("I'll walk after landing.");return
        if self.focus_end:
            self.say("Cancel focus first.",important=True)
            return
        self.motion.direction=1 if self.x-self.x0<self.x1-W-self.x else -1
        self.interaction_id+=1
        self.head.fixed=None
        self.motion.request("walk",time.monotonic())
        self.prompt()

    def chase(self):
        self.cancel_climb(time.monotonic())
        self.stop_toy()
        self.route=None
        if self.world and self.world.flight:
            self.air_action="chase";self.say("I'll follow after landing.");return
        if self.focus_end:
            self.say("Cancel focus first.",important=True)
            return
        self.interaction_id+=1
        self.head.fixed=None
        self.motion.request("chase",time.monotonic())
        self.say("Catch me if you can!",1.6)
        self.prompt()

    def press(self, event):
        self.cancel_climb(time.monotonic())
        self.stop_toy()
        self.route=None
        self.interaction_id+=1
        self.motion.stop_walking(time.monotonic())
        self.drag_at=time.monotonic()
        self.drag_samples=[(self.drag_at,event.x_root,event.y_root)]
        self.drag=(event.x_root,event.y_root,self.x,self.y)
        self.dragged=False
        self.drag_target_y=None

    def move(self, event):
        if not self.drag:
            return
        self.drag_at=time.monotonic()
        self.drag_samples=(self.drag_samples+[(self.drag_at,event.x_root,event.y_root)])[-12:]
        sx,sy,x,y=self.drag
        dx,dy=event.x_root-sx,event.y_root-sy
        if abs(dx)+abs(dy)>5:
            self.dragged=True
        if self.dragged:
            self.x,self.y=x+dx,y+dy
            self.drag_target_y=self.y
            self.bound()
            self.position()

    def release(self, event):
        click=self.drag and not self.dragged
        moved=bool(self.drag and self.dragged)
        self.drag=None
        self.dragged=False
        self.drag_target_y=None
        if moved and self.world:
            now=time.monotonic()
            self.world.flight=None
            self.world.sync(self.work(),self.desktop_platforms(now,force=True),now)
            velocity=release_velocity(self.drag_samples,now) if self.state.data["gentle_throw"] else None
            if velocity and abs(velocity[0])>100:self.motion.direction=1 if velocity[0]>0 else -1
            self.world.release(now,self.x+HALF,self.y+FOOT,velocity)
            self.air_started=now;self.air_kind="fall";self.air_action=None
            self.motion.enter("idle",now)
            self.prompt()
        if click:
            self.perform("pet")

    def position(self):
        geo=geometry(W,H,self.x,self.y)
        if geo!=self.last_geometry:
            self.root.geometry(geo)
            self.last_geometry=geo

    def bound(self,stamp=None):
        self.x=max(self.x0,min(self.x,self.x1-W))
        if self.dragged and self.drag_target_y is not None:
            self.y=self.drag_target_y
        self.y=clamp_top(self.y,self.y0,self.y1,H,stamp if stamp is not None else self.last_stamp)

    def toggle(self,key):
        self.interaction_id+=1
        d=self.state.data
        d[key]=not d[key]
        if (key=="quiet" and d[key]) or (key=="roam" and not d[key]):
            self.stop_toy()
            self.motion.stop_walking(time.monotonic())
        if key=="topmost":
            self.root.attributes("-topmost",d[key])
            if self.toy_window:self.toy_window.attributes("-topmost",d[key])
        self.say(key.capitalize()+(" on" if d[key] else " off"))
        self.save()
        self.prompt()

    def dock(self):
        self.cancel_climb(time.monotonic())
        self.interaction_id+=1
        self.stop_toy()
        self.route=None
        self.x0,self.y0,self.x1,self.y1=self.work_area()
        self.x,self.y=self.x1-W-15,self.y1-H
        if self.world:
            self.world=World(self.work(),self.x+HALF,self.y+FOOT)
            self.air_action=None;self.air_started=None;self.air_kind=None
            self.world.next_explore=time.monotonic()+30
        self.bound()
        self.motion.stop_walking(time.monotonic())
        self.motion.direction=-1
        self.position()

    def focus(self,minutes=None):
        self.cancel_climb(time.monotonic())
        self.stop_toy()
        self.route=None
        now=time.monotonic()
        if not self.motion.landing:
            self.motion.stop_walking(now)
        self.interaction_id+=1
        self.motion.sequence.clear()
        self.motion.user_plan=False
        self.break_end=None
        if self.focus_end and minutes is None:
            self.focus_end=None
            self.focus_started=None
            self.say("Focus timer cancelled.")
        else:
            self.focus_duration=minutes or self.state.data["study_length"]
            self.focus_started=now
            self.focus_end=now+self.focus_duration*60
            self.motion.decide=now
            self.say("I'll study with you.")
        self.prompt()

    def start_break(self):
        self.interaction_id+=1
        self.focus_end=None
        self.focus_started=None
        self.break_end=time.monotonic()+self.state.data["break_length"]*60
        self.say("Take a little break.",5,True)
        self.prompt()

    def run_plan(self,actions):
        self.cancel_climb(time.monotonic())
        self.stop_toy()
        self.route=None
        if self.world and self.world.flight:return "Wait until I land before starting a story."
        if self.focus_end or self.state.data["quiet"]:
            return "Focus or quiet mode is active. Finish it before starting a story."
        if not self.state.data["roam"] and any(a in ("walk","run","jump") for a in actions):
            return "Roaming is off. Try a stationary sequence or type resume."
        self.interaction_id+=1
        if not self.motion.plan(actions,time.monotonic()):
            return "Use 1 to 4 different supported actions, with sleep last."
        self.motion.direction=1 if self.x-self.x0<self.x1-W-self.x else -1
        self.say("Here I go!",2)
        self.prompt()
        return "I'll "+", then ".join(actions)+"."

    def menu(self,event):
        if self.body_active() and not self.live.active:self.interaction_id+=1
        self.stop_toy()
        self.drag=None
        self.dragged=False
        self.drag_target_y=None
        self.motion.stop_walking(time.monotonic())
        if self.popup is not None:
            self.popup.destroy()
        self.popup=m=tk.Menu(self.root,tearoff=False)
        m.add_command(label="Kitten controls", command=self.show_controls)
        m.add_command(label="Resume roaming", command=self.resume)
        m.add_command(label="Lifelike motion (experimental): "+("ON" if self.state.data.get("lifelike_motion") else "OFF"),
                      command=lambda:self.say(self.lifelike_command("lifelike off" if self.state.data.get("lifelike_motion") else "lifelike on"),5,True))
        m.add_command(label="Try lifelike routine",command=lambda:self.say(self.lifelike_command("lifelike demo"),5,True))
        m.add_command(label="Live skeletal motion (experimental): "+("ON" if self.state.data.get("live_rig") else "OFF"),
                      command=lambda:self.say(self.live_command("live off" if self.state.data.get("live_rig") else "live on"),5,True))
        m.add_command(label="Try live skeletal routine",command=lambda:self.say(self.live_command("live demo"),5,True))
        m.add_command(label="Natural body expressions: "+("ON" if self.state.data.get("live_expressions",True) else "OFF"),
                      command=lambda:self.say(self.live_command("live expressions off" if self.state.data.get("live_expressions",True) else "live expressions on"),5,True))
        m.add_command(label="Try expressive idle",command=lambda:self.say(self.live_command("live idle"),5,True))
        if self.live.active and not self.live.active.ambient:
            changes=tk.Menu(m,tearoff=False)
            for label,action in (("Observe","observe"),("Long stretch","stretch"),("Paw investigation","probe"),("Stalk","stalk"),("Pounce","pounce")):
                changes.add_command(label=label,command=lambda a=action:self.say(self.live_command("live "+a),3,True))
            m.add_cascade(label="Change live action",menu=changes)
        m.add_separator()
        for label,key in [("Pet","pet"),("Feed","feed"),("Play with butterfly","play"),
                          ("Stretch","stretch"),("Sit","sit"),("Groom","groom"),("Yawn","yawn"),("Surprise me","surprise me"),("Study 25 min","study 25"),("Break","break"),("Run","run"),("Jump","jump"),("Wake up" if self.motion.sleeping else "Sleep","sleep")]:
            m.add_command(label=label,command=lambda k=key:self.perform(k) if k=="sleep" else self.command(k))
        m.add_command(label="Take a walk",command=self.stroll,
                      state="disabled" if self.focus_end else "normal")
        m.add_command(label="Chase cursor (8 seconds)",command=self.chase,
                      state="disabled" if self.focus_end else "normal")
        m.add_separator()
        m.add_command(label="Talk / memory",command=self.open_chat)
        m.add_command(label="Cancel focus" if self.focus_end else f"Study together ({self.state.data['study_length']} min)",command=self.focus)
        m.add_command(label="Start break",command=self.start_break)
        m.add_command(label="Surprise me",command=lambda:self.command("surprise me"))
        for label,key in [("Roaming","roam"),("Quiet mode","quiet"),("Always on top","topmost"),("Eye tracking","tracking"),("v6.4.3 head tracking","head_tracking"),("Local AI","ai")]:
            m.add_command(label=label+": "+("ON" if self.state.data[key] else "OFF"),command=lambda k=key:self.toggle(k))
        m.add_command(label="Desktop awareness: "+("ON" if self.world else "OFF"),command=lambda:self.say(self.desktop_command("desktop off" if self.world else "desktop on"),5,True))
        m.add_command(label="Screen-edge climbing: "+("ON" if self.state.data.get("edge_climb",False) else "OFF"),command=lambda:self.say(self.climb_command("climb off" if self.state.data.get("edge_climb",False) else "climb on"),5,True))
        m.add_command(label="Try screen-edge climb",command=lambda:self.say(self.climb_command("climb demo"),5,True))
        m.add_command(label="Try jump-and-grip climb",command=lambda:self.say(self.climb_command("climb jump"),5,True))
        m.add_command(label="Climb onto window top (experimental)",command=lambda:self.say(self.climb_command("climb window"),5,True))
        m.add_command(label="Explore reachable locations",command=lambda:self.say(self.desktop_command("explore now"),5,True))
        m.add_command(label="Intelligent exploration: "+("ON" if self.state.data.get("intelligent_explore",True) else "OFF"),command=lambda:self.say(self.desktop_command("intelligent off" if self.state.data.get("intelligent_explore",True) else "intelligent on"),5,True))
        m.add_command(label="Icon stepping stones: "+("ON" if self.state.data.get("icon_explore") else "OFF"),command=lambda:self.say(self.desktop_command("icons off" if self.state.data.get("icon_explore") else "icons on"),5,True))
        m.add_command(label="Explore desktop icons",command=lambda:self.say(self.desktop_command("icons now"),5,True))
        m.add_command(label="Inspect exploration routes",command=lambda:self.say(self.desktop_command("desktop map"),8,True))
        m.add_command(label="Jump to nearby window",command=lambda:self.say(self.desktop_command("perch"),5,True))
        m.add_command(label="Play with ball",command=lambda:self.say(self.toy_command("ball"),4,True))
        m.add_command(label="Automatic ball play: "+("ON" if self.state.data["toy_auto"] else "OFF"),command=lambda:self.say(self.toy_command("toy off" if self.state.data["toy_auto"] else "toy on"),4,True))
        m.add_command(label="Jump down",command=lambda:self.say(self.desktop_command("jump down"),5,True))
        colors=tk.Menu(m,tearoff=False)
        for style in STYLES:
            colors.add_command(label=("✓ " if self.state.data["coat"]==style else "")+LABELS[style],command=lambda k=style:self.say(self.set_coat(k),3,True))
        m.add_cascade(label="Coat colour",menu=colors)
        m.add_command(label="Return to taskbar",command=self.dock)
        m.add_command(label="Reset saved memory...",command=self.reset)
        m.add_separator()
        m.add_command(label="Exit kitten",command=self.close)
        try:
            m.tk_popup(event.x_root,event.y_root)
        finally:
            if not self.closed:
                m.grab_release()
            # Keep menu callbacks alive until a later right-click.

    def callback_error(self, kind, exc, tb):
        self.problem=f"{kind.__name__}: {str(exc)[:100]}"
        try:
            path=DATA/"SilverKitten-errors.log"
            if path.exists() and path.stat().st_size>150000:
                path.replace(path.with_suffix(".old"))
            with path.open("a",encoding="utf-8") as file:
                print(time.ctime(),interpreter(),self.motion.clip,file=file)
                traceback.print_exception(kind,exc,tb,file=file)
        except Exception:
            pass
        if sys.stderr:
            traceback.print_exception(kind,exc,tb)
        try:
            self.update_controls()
        except Exception:
            pass

    def resume(self):
        self.cancel_climb(time.monotonic())
        self.stop_toy()
        self.route=None
        now=time.monotonic()
        self.drag=None
        self.dragged=False
        self.drag_target_y=None
        self.focus_end=None
        self.focus_started=None
        self.break_end=None
        self.interaction_id+=1
        self.state.data.update(quiet=False,roam=True)
        self.problem=""
        self.image.cache_clear()
        self.eye_image.cache_clear()
        self.last_eye_stamp=None
        self.canvas.itemconfigure(self.eye_sprite,state="hidden")
        self.eye_photo=None
        self.last_stamp=None
        self.motion=Motion(now,daily=True)
        self.head=HeadBridge()
        if self.world and self.world.flight:
            self.world.snap_ground();self.air_action=None;self.air_started=None;self.air_kind=None
        self.motion.not_before=now+90
        self.motion.direction=1 if self.x-self.x0<self.x1-W-self.x else -1
        self.motion.request("walk",now)
        self.say("Roaming again!")
        self.save()
        self.prompt()

    def command(self,text):
        cmd=normalize(text)
        if cmd in ("climb on","climb off","climb left","climb right","climb demo","climb jump","climb jump left","climb jump right","climb window","climb window left","climb window right"):
            return self.climb_command(cmd)
        if cmd in ("live on","live off","live demo","live observe","live stretch","live probe","live stalk","live pounce","live idle","live expressions on","live expressions off"):
            return self.live_command(cmd)
        if cmd in ("lifelike on","lifelike off","lifelike demo"):
            return self.lifelike_command(cmd)
        coat=self.coat_command(cmd)
        if coat is not None:return coat
        toy=self.toy_command(cmd)
        if toy is not None:return toy
        desktop=self.desktop_command(cmd)
        if desktop is not None:return desktop
        if cmd in ("head on","head off"):
            self.state.data["head_tracking"]=cmd=="head on"
            if cmd=="head on":self.state.data["tracking"]=True
            self.head.reset();self.head.fixed=None
            self.save();self.prompt()
            return "v6.4.3 head tracking "+("on." if cmd=="head on" else "off.")
        if cmd in ("look up","look down","look left","look right","look at me"):
            if self.focus_end or self.state.data["quiet"]:
                return "Head movement is paused during focus or quiet mode."
            self.state.data.update(head_tracking=True,tracking=True)
            if self.motion.clip!="sit" or self.motion.sit_view!="sit_front":
                self.motion.next_sit_view="sit_front"
                self.perform("sit")
            left,right=(-30,85) if self.motion.direction>0 else (85,-30)
            self.head.fixed={"look up":(0,40,0,0),"look down":(0,-40,0,0),
                "look left":(left,0,0,0),"look right":(right,0,0,0),"look at me":(0,0,0,0)}[cmd]
            self.head.fixed_until=time.monotonic()+10
            self.prompt()
            return "Okay, I'll look that way while sitting."
        for prefix,key,limit in (("set focus ","study_length",90),("set break ","break_length",30)):
            if cmd.startswith(prefix):
                value=cmd[len(prefix):].strip()
                if not value.isdigit() or not 1<=int(value)<=limit:
                    return f"Enter a number from 1 to {limit} minutes."
                self.state.data[key]=int(value);self.save()
                return f"Saved {key.replace('_length','')} duration: {value} minutes."
        minutes=study_request(text)
        if cmd in ("study","study together","focus","start focus"):minutes=self.state.data["study_length"]
        if minutes is not None:
            self.focus(minutes)
            return f"Let's focus for {minutes} minute"+("s." if minutes!=1 else ".")
        if cmd in ("cancel focus","cancel timer","stop study"):
            self.focus_end=None;self.focus_started=None;self.break_end=None
            self.interaction_id+=1;self.prompt()
            return "Timer cancelled."
        if cmd in ("break","start break"):
            self.start_break()
            return f"Break for {self.state.data['break_length']} minutes."
        if cmd.startswith("model "):
            self.interaction_id+=1
            model=cmd[6:].strip()
            if not valid_model(model):return "Please enter a valid installed Ollama model name."
            self.state.data["ai_model"]=model;self.save()
            return "Local model selected: "+model
        if cmd in ("ai on","ai off"):
            self.interaction_id+=1
            self.state.data["ai"]=cmd.endswith("on");self.save()
            return "Local AI "+("enabled." if self.state.data["ai"] else "disabled.")
        plan=parse_plan(text)
        if plan:return self.run_plan(plan)
        if cmd in ("surprise me","do something","choose an activity"):
            return self.run_plan(suggested_plan(self.state.data))
        if cmd=="ai choose activity" and not self.state.data["ai"]:
            return self.run_plan(suggested_plan(self.state.data))
        cmd={"take a walk":"walk","walk around":"walk","wake up":"wake",
             "chase cursor":"chase","follow me":"chase","nap":"sleep",
             "play with butterfly":"play","resume roaming":"resume",
             "roam":"resume","roam on":"resume","roaming on":"resume","zoomies":"run","sit down":"sit","clean yourself":"groom"}.get(cmd,cmd)
        if cmd in ("sit front","face me","sit three","sit side"):
            self.motion.next_sit_view={"sit front":"sit_front","face me":"sit_front","sit three":"sit_three","sit side":"sit"}[cmd]
            self.perform("sit")
            return self.bubble
        if cmd in ("walk","chase"):
            if self.focus_end:
                return "Focus is active. Type resume to cancel focus and walk."
            if cmd=="walk":
                self.stroll()
            else:
                self.chase()
            return "Let's go!"
        if cmd in ("run","jump"):
            if self.focus_end:
                return "Focus is active. Type resume to cancel focus first."
            self.motion.direction=1 if self.x-self.x0<self.x1-W-self.x else -1
            self.perform(cmd)
            return self.bubble
        if cmd in ("pet","play","stretch","feed","sleep","wake","sit","groom","yawn"):
            if self.focus_end and cmd=="play":return "Let's save playtime for your break."
            if self.motion.sleeping and cmd=="sleep":
                return "Already resting."
            if cmd=="wake" and not self.motion.sleeping:
                return "Already awake!"
            self.perform(cmd)
            return self.bubble
        if cmd=="resume":
            self.resume()
            return "Roaming enabled. Quiet and focus are off."
        if cmd=="stop":
            self.cancel_climb(time.monotonic())
            self.stop_toy()
            self.route=None
            self.interaction_id+=1
            self.motion.sequence.clear()
            self.motion.user_plan=False
            self.motion.stop_walking(time.monotonic())
            self.state.data["roam"]=False
            self.save()
            self.prompt()
            return "Walks paused. Type resume to start roaming."
        return None

    def update_controls(self):
        if self.controls is None or not self.controls.winfo_exists():
            return
        d=self.state.data
        status="Playing with ball" if self.toy else ("Live skeletal routine" if self.live.active else "Lifelike routine" if self.lifelike.active else self.motion.clip.title())
        if self.focus_end:
            status+="  /  Focus on"
        elif self.break_end:
            status+="  /  Break"
        elif d["quiet"]:
            status+="  /  Quiet mode"
        elif not d["roam"]:
            status+="  /  Roaming off"
        elif self.motion.sleeping:
            status+="  /  Resting"
        else:
            status+="  /  Roaming on"
        self.readout.configure(text=status)
        if self.focus_end:
            status="Resume roaming cancels the focus timer."
        elif d["quiet"] or not d["roam"]:
            status="Press Resume roaming for automatic walks."
        elif self.motion.sleeping:
            status="Press Wake to get up, or Resume roaming to walk now."
        else:
            status="Type walk, play or feed in Talk. Double-click the kitten to reopen this window."
        self.info.configure(text=self.problem or status)

    def show_controls(self,event=None):
        self.drag=None
        self.dragged=False
        if self.controls is not None and self.controls.winfo_exists():
            self.controls.deiconify()
            self.controls.lift()
            self.update_controls()
            return
        self.controls=p=tk.Toplevel(self.root)
        p.title(PET_NAME)
        p.resizable(False,False)
        p.configure(bg="#17253c")
        p.protocol("WM_DELETE_WINDOW",p.withdraw)
        p.geometry("+50+60")
        tk.Label(p,text=PET_NAME,font=("Segoe UI",16,"bold"),bg="#17253c",
                 fg="#f3f8ff").pack(anchor="w",padx=16,pady=(12,0))
        self.readout=tk.Label(p,bg="#17253c",fg="#afdeff",font=("Segoe UI",10))
        self.readout.pack(anchor="w",padx=16,pady=(0,8))
        body=tk.Frame(p,bg="#17253c")
        body.pack(padx=12)
        for i,(label,action) in enumerate([
             ("Walk","walk"),("Feed","feed"),("Play","play"),
             ("Pet","pet"),("Stretch","stretch"),("Chase","chase"),
             ("Sleep","sleep"),("Wake","wake"),("Talk",self.open_chat),
             ("Run","run"),("Jump","jump"),("Sit","sit"),
             ("Groom","groom"),("Yawn","yawn"),("Surprise me","surprise me"),("Study 25 min","study 25"),("Break","break"),
             ("Resume roaming",self.resume),("Hide",p.withdraw),("Exit",self.close)]):
            cb=action if callable(action) else lambda a=action:self.command(a)
            ttk.Button(body,text=label,command=cb,width=16).grid(row=i//3,column=i%3,padx=3,pady=3,ipady=3)
        self.info=tk.Label(p,bg="#17253c",fg="#e2ebff",justify="left",wraplength=330)
        self.info.pack(padx=16,pady=(8,14),anchor="w")
        self.update_controls()


    def reset(self):
        if self.ai_busy:
            self.say("Wait until AI finishes.")
            return
        if messagebox.askyesno("Reset memory?", "Delete saved notes, counters and preferences?", parent=self.root):
            self.stop_toy()
            from brain import DEFAULT
            self.live.cancel(time.monotonic())
            self.lifelike.cancel(time.monotonic())
            self.state.data = dict(DEFAULT, notes=[])
            self.image.cache_clear();self.eye_image.cache_clear();self.last_stamp=None;self.last_eye_stamp=None
            self.history.clear()
            self.root.attributes("-topmost", self.state.data["topmost"])
            self.focus_end = None
            self.focus_started=None
            self.break_end=None
            self.motion = Motion(time.monotonic())
            self.world=None;self.air_action=None;self.air_started=None
            self.save()
            self.say("Fresh start!")
            self.prompt()

    def open_chat(self):
        if self.panel and self.panel.winfo_exists():
            self.panel.lift()
            return
        p = self.panel = tk.Toplevel(self.root)
        p.title(f"{PET_NAME} — Companion")
        p.protocol("WM_DELETE_WINDOW", self.close_chat)
        p.geometry("470x530")
        p.minsize(320, 370)
        p.configure(bg="#17253c")
        p.attributes("-topmost", True)
        head = tk.Label(p, text=PET_NAME.upper(), bg="#17253c", fg="#c0e2ff", font=("Segoe UI", 16, "bold"))
        head.pack(anchor="w", padx=16, pady=(15,2))
        self.status = tk.Label(p, text="", bg="#17253c", fg="#d0dcf4", justify="left", wraplength=400, font=("Segoe UI", 10))
        self.status.pack(anchor="w", padx=16, pady=(0,10))
        body = tk.Frame(p, bg="#17253c")
        body.pack(fill="both", expand=True, padx=16)
        self.chatbox = tk.Text(body, bg="#233857", fg="#f5f9ff", relief="flat", wrap="word",
                               font=("Segoe UI", 11), padx=10, pady=10, state="disabled")
        sc = ttk.Scrollbar(body, command=self.chatbox.yview)
        self.chatbox.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        self.chatbox.pack(side="left", fill="both", expand=True)
        self.add_chat(PET_NAME, "Try “play then groom then sit”, “surprise me”, “study 25”, “break”, “status”, “AI choose activity”, or “remember ...”. All existing commands still work.")
        row = tk.Frame(p, bg="#17253c")
        row.pack(fill="x", padx=16, pady=12)
        self.entry = ttk.Entry(row)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.send())
        ttk.Button(row, text="Send", command=self.send).pack(side="right", padx=(8,0))
        self.voice_button = ttk.Button(row, text="Speak", command=self.toggle_voice)
        self.voice_button.pack(side="right", padx=(8,0))
        self.voice_hint = tk.Label(p, text="Speak: local Whisper if installed; otherwise Windows speech.", bg="#17253c", fg="#c0e2ff", wraplength=400, justify="left", font=("Segoe UI", 9))
        self.voice_hint.pack(fill="x", padx=16, pady=(0,5))
        buttons = tk.Frame(p, bg="#17253c")
        buttons.pack(fill="x", padx=16, pady=(0,12))
        ttk.Button(buttons,text="Local AI on/off",command=lambda: self.toggle("ai")).pack(side="left")
        ttk.Button(buttons,text="Saved notes",command=lambda: self.add_chat("Memory",self.state.reply("memory"))).pack(side="right")
        self.entry.focus_set()
        self.refresh_status()

    def close_chat(self):
        self.voice.cancel()
        if self.panel and self.panel.winfo_exists():
            self.panel.destroy()
        self.panel = self.chatbox = self.voice_button = self.voice_hint = None

    def toggle_voice(self):
        if self.voice.active:
            self.voice.cancel()
            self.voice_status("Listening cancelled.")
        else:
            self.voice_status(self.voice.start())

    def voice_status(self, message):
        if self.voice_button is not None:
            self.voice_button.configure(text="Cancel mic" if self.voice.active else "Speak")
        if self.voice_hint is not None:
            self.voice_hint.configure(text=message)

    def voice_tick(self, now):
        if not self.voice.active:
            return
        if not self.panel or not self.panel.winfo_exists():
            self.voice.cancel()
            return
        result = self.voice.poll(now)
        if result is None:
            progress = self.voice.progress()
            if progress:
                self.voice_status(progress)
            return
        if result.text:
            existing = self.entry.get()
            addition = (" " if existing and not existing[-1].isspace() else "") + result.text
            if len(existing) + len(addition) > 1000:
                self.voice_status("Text is too long. Send or shorten your draft, then try again.")
                return
            self.entry.insert("end", addition)
            self.entry.focus_set()
        self.voice_status(result.message)

    def add_chat(self, who, msg):
        if self.panel and self.panel.winfo_exists() and self.chatbox:
            self.chatbox.configure(state="normal")
            self.chatbox.insert("end", who + ": " + msg + "\n\n")
            self.chatbox.see("end")
            self.chatbox.configure(state="disabled")

    def refresh_status(self):
        if self.panel and self.panel.winfo_exists():
            d = self.state.data
            ai = ("Local AI: thinking..." if self.ai_busy else
                  "Local AI: ON" if d["ai"] else "Local AI: OFF (scripted)")
            self.status.config(text=f'{self.state.mood.title()}  |  Energy {d["energy"]}%  |  Food {d["fullness"]}%\nAffection {d["affection"]}%  |  Focus sessions {d["focus_sessions"]}  |  {ai}')

    def send(self):
        msg = self.entry.get().strip()[:1000]
        if not msg:
            return
        answer=self.command(msg)
        if answer is not None:
            self.entry.delete(0,"end")
            self.add_chat("You", msg)
            self.add_chat(PET_NAME, answer)
            return
        if self.ai_busy:
            self.add_chat(PET_NAME, "One moment — I'm still thinking.")
            return
        self.entry.delete(0,"end")
        self.add_chat("You", msg)
        low = msg.lower()
        explicit = low.startswith(("remember ", "call me ")) or low.rstrip("?") in ("memory","what do you remember","status","stats","help","what can you do")
        if not self.state.data["ai"] or explicit:
            answer = self.state.reply(msg)
            self.add_chat(PET_NAME, answer)
            self.save()
            self.say(answer[:75])
            return
        self.ai_busy = True
        self.interaction_id+=1
        token=self.interaction_id
        is_plan=normalize(msg)=="ai choose activity"
        self.say("Thinking locally...", 10)
        owner = self.state.data["owner"]
        notes = list(self.state.data["notes"])
        history = list(self.history)
        model=self.state.data["ai_model"]
        query=(f"Choose a short activity sequence. Energy {self.state.data['energy']}, "
               f"roaming {self.state.data['roam']}, mood {self.state.mood}.") if is_plan else msg
        def worker():
            try:
                answer = local_ai(query,owner,notes,history,model=model,plan=is_plan)
                self.results.put((msg,answer,True,is_plan,token))
            except Exception as exc:
                self.results.put((msg, "Local AI unavailable. " + str(exc)[:180] + ". Check README. Pet still works offline.",False,is_plan,token))
        threading.Thread(target=worker, daemon=True).start()

    def lifelike_command(self,cmd):
        d=self.state.data
        now=time.monotonic()
        if cmd=="lifelike off":
            d["lifelike_motion"]=False
            d["live_rig"]=False
            self.live.cancel(now)
            self.lifelike.cancel(now)
            self.lifelike.pack.close()
            self.save()
            self.prompt()
            return "Lifelike motion off. Original animations restored."
        if d.get("coat","silver")!="silver":
            return "Lifelike motion is currently available for the original silver coat only."
        try:
            self.lifelike.pack.open()
        except Exception:
            return "Motion pack missing or invalid. Place CuteKitten_Stage10_Motion_Pack.zip beside pet.py."
        d["lifelike_motion"]=True
        if cmd=="lifelike demo":
            d["live_rig"]=False
            self.live.cancel(now)
            self.interaction_id+=1
            self.lifelike.cancel(now)
            self.lifelike.demo=True
        self.save()
        self.prompt()
        return "Lifelike routine queued for a safe idle moment." if cmd=="lifelike demo" else "Lifelike motion on."

    def body_active(self):
        return bool(self.climb_active() or getattr(getattr(self,"lifelike",None),"active",None) or
                    getattr(getattr(self,"live",None),"active",None))

    def body_context(self,d,air,toy,player,enabled):
        # Both experimental renderers use exactly the same ground and priority rules.
        eligible=(enabled and d.get("coat","silver")=="silver"
                  and d["roam"] and not d["quiet"] and not self.focus_end
                  and self.drag is None and not self.dragged and not air and not toy
                  and self.toy is None and self.toy_pending is None and self.route is None
                  and self.motion.clip=="idle" and not self.motion.manual
                  and not self.motion.sequence and not self.motion.queued
                  and not self.motion.user_plan and not self.motion.chase_end
                  and self.motion.reverse_from is None and not self.motion.investigating)
        lo,hi=self.x0,self.x1-W
        if self.world:
            surface=self.world.support
            eligible=eligible and surface is not None and surface.id==0 and not self.world.flight
            if surface:
                lo=max(lo,surface.lo-HALF);hi=min(hi,surface.hi-HALF)
        else:
            eligible=eligible and abs(self.y-(self.y1-H))<=1
        if player.active and player.last_x is not None and abs(self.x-player.last_x)>1:
            eligible=False
        return eligible,lo,hi

    def live_command(self,cmd):
        d=self.state.data
        now=time.monotonic()
        if cmd in ("live expressions on","live expressions off"):
            d["live_expressions"]=cmd.endswith("on")
            if not d["live_expressions"] and self.live.active and self.live.active.ambient:self.live.cancel(now)
            self.save();self.prompt()
            return "Natural body expressions "+("on." if d["live_expressions"] else "off after the current routine.")
        targets={"live observe":"observe","live stretch":"long_stretch","live probe":"paw_probe","live stalk":"stalk","live pounce":"pounce"}
        if cmd in targets:
            if self.live.request_redirect(now,targets[cmd]):
                return "I'll change at the next safe paw-contact moment, if there's room."
            return "No live routine can accept another change right now."
        if cmd=="live off":
            d["live_rig"]=False
            self.live.cancel(now)
            self.save();self.prompt()
            return "Live skeletal motion off."
        if d.get("coat","silver")!="silver":
            return "Live skeletal motion is currently available for the original silver coat only."
        if shutil.which("node") is None:
            return "Install Node.js and run Setup_Live_Rig.cmd first. Original animations are unchanged."
        d["live_rig"]=True
        self.lifelike.cancel(now)
        if cmd in ("live demo","live idle"):
            self.interaction_id+=1
            self.live.cancel(now)
            if cmd=="live idle":
                d["live_expressions"]=True
                self.live.idle_demo=True
            else:self.live.demo=True
        self.save();self.prompt()
        if cmd=="live idle":return "Expressive idle queued for a safe standing moment."
        return "Live routine queued for a safe idle moment." if cmd=="live demo" else "Live skeletal motion on."

    def hunt_passthrough(self, enabled):
        """Make the existing layered overlay ignore pointer hits during a hunt."""
        if os.name!="nt":return True
        from ctypes import wintypes
        user=ctypes.WinDLL("user32",use_last_error=True)
        user.GetParent.argtypes=[wintypes.HWND]
        user.GetParent.restype=wintypes.HWND
        user.GetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int]
        user.SetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int,wintypes.LONG]
        hwnd=user.GetParent(self.root.winfo_id())
        style=user.GetWindowLongW(hwnd,-20)
        if not style & 0x80000:return False
        if enabled and style & 0x20:return True
        if not enabled and not self.playful.window:return True
        updated=style|0x20 if enabled else style & ~0x20
        if not user.SetWindowLongW(hwnd,-20,updated):return False
        self.playful.window=hwnd if enabled else None
        return True

    def play_tick(self,now,d,air,toy):
        play=self.playful
        if play.window and not (self.live.active and self.live.active.play=="hunt"):
            px,py=self.pointer()
            if not (self.x<=px<=self.x+W and self.y<=py<=self.y+H):
                self.hunt_passthrough(False)
        if play.stage:
            play.update_hide(now,self)
            return
        if (not self.world or not d.get("live_rig") or self.body_active() or self.live.demo
                or self.live.idle_demo or self.motion.clip!="idle" or self.motion.first):
            return
        eligible,lo,hi=self.body_context(d,air,toy,self.live,True)
        if not eligible:return
        pointer=self.pointer() if d["tracking"] else None
        play.track(now,pointer)
        choice=play.choose(now,d,self.motion,self.world,self.windows.rects,pointer)
        if not choice:return
        action,target=choice
        self.motion.direction=1 if target.x>self.world.x else -1
        if action=="burst":
            self.motion.request("run",now,auto=True)
            self.motion.sequence=["jump",self.motion.rng.choice(["stretch","groom","sit"])]
        elif action=="hide":
            play.hide(now,self.motion,target,self.interaction_id)
        else:
            if action=="hunt" and not self.hunt_passthrough(True):return
            play.target=target
            try:
                self.live.start(now,d,self.x,lo,hi,self.motion.direction,self.interaction_id,
                                expressions=True,play=action)
            except Exception:
                self.live.cancel(now)
                self.problem="Play renderer unavailable."

    def live_tick(self,now,d,air,toy):
        player=self.live
        eligible,lo,hi=self.body_context(d,air,toy,player,d.get("live_rig",False))
        if not eligible:
            if player.active:player.cancel(now)
            return None
        if player.active and player.active.ambient and now>=self.motion.decide:
            player.cancel(now)
            return None
        try:
            if not player.active:
                # A demo can reserve one short explicit idle pause. Automatic
                # expressions only use spare time before the native decision.
                if player.idle_demo:
                    self.motion.decide=max(self.motion.decide,now+4.6)
                available=self.motion.decide-now
                if player.idle_demo and d.get("live_expressions",True):
                    started=player.start_ambient(now,d,self.x,lo,hi,self.motion.direction,self.interaction_id,available)
                elif player.ready(now) and d["energy"]>=30 and d["fullness"]>=30:
                    started=player.start(now,d,self.x,lo,hi,self.motion.direction,self.interaction_id,expressions=d.get("live_expressions",True))
                elif d.get("live_expressions",True) and not self.motion.first:
                    started=player.start_ambient(now,d,self.x,lo,hi,self.motion.direction,self.interaction_id,available)
                else:started=False
                if not started:return None
            pointer=None
            if d.get("tracking",True):
                try:
                    px,py=self.pointer()
                    if (px,py)!=(-1,-1):
                        pointer=(px,py,math.hypot(px-self.x-W/2,py-self.y-H+100))
                except (tk.TclError,AttributeError,TypeError,ValueError):pass
            scene=player.active
            if scene.play=="hunt" and pointer:
                vertical=(pointer[1]-(self.y+H-105))/105
                scene.look+=.12*(max(-1,min(1,vertical))-scene.look)
            if scene.play=="hunt" and scene.phase=="stalk" and not player.auto_reacted:
                if (self.playful.distracted or not pointer or pointer[2]>365
                        or (pointer[0]-self.x-W/2)*scene.direction<0):
                    player.auto_reacted=player.request_redirect(now,"observe",automatic=True)
            if scene.play in ("probe","investigate") and self.playful.target:
                target=self.playful.target
                if not player.auto_reacted and target not in interests(self.world,self.windows.rects):
                    player.auto_reacted=player.request_redirect(now,"observe",automatic=True)
            if scene.play and d["energy"]<35 and not player.auto_reacted:
                player.auto_reacted=player.request_redirect(now,"observe",automatic=True)
            player.consider(now,d,pointer if scene.play not in ("probe","investigate") else None)
            frame=player.step(now,lo,hi,self.interaction_id)
            if frame is None:
                if not player.active:return None
                # Renderer is working; never block Tk or move without a paired image.
                self.motion.account(now,d);self.motion.last=now
                return LIVE_POLL
            stamp=("live_"+str(frame.seed),frame.serial,frame.direction)
            self.display_body_frame(stamp,frame.png,frame.direction)
            if frame.decision and frame.decision.get("user"):
                self.say("Change planned after this step." if frame.decision["status"]=="accepted" else "No safe space for that change right now.",3,True)
            self.x=frame.x
            if self.world:self.world.x=self.x+HALF
            self.motion.direction=frame.direction
            self.motion.account(now,d);self.motion.last=now
            if self.last_eye_stamp is not None:
                self.canvas.itemconfigure(self.eye_sprite,state="hidden")
                self.last_eye_stamp=None;self.eye_photo=None
            if frame.done and not frame.ambient:
                self.motion.enter("idle",now)
                d["energy"]=max(0,d["energy"]-(2 if frame.mood=="relaxed" else 5))
                if self.motion.daily:
                    source = scene.play or ("play" if frame.mood=="playful" else "investigate")
                    self.motion.daily.finish(self.motion,now,d,(self.x-lo,hi-self.x),source,CADENCE)
            self.bound(stamp);self.position()
            return LIVE_POLL
        except Exception:
            player.cancel(now)
            d["live_rig"]=False
            self.problem="Live renderer unavailable. Run Setup_Live_Rig.cmd; using existing animations."
            self.say(self.problem,5,True)
            self.last_stamp=None
            return None

    def display_body_frame(self,stamp,raw,direction):
        photo=tk.PhotoImage(master=self.root,data=base64.b64encode(raw),format="png")
        if direction<0:
            mirror=tk.PhotoImage(master=self.root)
            self.root.tk.call(str(mirror),"copy",str(photo),"-subsample",-1,1)
            photo=mirror
        self.canvas.itemconfigure(self.sprite,image=photo)
        self.photo=photo;self.last_stamp=stamp

    def lifelike_tick(self,now,d,air,toy):
        player=self.lifelike
        eligible,lo,hi=self.body_context(d,air,toy,player,d.get("lifelike_motion",False))
        if not eligible:
            if player.active:player.cancel(now)
            return None
        if not player.active and (not player.ready(now) or d["energy"]<30 or d["fullness"]<30):
            return None
        try:
            if not player.active and not player.start(now,d,self.x,lo,hi,self.motion.direction,self.interaction_id):
                return None
            frame=player.step(now,lo,hi,self.interaction_id)
            if frame is None:return None
            stamp=("lifelike_"+frame.mood,frame.index,frame.direction)
            # Decode before moving the window; corrupt frame falls back cleanly.
            if stamp!=self.last_stamp:
                raw=player.pack.png(frame.mood,frame.index)
                self.display_body_frame(stamp,raw,frame.direction)
            self.x=frame.x
            if self.world:self.world.x=self.x+HALF
            self.motion.direction=frame.direction
            self.motion.account(now,d);self.motion.last=now
            if self.last_eye_stamp is not None:
                self.canvas.itemconfigure(self.eye_sprite,state="hidden")
                self.last_eye_stamp=None;self.eye_photo=None
            if frame.done:
                self.motion.enter("idle",now)
                d["energy"]=max(0,d["energy"]-(2 if frame.mood=="relaxed" else 5))
            self.bound(stamp);self.position()
            return frame.delay
        except Exception:
            player.cancel(now);player.pack.close()
            d["lifelike_motion"]=False
            self.problem="Experimental motion pack unavailable; original animations restored."
            self.last_stamp=None
            return None

    @lru_cache(maxsize=30)
    def image(self,name,index,direction):
        path=HEAD_ART/f"{index}.png" if name=="head643" else ART/name/f"{index}.png"
        im=self.coat_photo(path)
        if direction>0:
            return im
        out=tk.PhotoImage(master=self.root)
        self.root.tk.call(str(out),"copy",str(im),"-subsample",-1,1)
        return out

    @lru_cache(maxsize=36)
    def eye_image(self,name,index,gx,gy,direction):
        path=HEAD_ART/"gaze"/str(index)/f"{gx}_{gy}.png" if name=="head643" else ART/"gaze"/name/str(index)/f"{gx}_{gy}.png"
        im=self.coat_photo(path)
        if direction>0:
            return im
        out=tk.PhotoImage(master=self.root)
        self.root.tk.call(str(out),"copy",str(im),"-subsample",-1,1)
        return out

    def render_head_gaze(self,key,gx,gy,direction):
        box=HEAD_PATCHES.get(key,{}).get(f"{gx}_{gy}")
        stamp=("head643",key,direction,gx,gy) if box else None
        if stamp==self.last_eye_stamp:return
        self.last_eye_stamp=stamp
        if box:
            x,y,w,h=mirrored_box(box,direction,W)
            self.eye_photo=self.eye_image("head643",key,gx,gy,direction)
            self.place_eyes(x,y)
            self.canvas.itemconfigure(self.eye_sprite,image=self.eye_photo,state="normal")
        else:
            self.canvas.itemconfigure(self.eye_sprite,state="hidden")
            self.eye_photo=None

    def select_head(self,now,clip):
        d=self.state.data
        if not (d.get("head_tracking",True) and d["tracking"]) or d["quiet"] or self.focus_end:
            self.head.fixed=None
        enabled=bool(d.get("head_tracking",True) and d["tracking"] and not
                    (d["quiet"] or self.focus_end or self.drag is not None)
                    and self.motion.reverse_from is None and self.motion.clip=="sit"
                    and self.motion.posture.retract is None and self.motion.posture.pending is None)
        dx=dy=None
        if enabled:
            try:
                px,py=self.pointer()
                if (px,py)!=(-1,-1):
                    anchor=174 if self.motion.direction>0 else W-174
                    dx=(px-self.x-anchor)*self.motion.direction
                    dy=py-self.y-54-122
            except (tk.TclError,AttributeError,TypeError,ValueError):pass
        remaining=self.motion.hold_until-now if self.motion.hold_until else None
        return self.head.select(now,clip,self.motion.posture.start,self.motion.direction,dx,dy,enabled,remaining)

    def update_gaze(self,now,clip,index,direction):
        d=self.state.data
        active=bool(d.get("tracking",True) and not (d["quiet"] or self.focus_end or self.drag is not None)
                    and (clip in ("idle","sit","sit_front","sit_three") or
                         (clip.startswith("seat_") and clip.endswith(("_look","_breathe")))))
        gx=gy=0
        if active:
            try:
                if isinstance(self.route,ConnectedTrip) and self.route.index<len(self.route.stops):
                    destination,px=self.route.stops[self.route.index]
                    py=destination.top-90
                    if self.route.mount and self.route.index==self.route.outbound:
                        px=self.world.x+self.route.mount[1]*148
                        py=self.route.mount[0].top
                else:
                    px,py=(self.toy.ball,self.toy.floor-13) if self.toy else self.pointer()
                if (px,py)==(-1,-1):
                    raise ValueError("Pointer not on screen")
                # Head is on the forward side of the original sprite.
                anchor=197 if clip in ("idle","sit") or clip.startswith("seat_side_") else 181
                if direction<0:anchor=W-anchor
                dx=(px-self.x-anchor)*direction
                dy=py-self.y-54-117
                gx,gy=self.gaze.step(now,dx,dy)
                if self.attention.update(now,dx,dy,clip.startswith("seat_")):
                    self.motion.attend(now)
            except (tk.TclError,AttributeError,TypeError,ValueError):
                self.gaze.step(now,enabled=False)
        else:
            self.gaze.step(now,enabled=False)
            self.attention.update(now,0,0,False)
        rec=patch_info(clip,index,gx,gy)
        stamp=(clip,index,direction,gx,gy) if rec else None
        if stamp==self.last_eye_stamp:return
        self.last_eye_stamp=stamp
        if rec:
            x,y,w,h=mirrored_box(rec,direction,W)
            self.eye_photo=self.eye_image(clip,index,gx,gy,direction)
            self.place_eyes(x,y)
            self.canvas.itemconfigure(self.eye_sprite,image=self.eye_photo,state="normal")
        else:
            self.canvas.itemconfigure(self.eye_sprite,state="hidden")
            self.eye_photo=None

    def place_eyes(self,x,y):
        self.canvas.coords(self.eye_sprite,x,54+y)

    def prompt(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.timer=self.root.after(1,self.tick)
        self.update_controls()

    def caption(self,now):
        label=""
        if self.focus_end:
            sec=max(0,math.ceil(self.focus_end-now))
            label=f"Study   {sec//60:02}:{sec%60:02}"
        elif self.break_end:
            sec=max(0,math.ceil(self.break_end-now))
            label=f"Break   {sec//60:02}:{sec%60:02}"
        elif now<self.bubble_until and (not self.state.data["quiet"] or self.important):
            label=self.bubble
        if self.last_label==label:
            return
        self.last_label=label
        self.canvas.delete("caption")
        if label:
            text=self.canvas.create_text(W//2,29,text=label,width=W-24,justify="center",
                        font=("Segoe UI",10),fill="#283d61",tags="caption")
            x0,y0,x1,y1=self.canvas.bbox(text)
            bg=self.canvas.create_rectangle(x0-8,y0-5,x1+8,y1+5,fill="#f5f8ff",
                         outline="#95abce",tags="caption")
            self.canvas.tag_lower(bg,text)

    def tick(self):
        self.timer=None
        if self.closed:
            return
        try:
            self.step()
            self.failures=0
        except Exception:
            self.failures+=1
            if self.failures in (1,5):
                self.callback_error(*sys.exc_info())
            if not self.closed and self.timer is None:
                self.timer=self.root.after(min(1500,100*self.failures),self.tick)

    def climb_active(self):
        return bool(getattr(getattr(self,"climb",None),"active",None))

    def can_climb(self,d,starting=False,from_window=False):
        w=self.world
        return bool(w and not w.flight and self.drag is None and not self.dragged
            and d.get("edge_climb",False) and d.get("coat","silver")=="silver"
            and d["roam"] and not d["quiet"] and not self.focus_end
            and d["energy"]>=(50 if starting else 35) and d["fullness"]>=35
            and self.toy is None and self.toy_pending is None and self.route is None
            and not self.motion.sequence and not self.motion.chase_end and not self.motion.queued
            and not self.motion.user_plan and not getattr(self.live,"active",None)
            and not getattr(self.lifelike,"active",None)
            and (not starting or w.support and (w.support.id!=0 if from_window else w.support.id==0) and self.motion.clip=="idle"))

    def cancel_climb(self,now):
        if not self.climb_active():return
        s=self.climb.active
        w=self.world
        self.climb.cancel(now,w)
        if w and w.flight:
            self.air_started=now;self.air_kind="fall";self.air_action=None
        if self.motion.clip=="walk":self.motion.stop_walking(now)

    def climb_command(self,cmd):
        now=time.monotonic();d=self.state.data
        if cmd in ("climb on","climb off"):
            d["edge_climb"]=cmd.endswith("on")
            if not d["edge_climb"]:self.cancel_climb(now)
            self.save();self.prompt()
            return "Screen-edge climbing "+("enabled." if d["edge_climb"] else "disabled.")
        if not self.world:return "Type desktop on first."
        if not d.get("edge_climb",False):return "Type climb on to enable experimental climbing."
        if self.climb_active():return "I'm already on a climbing adventure."
        if not self.can_climb(d,starting=True):return "Let me rest on the desktop floor before climbing."
        w=self.world;work=self.work()
        w.sync(work,self.desktop_platforms(now,force=True),now)
        side=-1 if cmd.endswith(" left") else 1 if cmd.endswith(" right") else (-1 if w.x-w.ground.lo<w.ground.hi-w.x else 1)
        if cmd.startswith("climb window"):
            direction=-1 if cmd.endswith(" left") else 1 if cmd.endswith(" right") else None
            if not self.climb.start_ledge(w,self.windows.rects,direction,now,self.interaction_id):
                return "I need a clear, floor-adjacent window with a reachable top and space around its side."
            return "I'll approach the window, climb up and pull myself onto its top."
        style="hop" if cmd.startswith("climb jump") else "step"
        if not self.climb.start(w,self.windows.rects,side,now,self.interaction_id,style=style):return "That edge is obstructed or has too little room."
        return "I'll approach the edge, hop up and grip it." if style=="hop" else "I'll approach the edge, climb a little and return."

    def climb_tick(self,now,d):
        c=getattr(self,"climb",None);w=self.world
        if c is None or w is None:return None
        if not c.active:
            if now<c.due or not d.get("desktop_explore",True) or not self.can_climb(d,starting=True):return None
            side=-1 if w.x-w.ground.lo<w.ground.hi-w.x else 1
            if min(w.x-w.ground.lo,w.ground.hi-w.x)>120:return None
            self.windows.scan(now,self.work(),force=True)
            if not c.start(w,self.windows.rects,side,now,self.interaction_id):c.due=now+45;return None
        s=c.active
        try:
            # Always refresh anonymous window geometry; never move into a
            # newly covered edge. The normal physics synchronizes on return.
            work=self.work();self.windows.scan(now,work)
            if s.perch and s.rise<=1 and (not d.get("icon_explore") or
                    s.perch not in self.desktop_platforms(now)):
                self.cancel_climb(now);return None
            if work!=s.work or not self.can_climb(d) or (s.autonomous and not (d.get("desktop_explore",True) and d.get("intelligent_explore",True))) or not c.valid(w,self.windows.rects,self.interaction_id,now):
                self.cancel_climb(now);return None
            s.last_poll=now
            if s.stage=="approach":
                if self.motion.clip not in ("idle","walk"):self.cancel_climb(now);return None
                if abs(w.x-s.x)>1e-6:
                    direction=1 if s.x>w.x else -1
                    if self.motion.clip!="walk" or self.motion.direction!=direction:
                        self.motion.direction=direction;self.motion.request("walk",now)
                    return None
                self.motion.stop_walking(now);self.motion.enter("idle",now)
                self.motion.direction=s.side;self.head.fixed=None
                if not c.mount(now,w):self.cancel_climb(now);return None
                w.support=None
            self.motion.account(now,d);self.motion.last=now
            frame=c.step(now)
            if frame is None:return CLIMB_POLL
            stamp=("edge_climb",frame.serial,s.side)
            self.display_body_frame(stamp,frame.png,s.side)
            # Only advance world/window position after the exact paired PNG.
            w.x=s.x+s.side*frame.dx;w.y=s.floor-frame.rise
            self.x=w.x-HALF;self.y=w.y-FOOT
            if self.last_eye_stamp is not None:
                self.canvas.itemconfigure(self.eye_sprite,state="hidden");self.last_eye_stamp=None;self.eye_photo=None
            self.position()
            if frame.done:
                c.finish(now,w);d["energy"]=max(0,d["energy"]-3)
                if s.autonomous and s.style in ("ledge","ledgejump"):
                    remember(d,self.work(),w.x,w.y)
                    # Rest after arrival; do not immediately climb the same side.
                    w.next_explore=now+self.motion.rng.uniform(35,55)
                self.motion.enter("idle",now);self.motion.decide=now+6
                self.save()
            return CLIMB_POLL
        except Exception:
            self.cancel_climb(now);d["edge_climb"]=False
            self.problem="Climb renderer unavailable; normal movement restored."
            self.last_stamp=None;self.save()
            return None

    def can_explore(self,d,require_idle=False):
        w=self.world
        return bool(w and w.support and not w.flight and self.drag is None
            and self.toy is None and self.toy_pending is None
            and d.get("desktop_explore",True) and d.get("intelligent_explore",True)
            and d["roam"] and not self.blocked() and not d["quiet"]
            and d["energy"]>=(45 if require_idle else 35) and d["fullness"]>=30
            and not self.motion.sequence and not self.motion.chase_end and not self.motion.queued
            and not self.motion.user_plan and not self.body_active()
            and (not require_idle or self.motion.clip=="idle" and self.route is None))

    def begin_exploration(self,now,d,force=False):
        w=self.world;c=getattr(self,"climb",None)
        if (c and d.get("icon_explore") and d.get("edge_climb")
                and (force or now>=max(self.icon_due,c.window_due))
                and self.can_explore(d,require_idle=True) and self.can_climb(d,starting=True)):
            trip=ConnectedTrip.begin(w,self.windows.rects,d,self.motion.rng,now,self.interaction_id)
            if trip:
                self.route=trip
                self.icon_due=now+120
                return True
        if self.begin_icon_trip(now,d,force=force):return True
        # Existing opt-in gates; the automatic planner never calls an LLM.
        if c and self.can_explore(d,require_idle=True) and self.can_climb(d,starting=True,from_window=bool(w.support and w.support.id)):
            if w.support.id:
                # Prefer a natural return from a ledge, independent of uphill
                # cooldown, but only once the normal dwell has elapsed.
                if c.start_jump(w,self.windows.rects,now,self.interaction_id,autonomous=True):
                    w.next_explore=now+35;return True
            elif force or now>=c.window_due:
                plan=choose_window_climb(w,self.windows.rects,d,self.motion.rng)
                if plan and c.start_ledge(w,self.windows.rects,plan[3],now,self.interaction_id,target=plan[1],autonomous=True):
                    w.next_explore=now+35;return True
        try:journey=Journey.begin(self.world,d,self.motion.rng,now,self.interaction_id)
        except ValueError:journey=None
        self.world.next_explore=now+28
        if not journey:return False
        self.route=journey
        return True

    def exploration_tick(self,now,d):
        w=self.world;journey=self.route
        if not self.can_explore(d):
            self.route=None;self.motion.stop_walking(now);w.next_explore=now+18
            return None
        if self.motion.clip not in ("idle","walk"):
            self.route=None;w.next_explore=now+18
            return None
        icon_trip=isinstance(journey,IconTrip)
        action,wp=(journey.next(w,d,self.motion.rng,now,self.interaction_id,self.windows.rects)
                   if icon_trip else journey.next(w,d,self.motion.rng,now,self.interaction_id))
        if action=="mount":
            rect,side=wp
            if self.climb.start_ledge(w,self.windows.rects,side,now,self.interaction_id,
                                      target=rect,autonomous=True,perch=w.support):
                self.route=None
                self.motion.stop_walking(now)
                self.motion.direction=side
                self.motion.decide=now+2
                remember(d,self.work(),w.x,w.y)
            else:
                journey.mount=None
                journey.recovering=True
            return None
        if action=="look":
            self.motion.stop_walking(now)
            target=journey.stops[journey.index][1] if abs(wp.x-w.x)<=3 else wp.x
            self.motion.direction=1 if target>=w.x else -1
            self.motion.decide=now+2
            return None
        if action=="prepare":
            self.motion.stop_walking(now);self.motion.enter("idle",now)
            self.motion.direction=1 if wp.x>=w.x else -1
            self.motion.account(now,d);self.motion.last=now
            i=round(22*min(1,(now-journey.prepare_at)/.38))
            return "jump",i,1/30
        if action=="wait":
            self.motion.decide=max(self.motion.decide,now+1)
            if icon_trip and journey.landed_at is not None:
                self.motion.account(now,d);self.motion.last=now
                return "jump",min(70,49+round(21*max(0,now-journey.landed_at)/.65)),1/30
            return None
        if action=="walk":
            direction=1 if wp.x>w.x else -1
            if self.motion.clip!="walk" or self.motion.direction!=direction:
                self.motion.direction=direction;self.motion.request("walk",now)
            return None
        if action=="jump":
            if wp.surface in w.surfaces and self.start_flight(now,wp.surface,wp.x):
                journey.launched(self.interaction_id);self.route=journey
                return "jump",22,1/30
            # Existing physics is the authority; a rejected step ends safely.
            self.route=None;self.motion.stop_walking(now);w.next_explore=now+18
            return None
        if action=="arrived":
            if icon_trip and journey.completed_high:
                remember(d,self.work(),(journey.high.lo+journey.high.hi)/2,journey.high.top)
            remember(d,self.work(),w.x,w.y)
            self.route=None;self.motion.stop_walking(now)
            if isinstance(journey,ConnectedTrip) and not journey.recovering and d["energy"]>=65:
                plan=choose_window_climb(w,self.windows.rects,d,self.motion.rng)
                if plan and self.climb.start_ledge(w,self.windows.rects,plan[3],now,
                        self.interaction_id,target=plan[1],autonomous=True):
                    self.save()
                    return None
            self.motion.next_sit_view="sit_front";self.motion.request("sit",now,auto=True)
            w.next_explore=now+self.motion.rng.uniform(35,65)
            self.save()
        elif action=="abort":
            self.route=None;self.motion.stop_walking(now);w.next_explore=now+18
        return None

    def physics_tick(self,now,d):
        """Return override (clip, frame, delay) while airborne; none on ledge."""
        w=self.world
        if w is None or self.drag is not None:return None
        had_flight=w.flight is not None
        # Sleeping on the taskbar needs no window or icon queries. Keep normal
        # monitoring on raised supports and refresh before the first wake step.
        resting = (self.motion.clip=="sleep" and not w.flight and w.support==w.ground
                   and not self.route and now-self.motion.start>8)
        if not resting or now>=getattr(self,"rest_scan",0):
            w.sync(self.work(),self.desktop_platforms(now,force=bool(w.support and w.support.id>0 and now-self.windows.last>=.16)),now)
            self.rest_scan=now+4
        if isinstance(w.support,IconPerch) and not isinstance(self.route,IconTrip) and not self.climb_active():
            # Never let normal roam/idle animations balance on a tiny perch.
            w.drop(now,w.x,w.y)
        if w.flight and not had_flight:
            if self.motion.daily:
                self.motion.daily.clear()
                if not self.motion.user_plan:
                    self.motion.sequence.clear()
            if isinstance(self.route,ConnectedTrip):self.route=None
            self.stop_toy(now)
            if not isinstance(self.route,Journey):self.route=None
            self.air_started=now;self.air_kind="fall";self.air_action=None
            self.motion.stop_walking(now);self.motion.queued=None
        if w.flight:
            # Freeze scheduler clock rather than advancing actions underneath the
            # physical jump/fall. Decay/recovery is bounded by existing account.
            self.motion.account(now,d);self.motion.last=now
            result=w.step(now)
            if result and result[0]!="land":
                kind,fraction=result
                # The baked jump has anticipation and landing. In actual flight
                # select only its existing airborne segment (22..49).
                i=round(22+27*fraction) if kind=="jump" else 39
                self.x=w.x-HALF
                self.y=w.y-54-JUMP_CONTACT[i]
                return "jump",i,1/30
        if w.landed:
            w.landed=False
            action=self.air_action;self.air_action=None
            self.air_started=None;self.air_kind=None
            self.motion.enter("idle",now)
            if action and not (self.focus_end and action in ("walk","run","jump","chase","play")):
                self.motion.request(action,now)
            elif isinstance(self.route,Journey):
                if isinstance(self.route,IconTrip):
                    self.route.landed(now,w)
                    if isinstance(self.route,ConnectedTrip) and w.support.id>0:
                        self.route.ready_at=now+self.motion.rng.uniform(1.6,3.2)
                else:self.route.landed(now)
            elif not self.focus_end and not d["quiet"]:
                self.motion.next_sit_view="sit_front"
                self.motion.request("sit",now,auto=True)
            w.next_explore=now+35
        self.x=w.x-HALF;self.y=w.y-FOOT
        if self.climb_active():return None
        if isinstance(self.route,Journey):
            return self.exploration_tick(now,d)
        if self.route:
            target_id,launch,tx=self.route
            if self.blocked() or d["quiet"] or not w.support:
                self.route=None
            else:
                candidates=[p for p in w.surfaces if p.id==target_id and p.top<=w.y and p.contains(tx)]
                if not candidates:
                    self.route=None;self.motion.stop_walking(now)
                else:
                    target=candidates[0]
                    if abs(tx-w.x)<=min(260,MAX_SIDE) and self.start_flight(now,target,tx):
                        return "jump",22,1/30
                    if self.motion.clip=="idle" or self.motion.clip=="walk" and now-self.motion.start>=CLIPS["walk"]["len"]:
                        self.motion.direction=1 if launch>w.x else -1
                        self.motion.request("walk",now)
        # Only choose a platform while otherwise idle. No autonomous
        # exploration when focus/quiet/roaming disabled or low energy.
        if (self.toy is None and self.toy_pending is None and d.get("desktop_explore",True) and d["roam"] and not self.blocked()
                and not d["quiet"] and d["energy"]>=45 and self.motion.clip=="idle"
                and not self.motion.sequence and not self.motion.chase_end
                and now>=w.next_explore and not self.body_active()):
            w.next_explore=now+28
            if self.route is not None:return None
            if d.get("intelligent_explore",True):
                if self.can_explore(d,require_idle=True) and self.begin_exploration(now,d):
                    return self.exploration_tick(now,d) if isinstance(self.route,Journey) else None
                return None
            targets=w.targets(include_ground=True)
            if targets:
                target,x=self.motion.rng.choice(targets[:3])
                if self.start_flight(now,target,x):
                    return "jump",22,1/30
        return None

    def step(self):
        now=time.monotonic()
        self.voice_tick(now)
        d=self.state.data
        if now-self.last_min>=60:
            self.last_min=now
            d["fullness"]=max(0,d["fullness"]-1)
            self.x0,self.y0,self.x1,self.y1=self.work_area()
            self.save()
        if self.focus_end and now>=self.focus_end:
            self.focus_end=None
            d["focus_sessions"]+=1
            d["focus_minutes"]+=self.focus_duration
            self.focus_started=None
            self.break_end=now+d["break_length"]*60
            d["affection"]=min(100,d["affection"]+5)
            self.say("Well done! Time for a break.",8,True)
            self.motion.decide=now+12
            self.save()
        if self.break_end and now>=self.break_end:
            self.break_end=None
            self.say("Break finished. Ready for another focus session?",6,True)
        try:
            msg,answer,ok,is_plan,token=self.results.get_nowait()
            self.ai_busy=False
            if is_plan and ok:
                try: actions=validate_plan(json.loads(answer))
                except (ValueError,TypeError):actions=None
                if token!=self.interaction_id or not d["ai"]:
                    answer="Activity suggestion skipped because you interacted with me."
                elif not actions:
                    answer="My local model suggested an invalid sequence. "+self.run_plan(suggested_plan(d))
                else:
                    answer=self.run_plan(actions)
            elif ok:
                self.history=(self.history+[{"role":"user","content":msg},{"role":"assistant","content":answer}])[-8:]
            self.add_chat(PET_NAME,answer)
            self.say(answer[:70])
        except queue.Empty:
            pass
        if self.drag is not None and now-self.drag_at>3:
            if self.dragged:self.release(None)
            else:self.drag=None;self.dragged=False
        cursor=None
        if self.motion.chase_end or (d.get('tracking',True) and not d.get('quiet',False) and self.motion.clip in ('idle','sit')):
            px,py=self.pointer()
            cursor=(px-self.x-W/2,0 if self.world and self.world.support else py-self.y-H+90)
        climb_delay=self.climb_tick(now,d)
        if climb_delay is not None:
            self.caption(now)
            if now>=self.status_at:self.refresh_status();self.update_controls();self.status_at=now+.5
            if self.timer is None and not self.closed:self.timer=self.root.after(max(5,math.ceil((now+climb_delay-time.monotonic())*1000)),self.tick)
            return
        air=self.physics_tick(now,d)
        toy=None if air else self.toy_tick(now,d)
        self.play_tick(now,d,air,toy)
        # Live mode takes precedence; the cached mode remains a separate fallback.
        lifelike_delay=None
        if not self.playful.stage and (d.get("live_rig",False) or getattr(getattr(self,"live",None),"active",None)):
            lifelike_delay=self.live_tick(now,d,air,toy)
        if lifelike_delay is None and not d.get("live_rig",False):
            lifelike_delay=self.lifelike_tick(now,d,air,toy) if d.get("lifelike_motion",False) or getattr(getattr(self,"lifelike",None),"active",None) else None
        if lifelike_delay is not None:
            self.caption(now)
            if now>=self.status_at:
                self.refresh_status();self.update_controls();self.status_at=now+.5
            if self.timer is None and not self.closed:
                self.timer=self.root.after(max(5,math.ceil((now+lifelike_delay-time.monotonic())*1000)),self.tick)
            return
        if air or toy:
            clip,i,delay=air or toy
        else:
            surface=self.world.support if self.world and self.drag is None else None
            room=(self.world.x-surface.lo,surface.hi-self.world.x) if surface else (self.x-self.x0,self.x1-W-self.x)
            clip,i,dx,dy,delay=self.motion.advance(now,d,time.localtime().tm_hour,
                  room,self.blocked() or self.drag is not None,cursor,
                  study=bool(self.focus_end and self.drag is None))
            if self.motion.notice:self.say(self.motion.notice)
            if self.drag is None:
                if self.world and surface:
                    if self.climb_active():dx=self.climb.limit_walk(self.world,dx)
                    elif isinstance(self.route,Journey):dx=self.route.limit_walk(self.world,dx)
                    hit=self.world.walk(dx)
                    self.x=self.world.x-HALF;self.y=self.world.y-FOOT
                    if hit and self.motion.clip in ("walk","run"):
                        self.motion.stop_walking(now)
                else:
                    self.x+=dx;self.y+=dy
            clip,i=display_frame(self.motion,clip,i)
        head=None if air or toy else self.select_head(now,clip)
        stamp=("head643",head[0],self.motion.direction) if head else (clip,i,self.motion.direction)
        self.bound(stamp)
        self.position()
        if self.playful.stage:
            left,right=self.playful.visible_span(self.x,W)
            masked=("hidden",0,0) if left==right else ("peek",(stamp,left,right),self.motion.direction)
            if masked!=self.last_stamp:
                photo=tk.PhotoImage(master=self.root,width=W,height=SPRITE_HEIGHT)
                if right>left:
                    self.root.tk.call(str(photo),"copy",str(self.image(*stamp)),"-from",left,0,right,SPRITE_HEIGHT,
                                      "-to",left,0)
                self.canvas.itemconfigure(self.sprite,image=photo)
                self.photo=photo
                self.last_stamp=masked
        elif stamp!=self.last_stamp:
            photo=self.image(*stamp)
            self.canvas.itemconfigure(self.sprite,image=photo)
            self.photo=photo
            self.last_stamp=stamp
        if self.playful.stage:
            self.canvas.itemconfigure(self.eye_sprite,state="hidden")
            self.last_eye_stamp=None
        elif head:
            self.render_head_gaze(head[0],head[1],head[2],self.motion.direction)
            delay=min(delay,head[3])
        else:
            self.update_gaze(now,clip,i,self.motion.direction)
        self.caption(now)
        if now>=self.status_at:
            self.refresh_status()
            self.update_controls()
            self.status_at=now+.5
        if self.timer is None and not self.closed:
            self.timer=self.root.after(max(5,math.ceil((now+delay-time.monotonic())*1000)),self.tick)

    def close(self):
        if self.closed:
            return
        self.closed=True
        self.voice.cancel()
        self.icons.clear()
        self.cancel_climb(time.monotonic())
        self.coats.close()
        self.lifelike.pack.close()
        self.live.cancel(time.monotonic())
        self.stop_toy(reset_motion=False)
        self.save()
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.image.cache_clear()
        self.eye_image.cache_clear()
        self.root.destroy()

def main():
    if os.name=="nt":
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError,OSError):
            pass
    root=tk.Tk()
    root.withdraw()
    try:
        lock=session()
        print("Python architecture:", interpreter())
        pet=Pet(root)
    except Exception as e:
        messagebox.showerror(PET_NAME,str(e),parent=root)
        root.destroy()
        raise
    root.deiconify()
    root.after(150,pet.show_controls)
    try:
        root.mainloop()
    finally:
        lock.close()

if __name__=="__main__":
    main()
