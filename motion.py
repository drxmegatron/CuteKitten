"""Offline animation and activity scheduler. Time is monotonic seconds."""
from pathlib import Path
from bisect import bisect_right
import math
import random
import json
from posture import Posture
from daily import Daily
from companion import validate_plan
from play_world import approach_velocity

ART = Path(__file__).resolve().parent / "art"
CLIPS = json.loads((ART / "manifest.json").read_text(encoding="utf-8"))
W, H = 304, 240
NEW_ACTIONS = ("run", "jump", "sit", "groom", "yawn")
TRAVEL = ("walk", "run", "jump")
STATIONARY = ("sit", "groom", "yawn")
# Seconds between starts, plus a soft maximum absence (when eligible).
CADENCE = {"walk":(28,90), "run":(55,170), "jump":(65,190),
           "play":(32,100), "groom":(35,100), "stretch":(35,115),
           "yawn":(45,160), "sit":(28,80)}
ENERGY_PER_MIN = {"idle":-2, "sit":1, "sleep":14, "bed":1, "wake":0,
                  "walk":-18, "run":-32, "jump":-24, "play":-22,
                  "groom":-3,"stretch":-4,"yawn":-1}

class Motion:
    def __init__(self, now, rng=None, *, daily=False):
        self.daily = Daily(now) if daily else None
        self.rng = rng or random.Random()
        self.clip = "idle"
        self.start = now
        self.created = now
        self.activity_time = {}
        self.direction = -1
        self.decide = now + 2
        self.next_walk = now + 2 # initial welcome walk only
        self.first = True
        self.sit_index=0
        self.sit_view="sit_front"
        self.next_sit_view=None
        self.manual = False
        self.chase_end = 0
        self.chase_vx=self.chase_vy=0.
        self.chase_distance=0.
        self.nap_end = None
        self.queued = None
        self.previous_x = 0
        self.last = now
        self.not_before = now
        self.notice = None
        self.travel_scale = None
        self.recent = {}
        self.last_nap = now
        self.nap_due = now + self.rng.uniform(170,230)
        self.sit_due = now + 20
        self.hold_until = None
        self.sequence = []
        self.user_plan = False
        self.story_due = now + 38
        self.last_attention = -1e9
        self.auto = False
        self.energy_fraction = 0.
        self.last_frame = 0
        self.reverse_from = None
        self.reverse_start = 0
        self.hunger_notice = now
        self.posture=Posture()
        self.temperament = self.rng.uniform(.8, 1.2)
        self.curiosity = .5
        self.emotion = 'content'
        self.emotion_until = now
        self.last_interaction = now
        self.startle_until = now
        self.last_exploration_pause = now
        self.last_cursor = None
        self.cursor_interest_at = now
        self.cursor_sample_at = now
        self.activity_bout = 'relaxed'
        self.bout_until = now + 30
        self.habit_sample_at = now + 30
        self.investigate_due = now + 60
        self.investigating = False

    @property
    def sleeping(self):
        return self.clip in ("bed", "sleep")

    @property
    def landing(self):
        return bool(self.daily and self.clip=="jump" and self.auto)

    def enter(self, name, now):
        self.posture.clear()
        self.clip, self.start, self.previous_x = name, now, 0
        self.travel_scale = None
        self.hold_until = None
        self.reverse_from = None
        self.last_frame = 0
        if name in CADENCE:
            self.recent[name] = now
        if name == "sit":
            self.sit_view=self.next_sit_view or ("sit_front","sit_three","sit")[self.sit_index%3]
            self.next_sit_view=None
            self.sit_index+=1
            self.sit_due = now + self.rng.uniform(65,100)
        if name == "idle":
            self.manual = False
            self.auto = False
            self.decide = now + self.rng.uniform(2.5,6.5)

    def stop_walking(self, now):
        self.chase_end = 0
        self.investigating = False
        self.chase_vx=self.chase_vy=0.
        self.manual = False
        if self.clip in TRAVEL:
            self.enter("idle", now)
        if self.queued in (*TRAVEL, "chase"):
            self.queued = None
        self.sequence = [a for a in self.sequence if a not in TRAVEL]

    def interrupt_pose(self, now):
        # Retrace the pose to standing, rather than jumping to a different
        # silhouette. Accelerate the retrace to bound interaction latency.
        if self.reverse_from is None:
            self.reverse_from = self.last_frame
            self.reverse_start = now+self.posture.unwind(now)
            self.hold_until = None

    def request(self, name, now, auto=False):
        if self.daily and not auto:
            if self.daily.pending:
                self.sequence.clear()
            self.daily.clear()
        if name not in (*NEW_ACTIONS,"walk","stretch","play","pet","feed","sleep","wake","chase","idle"):
            return False
        if (not auto and name in ("groom","yawn") and self.clip=="sit"
                and self.hold_until is not None and now-self.start>=1.25):
            self.posture.pending=name
            self.hold_until=max(self.hold_until,now+10)
            return True
        if not auto and name in ('pet','feed'):
            self.last_interaction = now
            if self.landing or (self.daily and self.auto and name=="pet"
                                and self.clip in ("walk","run") and not self.chase_end):
                # Keep root motion paired with the feet through the end of
                # this stride or landing. The latest interaction takes priority.
                self.sequence.clear()
                self.user_plan = False
                self.queued = name
                return True
        self.first = False
        self.chase_end = 0
        self.investigating = False
        old_auto = self.auto
        if not auto:
            self.sequence.clear()
            self.user_plan = False
        self.nap_end = None
        self.queued = None
        self.manual = (name in (*TRAVEL, "chase") and not auto)
        if name == "sleep" and self.sleeping:
            if auto:
                self.nap_end = now + 120
            return
        if self.sleeping:
            self.not_before = now + 75
            self.last_nap = now
            self.nap_due = now + self.rng.uniform(185,250)
            if self.daily and auto and now-self.last_interaction>600:
                self.nap_due = now+self.rng.uniform(360,720)
            if self.clip == "bed":
                self.start = now - max(0, CLIPS["bed"]["len"] - (now-self.start))
                self.clip = "undo"
            else:
                self.enter("wake", now)
            if name != "wake":
                self.queued = name
            return
        if self.clip in ("wake","undo"):
            self.queued = name if name != "wake" else None
            return
        if self.clip in STATIONARY and name != self.clip and (old_auto or self.hold_until is not None):
            self.queued = name if name != "wake" else None
            self.interrupt_pose(now)
            return
        if name == "sleep":
            if self.clip in STATIONARY:
                self.queued = name
                return
            self.enter("bed", now)
            self.last_nap = now
            if auto:
                self.nap_end = now + self.rng.uniform(95,135)
                if self.daily and now-self.last_interaction>600:
                    self.nap_end = now+self.rng.uniform(300,720)
            self.auto = auto
        elif name == "chase":
            self.chase_end = now + 8
            self.enter("idle", now)
            self.manual = True
        elif name != "wake":
            if self.clip in STATIONARY and name != self.clip:
                self.queued = name
                return
            self.enter(name, now)
            self.auto = auto
            if name == "sit":
                self.hold_until = now + self.rng.uniform(29,43)

    def plan(self, actions, now):
        actions=validate_plan(actions)
        if not actions:return False
        self.request(actions[0],now,auto=True)
        self.sequence=actions[1:]
        if self.clip=="sit" and self.sequence and self.hold_until:self.hold_until=now+10
        self.user_plan=True
        return True

    def attend(self, now):
        if self.clip=="sit" and self.hold_until and now-self.start>=1.25 and now-self.last_attention>=20:
            if self.posture.name and self.posture.name.endswith(("_breathe","_look")):
                self.posture.pending="look"
                self.last_attention=now
                return True
        return False

    def exploration_pause(self, now, d):
        if self.user_plan or self.manual or self.chase_end or not d.get('roam',True):
            return False
        if now-self.last_exploration_pause < 20:
            return False
        self.last_exploration_pause = now
        self.decide = now+self.rng.uniform(1.5,3.5)
        return True

    def wake_sequence(self, d):
        if d['energy'] < 45:
            return ['yawn','groom']
        return ['yawn','stretch','groom']

    def story(self, act, now, d):
        # Existing clips form short contextual stories, not new animations.
        # Honor cooldowns and avoid piling on travel when tired.
        if now<self.story_due or self.sequence or self.user_plan:return
        candidates={"walk":["sit"],"run":["yawn","sit"],"jump":["groom","sit"],
                    "play":["groom","sit"],"stretch":["walk"],"groom":["sit"]}
        tail=candidates.get(act,[])
        if act=='walk' and self.emotion=='curious':tail=['sit']
        if act=='play' and self.emotion=='sleepy':tail=['groom','yawn']
        if d["energy"]<45:tail=[x for x in tail if x not in TRAVEL]
        if not d["roam"]:tail=[x for x in tail if x not in TRAVEL]
        tail=[x for x in tail if now-self.recent.get(x,-1e9)>=CADENCE[x][0]]
        if tail and self.rng.random()<.65:
            self.sequence=tail[:2]
            self.story_due=now+self.rng.uniform(70,110)

    def observe(self, now, cursor):
        # Sample relative cursor motion only while stationary; no screen capture.
        if now-self.cursor_sample_at < .25:
            return
        elapsed = min(2., now-self.cursor_sample_at)
        self.cursor_sample_at = now
        if cursor is None or self.clip not in ('idle', 'sit'):
            self.last_cursor = None
            self.curiosity = max(.1, self.curiosity-elapsed*.025)
            return
        distance = math.hypot(*cursor)
        moving = self.last_cursor is not None and math.hypot(cursor[0]-self.last_cursor[0], cursor[1]-self.last_cursor[1]) > 12
        if self.last_cursor is not None and distance < 75 and math.hypot(cursor[0]-self.last_cursor[0],cursor[1]-self.last_cursor[1]) > 85:
            self.startle_until = now + 4
        self.last_cursor = cursor
        if moving and 35 < distance < 350:
            self.curiosity = min(1., self.curiosity+elapsed*.18)
            self.cursor_interest_at = now
        else:
            self.curiosity = max(.1, self.curiosity-elapsed*.035)

    def wants_investigation(self, now, d, cursor):
        return (cursor is not None and d.get('roam', True) and d.get('tracking', True)
                and d['energy'] >= 60 and d['fullness'] >= 35
                and now >= self.startle_until and self.curiosity >= .8 and now >= self.investigate_due
                and now-self.cursor_interest_at <= 3 and 65 < math.hypot(*cursor) < 260)

    def learn_habits(self, now, d, hour, room):
        if now < self.habit_sample_at:
            return
        self.habit_sample_at = now + 30
        zones=d.get('rest_zones')
        hours=d.get('active_hours')
        if zones is not None and self.clip in ('sit','sleep') and sum(room)>0:
            zone=min(2,max(0,int(3*room[0]/sum(room))))
            zones[zone]=min(1000,zones[zone]+1)
        if hours is not None and self.clip in (*TRAVEL,'play'):
            hours[hour]=min(1000,hours[hour]+1)

    def preferred_direction(self, d, room):
        zones=d.get('rest_zones',[0,0,0])
        if max(zones)<3 or sum(room)<=0 or self.rng.random()>.55:
            return self.rng.choice([-1,1])
        target=(zones.index(max(zones))+.5)/3
        position=room[0]/sum(room)
        return (1 if target>position else -1) if abs(target-position)>.12 else self.rng.choice([-1,1])

    def update_emotion(self, now, d):
        if now < self.startle_until:
            self.emotion = 'startled'
            self.emotion_until = self.startle_until
            return
        if now < self.emotion_until:
            return
        if d['energy'] < 40:
            mood = 'sleepy'
        elif now-self.last_interaction < 25 and d['affection'] >= 55:
            mood = 'affectionate'
        elif self.curiosity >= .75:
            mood = 'curious'
        elif d['energy'] >= 65 and self.activity_bout == 'playful':
            mood = 'playful'
        elif now-self.last_interaction > 180 and self.curiosity < .3 and d['energy'] >= 50:
            mood = 'bored'
        else:
            mood = 'content'
        self.emotion = mood
        self.emotion_until = now + 8

    def emotional_weight(self, action):
        weights = {
            'sleepy': {'sit':1.8,'yawn':2.,'run':.25,'jump':.25,'play':.4},
            'startled': {'sit':1.6,'groom':1.3,'play':.2,'jump':.3},
            'affectionate': {'sit':1.7,'groom':1.4},
            'curious': {'walk':1.7,'sit':1.2},
            'playful': {'play':1.8,'run':1.4,'jump':1.4},
            'bored': {'walk':1.8,'play':1.4},
            'content': {'groom':1.4,'sit':1.3}
        }
        return weights.get(self.emotion,{}).get(action,1.)

    def choice(self, now, d, hour, room=(0,0)):
        night = hour >= 22 or hour < 6
        if now >= self.not_before and (d["energy"] < 35 or now >= self.nap_due or
                (night and d["energy"] < 58 and now-self.last_nap > 90)):
            return "sleep"
        if now >= self.bout_until:
            self.activity_bout = self.rng.choices(['relaxed','exploring','playful'], weights=[2.5, self.temperament, self.temperament*(.5+self.curiosity)])[0]
            self.bout_until = now + self.rng.uniform(35,95)
        if now >= self.sit_due:
            return "sit"
        eligible = ["stretch","play","sit","groom","yawn"]
        if d["energy"] < 35:
            eligible = ['sit','groom','yawn']
        if d["roam"] and d["energy"] >= 35:
            eligible.append("walk")
            if d["energy"] >= 38:
                eligible.extend(("run","jump"))
        # Overdue activities dominate the draw; cooldown prevents repeats.
        # Unseen clips age from session start (rather than forcing a burst).
        if now >= self.hunger_notice and d["fullness"] < 30:
            self.hunger_notice = now + 180
            return "hungry"
        ready = [a for a in eligible if now-self.recent.get(a,-1e9)>=CADENCE[a][0]]
        if not ready:
            return "idle"
        drives = self.daily.drives(self,d,now,room) if self.daily else {}
        def score(a):
            age=now-self.recent.get(a,self.created-30)
            lo,hi=CADENCE[a]
            target={"walk":.065,"play":.04,"groom":.05,"stretch":.035,"yawn":.025,
                    "run":.025,"jump":.02,"sit":.22}[a]
            share=self.activity_time.get(a,0)/max(60,now-self.created)
            balance=max(.5,min(3,target/max(.005,share)))
            mood=1.
            if a in ("run","jump","play"):
                mood*=.65 if d["fullness"]<35 else 1.12 if d["affection"]>=65 else 1.
            if a in ("sit","groom","yawn") and d["energy"]<55:mood*=1.25
            if night and a in TRAVEL:mood*=.75
            hours=d.get('active_hours',[])
            if a in (*TRAVEL,'play') and hours and max(hours)>=3:
                mood*=.85+.35*hours[hour]/max(hours)
            if a in ('play','run','jump'):
                mood *= (.55 + self.curiosity) * self.temperament
                mood *= 1.8 if self.activity_bout == 'playful' else .65 if self.activity_bout == 'relaxed' else 1.
            if a == 'walk' and self.activity_bout == 'exploring':mood *= 1.8
            if a in ('sit','groom','yawn') and self.activity_bout == 'relaxed':mood *= 1.6
            return max(.2,min(6,(age/hi)**2*2))*balance*mood*self.emotional_weight(a)*drives.get(a,1)
        overdue=[a for a in ready if now-self.recent.get(a,self.created)>CADENCE[a][1]]
        if overdue:
            return max(overdue,key=lambda a:(now-self.recent.get(a,self.created))/CADENCE[a][1])
        return self.rng.choices(ready,weights=[score(a) for a in ready])[0]

    def account(self, now, d):
        # Keep persisted values integer-compatible with old memory.json.
        # Avoid a huge jump after a suspended laptop or clock gap.
        elapsed=max(0,min(2,now-self.last))
        self.activity_time[self.clip]=self.activity_time.get(self.clip,0)+elapsed
        self.energy_fraction += elapsed*ENERGY_PER_MIN.get(self.clip,-1)/60
        whole=math.trunc(self.energy_fraction)
        if whole:
            d["energy"]=max(0,min(100,d["energy"]+whole))
            self.energy_fraction-=whole

    def advance(self, now, d, hour, room, blocked=False, cursor=None, study=False):
        self.account(now,d)
        if not blocked and not study and not d.get('quiet',False):
            self.learn_habits(now,d,hour,room)
        temperament = d.get('temperament', 0)
        if isinstance(temperament, int) and 80 <= temperament <= 120:
            self.temperament = temperament / 100
        dt = max(0, min(.08, now-self.last))
        self.last = now
        dx = dy = 0.
        self.notice = None
        self.observe(now, None if blocked or study or d['quiet'] else cursor)
        self.update_emotion(now,d)
        if self.daily and (blocked or study or d["quiet"] or
                           (self.daily.pending and not self.sequence)):
            if self.daily.pending:
                self.sequence.clear()
            self.daily.clear()
        if blocked:
            if not self.landing:
                self.stop_walking(now)
            self.sequence.clear()
            self.user_plan=False
            if study and self.queued in (*TRAVEL,"chase","play"):
                self.queued=None
        if self.nap_end and now >= self.nap_end:
            auto_wake=self.auto
            self.request("wake", now, auto=True)
            if auto_wake and not blocked and not self.daily:
                self.sequence=self.wake_sequence(d)
        if self.investigating and (cursor is None or study or d['quiet'] or not d['roam'] or not d.get('tracking', True) or d['energy'] < 45 or (cursor is not None and math.hypot(*cursor) <= 55)):
            self.stop_walking(now)
        if self.chase_end and (now >= self.chase_end or cursor is None):
            self.stop_walking(now)
        if self.clip in TRAVEL and not (d["roam"] or self.chase_end or self.manual or self.landing):
            self.stop_walking(now)

        # During a seated hold, use frames from the already-approved sitting
        # pose, ping-ponged at 8 fps. Return through the standing transition.
        held = self.clip=="sit" and self.hold_until is not None and now-self.start>=1.25
        if held and now>=self.hold_until:
            self.interrupt_pose(now)
            held=False
        if self.reverse_from is not None:
            if now-self.reverse_start >= self.reverse_from/(CLIPS[self.clip]["fps"]*2):
                action=self.queued
                self.queued=None
                self.enter("idle",now)
                if action and not (blocked and action in (*TRAVEL,"chase")):
                    self.request(action,now,auto=bool(self.sequence or self.user_plan or self.auto))
        elif self.clip not in ("idle","sleep") and not held and not (self.chase_end and self.clip=="walk"):
            key="bed" if self.clip=="undo" else self.clip
            if now-self.start>=CLIPS[key]["len"]:
                if self.clip=="bed":
                    self.enter("sleep",now)
                elif self.queued:
                    action,self.queued=self.queued,None
                    self.enter("idle",now)
                    if not (blocked and action in (*TRAVEL,"chase")):
                        self.request(action,now,auto=bool(self.sequence or self.user_plan or self.auto))
                else:
                    finished=self.clip
                    was_auto=self.auto
                    self.enter("idle",now)
                    if self.sequence:
                        self.decide=now+.8
                    if finished=='walk' and was_auto and not blocked and not study and not d['quiet']:
                        self.exploration_pause(now,d)
                    if self.daily and was_auto and not blocked and not study:
                        self.daily.finish(self,now,d,room,finished,CADENCE)

        if not blocked and self.chase_end and cursor is not None:
            cx,cy=cursor
            distance=math.hypot(cx,cy)
            if distance>42 or math.hypot(self.chase_vx,self.chase_vy)>1:
                if self.clip!="walk":
                    self.enter("walk",now)
                    self.chase_distance=0.
                # Brake before mirroring. A cursor crossing behind the kitten
                # should never make the feet travel backwards under the body.
                speed=min(65. if self.investigating else 90.,math.sqrt(2*300*max(0,distance-42)))
                desired=cx/max(1,distance)*speed
                if desired*self.chase_vx<0:
                    desired=0.
                self.chase_vx=approach_velocity(self.chase_vx,desired,dt)
                self.chase_vy=approach_velocity(self.chase_vy,cy/max(1,distance)*speed,dt)
                if abs(self.chase_vx)>1 and self.chase_vx*self.direction<0:
                    self.direction*=-1
                    self.chase_distance=0.
                dx,dy=self.chase_vx*dt,self.chase_vy*dt
                self.chase_distance+=math.hypot(dx,dy)
            elif self.clip=="walk":
                self.chase_vx=self.chase_vy=0.
                self.enter("idle",now)
        elif self.clip=="idle" and now>=self.decide:
            if study:
                # Study never initiates travel, play, or speech.
                self.request("sleep" if d["energy"]<55 else "sit",now,auto=True)
                if self.clip=="sit":
                    self.hold_until=now+90
            elif not blocked and not d["quiet"]:
                linked = bool(self.daily and self.daily.pending and self.sequence)
                if self.first and d["roam"] and d["energy"]>=35:
                    act="walk"
                elif self.sequence:
                    act=self.sequence.pop(0)
                    if linked:
                        act=self.daily.take(self,act,now,d,room)
                    if not self.user_plan and ((act in TRAVEL and not d['roam']) or (act in (*TRAVEL,'play') and d['energy']<35)):
                        act='idle'
                elif self.user_plan:
                    self.user_plan=False
                    act="idle"
                elif self.wants_investigation(now,d,cursor):
                    self.request('chase',now,auto=True)
                    self.manual = False
                    self.investigating = True
                    self.chase_end = now + 2.5
                    self.investigate_due = now + self.rng.uniform(90,150)
                    act='idle'
                else:
                    if self.daily:
                        self.daily.clear()
                    act=self.choice(now,d,hour,room)
                if (self.daily and act=="sleep" and not self.user_plan
                        and not (linked and now-self.recent.get("walk",-1e9)<12)
                        and self.daily.seek(self,d,room,CLIPS["walk"]["x"][-1])):
                    act="walk"
                self.first=False
                if act=="hungry":
                    self.notice="A little snack?"
                    self.decide=now+5
                elif act=="idle":
                    self.decide=now+(.6 if linked else 5)
                else:
                    if act=="walk" and self.daily and self.daily.heading:
                        self.direction=self.daily.heading
                        self.daily.heading=None
                    elif act in TRAVEL and not linked:
                        self.direction=self.preferred_direction(d,room) if act=='walk' else self.rng.choice([-1,1])
                        if room[int(self.direction>0)]<278:
                            self.direction=1 if room[1]>room[0] else -1
                    if act=="sit" and d.get("head_tracking",False) and d.get("tracking",True):
                        self.next_sit_view="sit_front"
                    self.request(act,now,auto=True)
                    if self.user_plan and self.sequence and self.clip=="sit":
                        self.hold_until=now+10
                    if not self.user_plan and not self.daily:self.story(act,now,d)

        key="bed" if self.clip=="undo" else self.clip
        spec=CLIPS[key]
        elapsed=max(0,now-self.start)
        if self.reverse_from is not None:
            frame=max(0,self.reverse_from-int(max(0,now-self.reverse_start)*spec["fps"]*2))
            delay=max(1/30,1/(spec["fps"]*2))
        elif self.clip=="sit" and self.hold_until is not None and elapsed>=1.25:
            frame=25
            _,_,delay=self.posture.seated(now,self.sit_view,CLIPS,self.rng,
                                            quiet=bool(blocked or study or d["quiet"]))
        else:
            if key in ("idle","sleep"):
                elapsed%=spec["len"]
            frame=min(spec["n"]-1,int(elapsed*spec["fps"]))
            if self.clip=="undo":
                frame=spec["n"]-1-frame
            delay=(math.floor(elapsed*spec["fps"])+1)/spec["fps"]-elapsed
        # Detail sprite selection is separate from the main activity state.
        # Return base keys for backward compatible accounting and controls.
        if self.reverse_from is not None:
            detail=self.posture.retreat(now,CLIPS)
            if detail:delay=detail[2]
        elif self.clip=="sleep":
            detail=self.posture.sleeping(now,self.start,CLIPS,self.rng)
            if detail:
                delay=detail[2]
                if detail[0]=="sleep":frame=detail[1]
        if key=="walk" and self.chase_end:
            # Invert the authored displacement curve. Frames 20..116 span
            # three complete constant-speed strides between the two ramps.
            curve=spec["x"]
            progress=self.chase_distance
            if progress>=curve[116]:
                progress=curve[20]+(progress-curve[20])%(curve[116]-curve[20])
            frame=max(0,bisect_right(curve,progress)-1)
            delay=1/spec["fps"]
        self.last_frame=frame
        if key in TRAVEL and not self.chase_end:
            if key!="walk" and self.travel_scale is None:
                if (room[int(self.direction>0)]<spec["x"][-1]+2 and
                        room[int(self.direction>0)]<room[int(self.direction<0)]):
                    self.direction*=-1
                self.travel_scale=min(1.,max(0.,room[int(self.direction>0)]-2)/max(1.,spec["x"][-1]))
            fraction=max(0.,min(1.,elapsed*spec["fps"]-frame))
            x=(spec["x"][frame]+(spec["x"][min(frame+1,spec["n"]-1)]-spec["x"][frame])*fraction)*(1 if key=="walk" else self.travel_scale)
            if d.get("smooth_motion",True):delay=min(delay,1/60)
            else:x=spec["x"][frame]*(1 if key=="walk" else self.travel_scale)
            dx=self.direction*(x-self.previous_x)
            self.previous_x=x
        if self.chase_end and d.get("smooth_motion",True):delay=min(delay,1/60)
        return key,frame,dx,dy,max(.001,delay)
