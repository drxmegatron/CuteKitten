"""Offline pet state and optional, strictly loopback Ollama bridge."""
import json
import os
import re
import random
import urllib.request
from pathlib import Path

PET_NAME = "Cute Kitten"
MODEL = "llama3.2:3b"
DATA = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / "MiniMegatron"
DEFAULT = dict(name=PET_NAME, owner="friend", energy=85, fullness=80,
               affection=40, pets=0, meals=0, focus_sessions=0, notes=[],
               ai=False, quiet=False, roam=True, lifelike_motion=False, live_rig=False, live_expressions=True, topmost=True, tracking=True,
               ai_model=MODEL, focus_minutes=0, study_length=25, break_length=5, head_tracking=True, desktop_awareness=False, desktop_explore=True, intelligent_explore=True, icon_explore=False, edge_climb=False, explore_visits=[0]*9, explore_favorites=[0]*9, toy_auto=True, smooth_motion=True, gentle_throw=False, toy_hits=0, coat="silver", temperament=0, rest_zones=[0,0,0], active_hours=[0]*24)

def clamp(n):
    return max(0, min(100, n))

class PetState:
    def __init__(self, path=None):
        self.path = Path(path or DATA / "memory.json")
        self.data = dict(DEFAULT, notes=[], rest_zones=[0,0,0], active_hours=[0]*24, explore_visits=[0]*9, explore_favorites=[0]*9)
        self.load()
        if not 80 <= self.data["temperament"] <= 120:
            self.data["temperament"] = random.SystemRandom().randint(80, 120)

    def load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return
            for key, default in DEFAULT.items():
                value = raw.get(key, default)
                if type(value) is type(default):
                    self.data[key] = value
            # Preserve the same memory path and all existing progress when renaming.
            if self.data["name"] in ("Mini Megatron", "Ginger"):
                self.data["name"] = PET_NAME
            for key in ("energy", "fullness", "affection"):
                self.data[key] = clamp(self.data[key])
            for key in ("pets", "meals", "focus_sessions", "focus_minutes", "toy_hits"):
                self.data[key] = max(0, self.data[key])
            self.data["study_length"]=max(1,min(90,self.data["study_length"]))
            self.data["break_length"]=max(1,min(30,self.data["break_length"]))
            if not 80 <= self.data["temperament"] <= 120:self.data["temperament"]=0
            for key, size in (("rest_zones",3),("active_hours",24),("explore_visits",9),("explore_favorites",9)):
                values=self.data[key]
                self.data[key]=[min(1000,max(0,x)) for x in values] if len(values)==size and all(type(x) is int for x in values) else [0]*size
            if self.data["coat"] not in ("silver","purple","pink","blue"):self.data["coat"]="silver"
            if not valid_model(self.data["ai_model"]):self.data["ai_model"]=MODEL
            self.data["notes"] = [s[:240] for s in self.data["notes"]
                                  if isinstance(s, str)][:20]
        except (OSError, ValueError, UnicodeError):
            pass

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, self.path)

    @property
    def mood(self):
        d = self.data
        if d["energy"] < 25:
            return "sleepy"
        if d["fullness"] < 30:
            return "hungry"
        if d["affection"] >= 70:
            return "happy"
        return "curious"

    def action(self, action):
        d = self.data
        if action == "pet":
            d["pets"] += 1
            d["affection"] = clamp(d["affection"] + 4)
            return "Purrr... more cuddles, please!"
        if action == "feed":
            d["meals"] += 1
            d["fullness"] = clamp(d["fullness"] + 25)
            return "Mmm, tasty kitten treats!"
        if action == "play":
            d["energy"] = clamp(d["energy"] - 8)
            d["affection"] = clamp(d["affection"] + 8)
            return "Mrow! Play with me!"
        if action == "sleep":
            d["energy"] = clamp(d["energy"] + 18)
            return "Time for a little catnap..."
        return ""

    def minute(self, sleeping=False):
        d = self.data
        d["fullness"] = clamp(d["fullness"] - 1)
        d["energy"] = clamp(d["energy"] + (3 if sleeping else -1))

    def reply(self, message):
        d = self.data
        low = message.strip().lower()
        if low.startswith("remember "):
            note = message.strip()[9:].strip()[:240]
            if note:
                d["notes"] = (d["notes"] + [note])[-20:]
                return "Saved that in my local memory."
        if low in ("what do you remember?", "memory", "what do you remember"):
            return "I remember: " + "; ".join(d["notes"]) if d["notes"] else "No notes yet. Try 'remember I like microbiology'."
        if low.startswith("call me "):
            d["owner"] = message.strip()[8:].strip()[:40] or d["owner"]
            return "Got it, " + d["owner"] + "!"
        if low.rstrip("?") in ("what is your name", "what's your name", "who are you"):
            return f"I'm {PET_NAME}, your little desktop companion!"
        if low in ("thank you","thanks","love you","good kitten","good girl"):
            return "Purr... I'm happy to be here with you, "+d["owner"]+"!"
        if low in ("what can you do","help","what can you do?"):
            return "Try 'ball', 'toy off', 'play then groom then sit', 'surprise me', 'study 25', 'break', 'status', or 'remember ...'."
        if low in ("status","stats","how is your energy"):
            return f"{self.mood.title()} • energy {d['energy']}%, food {d['fullness']}%, affection {d['affection']}%. Focus: {d['focus_minutes']} min."
        if any(x in low for x in ("study", "exam", "microbiology")):
            return "One topic at a time, bro. I will keep you company. Right-click me to start a 25-minute focus session."
        if low in ("hi", "hello", "hey", "bro"):
            return "Hey, " + d["owner"] + "! Meow! I missed you."
        if "how are you" in low or "mood" in low:
            return "Feeling " + self.mood + " today."
        return "I'm here with you, " + d["owner"] + ". My offline replies are simple; optional Local AI can help with open-ended questions."

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirect blocked")

def valid_model(name):
    return isinstance(name,str) and bool(re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}(?:/[A-Za-z0-9_.:-]{1,100})?",name))

def local_ai(message, owner, notes, history=(), model=MODEL, plan=False):
    """No proxy, cloud URL, external redirect or automatic download."""
    if not valid_model(model):raise ValueError("Invalid local model name")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    base = "http://127.0.0.1:11434"
    with opener.open(base + "/api/tags", timeout=5) as response:
        tags = json.loads(response.read(2_000_000))
    if model not in {m.get("name") for m in tags.get("models", [])}:
        raise RuntimeError("Local model not found. Run ollama pull " + model)
    messages = [{"role":"system","content":
                 f"You are {PET_NAME}, a playful and affectionate silver-blue kitten with a tiny gold bell desktop companion. "
                 "Keep answers brief, honest and supportive. You cannot see the screen, run apps or browse. "
                 "Owner: " + owner + ". User-supplied memory notes: " + json.dumps(notes, ensure_ascii=False)}]
    if plan:
        messages[0]["content"] += (" Return only a JSON array of 1–4 different actions from walk, run, jump, play, stretch, groom, yawn, sit, sleep. Sleep must be last. No other text. Use the provided energy and roaming values. Do not claim to generate new animations.")
    else:
        messages += list(history)[-8:]
    messages.append({"role":"user","content":message})
    body = json.dumps({"model":model,"messages":messages,"stream":False,
                       "keep_alive":"0s","options":{"num_ctx":2048,"num_predict":160}}).encode()
    req = urllib.request.Request(base + "/api/chat", data=body,
                                 headers={"Content-Type":"application/json"}, method="POST")
    with opener.open(req, timeout=120) as response:
        result = json.loads(response.read(2_000_000))
    return result["message"]["content"].strip() or "My local model returned an empty reply."
