"""Fast, dependency-free palette-swapping for the original sprite library.

The optional data pack has the indexed pixels of existing sprites, not new
animation frames. All three colours share those same pixel indices. Tk reads
standard 8-bit PNG data with a palette inserted at load time; no per-pixel
Python recolouring is necessary in the realtime animation loop.
"""
from pathlib import Path
import base64,json,struct,zipfile,zlib

ROOT=Path(__file__).resolve().parent
PACK=ROOT/'coat_art.zip'
STYLES=("silver","purple","pink","blue")
LABELS={"silver":"Original silver-blue","purple":"Lavender purple","pink":"Rose pink","blue":"Sky blue"}
SIGNATURE=b'\x89PNG\r\n\x1a\n'

def chunk(tag,data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)

class CoatPack:
    def __init__(self,path=PACK):
        self.path=Path(path);self.zip=None;self.palettes={}
    def ensure(self):
        if self.zip is not None:return True
        z=zipfile.ZipFile(self.path)
        try:
            palettes=json.loads(z.read("palettes.json"))
            assert set(palettes)==set(STYLES)-{"silver"}
            for name,colors in palettes.items():
                if len(colors)!=768 or any(type(x)!=int or not 0<=x<=255 for x in colors):
                    raise ValueError("Invalid coat palette")
            self.palettes={k:chunk(b'PLTE',bytes(v))+chunk(b'tRNS',b'\xff'*255+b'\x00') for k,v in palettes.items()}
        except Exception:
            z.close();raise
        self.zip=z
        return True
    def png(self,relative,style):
        if style not in STYLES or style=="silver":raise ValueError("Use original PNG for silver")
        self.ensure()
        data=self.zip.read(str(relative).replace("\\","/"))
        if len(data)<45 or data[:8]!=SIGNATURE or data[12:16]!=b'IHDR' or data[24:29]!=b'\x08\x03\x00\x00\x00':
            raise ValueError("Invalid indexed coat frame")
        return data[:33]+self.palettes[style]+data[33:]
    def tk_data(self,relative,style):
        # Base64 is accepted by Tk's PNG PhotoImage loader; avoids binary
        # string/encoding behaviour differences across Tcl/Tk builds.
        return base64.b64encode(self.png(relative,style))
    def close(self):
        if self.zip is not None:self.zip.close();self.zip=None
        self.palettes={}
