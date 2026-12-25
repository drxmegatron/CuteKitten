"""Inspect CC0 Vuena joint keys; reduce to normalized head/ear motion curves."""
import json,struct,numpy as np
from scipy.spatial.transform import Rotation
from pathlib import Path
root=Path(__file__).resolve().parent
b=(root/'vuena_cat.glb').read_bytes(); end=20+struct.unpack_from('<I',b,12)[0]; a=json.loads(b[20:end])
def read(i):
 ac=a['accessors'][i];v=a['bufferViews'][ac['bufferView']]
 return np.frombuffer(b,dtype='<f',count=ac['count']*{'VEC3':3,'VEC4':4,'SCALAR':1}[ac['type']],offset=end+8+ac.get('byteOffset',0)+v.get('byteOffset',0)).reshape(ac['count'],-1)
out={}
for name,node,tag in [('idle_alt',2,'ear_l'),('idle_alt',3,'ear_r'),('idle_alt',4,'head_idle'),('sit',4,'head_sit'),('sleep',10,'sleep_breath'),('sleep',3,'sleep_ear')]:
 an=next(i for i in a['animations'] if i['name']==name)
 c=next(i for i in an['channels'] if i['target']=={'node':node,'path':'rotation'})
 s=an['samplers'][c['sampler']];t=read(s['input']).ravel();q=Rotation.from_quat(read(s['output'])); rv=(q[0].inv()*q).as_rotvec()
 axis=np.argmax(np.ptp(rv,axis=0));v=rv[:,axis]
 # Scale angles down to the 2D head's proportions rather than using model mesh.
 out[tag]=np.interp(np.linspace(t[0],t[-1],61),t,v).round(5).tolist()
 print(tag,'range degrees',np.rad2deg(v.min()).round(2),np.rad2deg(v.max()).round(2))
(root/'vuena_motion.json').write_text(json.dumps(out,indent=1))
