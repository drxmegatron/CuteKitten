import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from brain import PetState
from pet import Pet
import tkinter as tk
import time

class ControlChecks(unittest.TestCase):
    def stub(self, key, **kwargs):
        m=patch(key,**kwargs)
        self.addCleanup(m.stop)
        return m.start()

    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state=PetState(Path(folder.name)/"memory.json")
        self.stub("pet.PetState",return_value=self.state)
        self.stub("pet.tk.PhotoImage")
        self.stub("pet.tk.Canvas").return_value.bbox.return_value=(0,0,100,36)
        self.root=MagicMock()
        self.root.winfo_screenwidth.return_value=1600
        self.root.winfo_screenheight.return_value=900
        self.root.winfo_pointerxy.return_value=(0,0)
        self.obj=Pet(self.root)
        self.addCleanup(self.obj.close)

    def test_display_name(self):
        self.root.title.assert_called_with("Cute Kitten")
        p=self.obj
        p.entry=MagicMock()
        p.entry.get.return_value="what is your name?"
        with patch.object(p,"add_chat") as chat:
            p.send()
        chat.assert_any_call("Cute Kitten", "I'm Cute Kitten, your little desktop companion!")

    def test_open_chat_keeps_walking(self):
        p=self.obj
        p.panel=p.status=MagicMock()
        x=p.x
        t=p.motion.start
        with patch("pet.time.monotonic",return_value=t+2.1):
            p.tick()
        with patch("pet.time.monotonic",return_value=t+3.1):
            p.tick()
        self.assertEqual(p.last_stamp[0],"walk")
        self.assertLess(p.x,x-25)

    def test_command_precedes_ai(self):
        p=self.obj
        p.entry=MagicMock()
        p.ai_busy=True
        p.state.data["ai"]=True
        for cmd,clip in [('please walk!',"walk"),('/feed','feed'),('play','play'),('stretch','stretch'),('pet','pet'),('sleep','bed'),('wake up','undo')]:
            p.entry.get.return_value=cmd
            p.send()
            self.assertEqual(p.motion.clip,clip)
        self.assertIsNone(p.command("remember walk to class"))

    def test_recover(self):
        p=self.obj
        p.state.data.update(quiet=True,roam=False,notes=["hello"])
        p.focus()
        p.command("resume")
        self.assertIsNone(p.focus_end)
        self.assertFalse(p.blocked())
        self.assertEqual(p.motion.clip,"walk")
        saved=PetState(p.state.path)
        self.assertTrue(saved.data["roam"])
        self.assertEqual(saved.data["notes"],["hello"])

    def test_explicit_walk_even_without_roaming(self):
        p=self.obj
        p.state.data.update(quiet=True,roam=False)
        p.command("walk")
        p.tick()
        self.assertEqual(p.last_stamp[0],"walk")
        self.assertTrue(p.state.data["quiet"])
        self.assertFalse(p.state.data["roam"])

    def test_callback_recovery(self):
        p=self.obj
        with patch.object(p,'callback_error') as report, patch.object(p,'step',side_effect=ValueError('test')):
            p.tick()
            report.assert_called_once()
            self.root.after.assert_called_with(100,p.tick)
        p.tick()
        self.assertEqual(p.failures,0)

    def test_forgotten_release(self):
        p=self.obj
        p.press(SimpleNamespace(x_root=0,y_root=0))
        p.drag_at-=5
        p.tick()
        self.assertIsNone(p.drag)

    def test_menu_callback_survives_popup(self):
        p=self.obj
        menu=self.stub("pet.tk.Menu").return_value
        p.menu(SimpleNamespace(x_root=1,y_root=1))
        menu.destroy.assert_not_called()
        cmds={call.kwargs['label']:call.kwargs['command'] for call in menu.add_command.call_args_list}
        cmds['Feed']()
        self.assertEqual(p.motion.clip,'feed')
        cmds['Take a walk']()
        self.assertEqual(p.motion.clip,'walk')

    def test_control_buttons(self):
        p=self.obj
        for key in ('Toplevel','Frame','Label'):
            self.stub('pet.tk.'+key)
        b=self.stub('pet.ttk.Button')
        p.show_controls()
        controls={call.kwargs["text"]:call.kwargs["command"] for call in b.call_args_list}
        for name in ("Play","Feed","Stretch","Walk"):
            controls[name]()
            self.assertEqual(p.motion.clip,name.lower())
        controls["Resume roaming"]()
        self.assertEqual(p.motion.clip,'walk')

    def test_offline_commands(self):
        p=self.obj
        for command,clip in [("run","run"),("jump","jump"),("sit down","sit"),("groom","groom"),("yawn","yawn")]:
            p.motion.enter("idle",0)
            self.assertIsNotNone(p.command(command))
            self.assertEqual(p.motion.clip,clip)
        self.assertFalse(p.state.data["ai"])

    def test_front_and_three_commands(self):
        p=self.obj
        for text,view in [("face me","sit_front"),("sit three","sit_three"),("sit side","sit")]:
            p.motion.enter("idle",0)
            self.assertIsNotNone(p.command(text))
            self.assertEqual(p.motion.sit_view,view)
        self.assertIsNone(p.command("roll over"))

    def test_gaze_study_suppression(self):
        p=self.obj
        with patch("pet.patch_info",return_value=(190,100,20,20)):
            p.update_gaze(1,"idle",12,1)
            self.assertIsNotNone(p.last_eye_stamp)
        p.focus_end=100
        p.update_gaze(2,"idle",12,1)
        self.assertIsNone(p.last_eye_stamp)
        self.assertIsNone(p.eye_photo)

    def test_real_timer(self):
        # Real Tcl scheduler, simulated drawing surface. No display required.
        p=self.obj
        tcl=tk.Tcl()
        self.root.after=tcl.after
        self.root.after_cancel=tcl.after_cancel
        p.timer=None
        p.motion.start=time.monotonic()
        p.motion.next_walk=p.motion.start+2
        x=p.x
        p.prompt()
        try:
            tcl.after(2800,lambda:tcl.setvar("end_test",1))
            tcl.eval("vwait end_test")
            self.assertLess(p.x,x-15)
            p.command("feed")
            tcl.after(160,lambda:tcl.setvar("end_test",2))
            tcl.eval("vwait end_test")
            self.assertEqual(p.last_stamp[0],"feed")
            self.assertGreater(p.last_stamp[1],0)
            self.assertEqual(p.failures,0)
        finally:
            if p.timer:
                tcl.after_cancel(p.timer)
                p.timer=None

if __name__=="__main__":
    unittest.main()
