import io
import json
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock,patch

from controls import Controls, ACTIONS, GROUPS, MANUAL, MODES
from developer_preview import PreviewState
from live_rig import decode_frame, read_reply, next_delay, Tile
from motion import Motion
from pet import Pet
from stability import Watch, Stability


class Transport(unittest.TestCase):
    def test_two_binary_packets(self):
        body=b"\r\n"*40
        packet=b'{"bytes":80}\n'+body
        stream=io.BytesIO(packet*2)
        for _ in range(2):
            self.assertEqual(read_reply(stream,True)["png"],body)
        self.assertFalse(stream.read())

    def test_malformed(self):
        for packet in [b'{"bytes":-1}\n',b'{"bytes":5000000}\n',b'{"bytes":80}\nabc',
                       b'{}',b'{"bytes":true}\n',b'x'*4097]:
            with self.assertRaises(ValueError):
                read_reply(io.BytesIO(packet),True)

    def test_tile_bounds(self):
        png=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"+struct.pack(">II",20,30)+bytes(20)
        for xy in [[-1,0],[290,0],[0,220],[True,4]]:
            with self.assertRaises(ValueError):
                decode_frame(dict(png=png,offset=xy))
        self.assertEqual(decode_frame(dict(png=png,offset=[0,0])),Tile(png,0,0,20))

    def test_schedule(self):
        p=SimpleNamespace(active=SimpleNamespace(started=10),pending=({"t":1/30},10))
        self.assertAlmostEqual(next_delay(p,10),1/30)
        self.assertEqual(next_delay(p,11),.005)

    def test_mirror_mask_cleared_every_frame(self):
        p=MagicMock()
        for i in range(3):
            Pet.display_body_frame(p,i,Tile(b"data",4,6,19),-1)
        self.assertEqual(p.body_buffer.blank.call_count,3)
        self.assertEqual(p.mirror_buffer.blank.call_count,3)


class ReleaseChecks(unittest.TestCase):
    def test_idle_gaze_cache(self):
        from motion import CLIPS
        self.assertEqual(Pet.eye_image.cache_info().maxsize,CLIPS["idle"]["n"])

    def test_unresponsive_and_growth_warning(self):
        watch=Watch()
        self.assertFalse(watch.checks(0,"daily","idle",90))
        self.assertEqual(set(watch.checks(35,"daily","idle",160)),
                         {"memory_growth","unchanged_animation"})
        self.assertFalse(watch.checks(36,"daily","walk",90))

    def test_worker_detection_and_reaping(self):
        watch=Watch()
        p=MagicMock()
        p.poll.return_value=None
        watch.observe(0,p)
        self.assertIn("worker_still_running",watch.checks(8,"daily",0,None))
        p.poll.return_value=1
        self.assertFalse(watch.checks(9,"daily",1,None))
        self.assertFalse(watch.children)

    def test_no_exception_payload(self):
        p=SimpleNamespace(log=io.StringIO(),started=0,exceptions=0,phase="daily")
        p.record=lambda *a,**kw:Stability.record(p,*a,**kw)
        Stability.callback_error(p,ValueError,ValueError("private text"),None)
        self.assertNotIn("private",p.log.getvalue())
        self.assertEqual(json.loads(p.log.getvalue())["exceptions"],1)

    def test_panel_callbacks(self):
        p=MagicMock()
        p.motion=Motion(0)
        p.focus_end=p.break_end=None
        p.state=PreviewState()
        p.command.return_value="ready"
        p.problem=""
        callbacks={}
        def button(*args,**kw):
            callbacks[kw["text"]]=kw["command"]
            return MagicMock()
        with patch("controls.tk.Frame"),patch("controls.tk.Label"),patch("controls.ttk.Button",side_effect=button),patch("controls.subprocess.Popen") as launch,patch("controls.shutil.which",return_value="node"):
            ui=Controls(p,MagicMock())
            for name in (*ACTIONS,*MODES,*GROUPS,*MANUAL,"Exit Cute Kitten","Developer Testing Mode"):
                self.assertIn(name,callbacks)
            for name,cb in callbacks.items():
                cb()
                if name in GROUPS:
                    self.assertEqual(ui.page,name)
            self.assertTrue(p.close.called and p.open_chat.called)
            launch.assert_called_once()
            self.assertEqual(p.set_coat.call_count,4)
            commands={c.args[0] for c in p.command.call_args_list}
            self.assertTrue(set(x.lower() for x in MANUAL)<=commands)
            with patch("controls.shutil.which",return_value=None):
                callbacks["Live demo"]()
                self.assertIn("Setup_Live_Rig",ui.notice)
