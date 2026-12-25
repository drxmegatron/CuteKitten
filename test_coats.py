import tempfile,unittest,zipfile,struct,zlib,random
from pathlib import Path
from unittest.mock import patch
from coats import CoatPack,STYLES,ROOT
from brain import PetState
from motion import ART
from head_bridge import HEAD_ART
import test_controls

class CoatDataTests(unittest.TestCase):
    def test_coverage_and_crc(self):
        p=CoatPack();p.ensure()
        try:
            expected={x.relative_to(ROOT).as_posix() for base in (ART,HEAD_ART) for x in base.rglob('*.png')}
            self.assertEqual(set(p.zip.namelist())-{'palettes.json'},expected)
            self.assertIsNone(p.zip.testzip())
        finally:p.close()
    def test_png_palette_and_geometry(self):
        p=CoatPack();p.ensure()
        rng=random.Random(73)
        try:
            names=[n for n in p.zip.namelist() if n.endswith('.png')]
            for name in rng.sample(names,150):
                src=(ROOT/name).read_bytes()
                streams=[p.png(name,k) for k in STYLES if k!='silver']
                self.assertEqual(len(set(streams)),3)
                for b in streams:
                    self.assertEqual(b[16:24],src[16:24])
                    pos=8;chunks={}
                    while pos<len(b):
                        n=struct.unpack('>I',b[pos:pos+4])[0];tag=b[pos+4:pos+8];data=b[pos+8:pos+8+n]
                        self.assertEqual(struct.unpack('>I',b[pos+8+n:pos+12+n])[0],zlib.crc32(tag+data)&0xffffffff)
                        chunks[tag]=data;pos+=n+12
                    self.assertEqual(len(chunks[b'PLTE']),768)
                    self.assertEqual(chunks[b'tRNS'],b'\xff'*255+b'\0')
                self.assertEqual(streams[0][33+780+268:],streams[1][33+780+268:])
        finally:p.close()
    def test_memory_coat_validation(self):
        with tempfile.TemporaryDirectory() as f:
            file=Path(f)/'memory.json';file.write_text('{"coat":"magenta","notes":["old"]}')
            p=PetState(file);self.assertEqual(p.data["coat"],"silver")
            p.data["coat"]="pink";p.save()
            self.assertEqual(PetState(file).data["coat"],"pink")
            self.assertEqual(PetState(file).data["notes"],["old"])
class CoatControlTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def test_commands_and_cache(self):
        p=self.obj
        for text,style in [('color purple','purple'),('change colour to pink','pink'),('blue','blue'),('color silver','silver')]:
            clip=p.motion.clip
            self.assertIn("Coat:",p.command(text));self.assertEqual(p.state.data["coat"],style)
            self.assertEqual(p.motion.clip,clip);self.assertIsNone(p.last_stamp)
            self.assertEqual(PetState(p.state.path).data["coat"],style)
    def test_render_body_and_eyes(self):
        p=self.obj;p.command("color purple")
        p.image("idle",0,1);p.eye_image("head643","0_0",1,0,1)
        im=p.root # check Tk mocked call format
        from pet import tk
        self.assertEqual(tk.PhotoImage.call_args.kwargs["format"],"png")
        self.assertTrue(tk.PhotoImage.call_args.kwargs["data"])
        p.command("silver");p.image("idle",0,1)
        self.assertIn("file",tk.PhotoImage.call_args.kwargs)
    def test_missing_pack_does_not_break_original(self):
        p=self.obj
        with patch.object(p.coats,"ensure",side_effect=FileNotFoundError):
            self.assertIn("unavailable",p.command("purple"))
            self.assertEqual(p.state.data["coat"],"silver")
if __name__=='__main__':unittest.main()
