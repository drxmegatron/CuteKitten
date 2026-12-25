"""Development-only glTF skeletal sampling; original Vuena CC0 motion, no mesh."""
import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path,default=root/'vuena_cat.glb')
parser.add_argument('--output',type=Path,default=root/'rig_curves.json')
parser.add_argument('--full-output',type=Path,default=None,help='Optional full sampled world-coordinate joint tracks')
args=parser.parse_args()
b=args.source.read_bytes(); n=struct.unpack_from('<I',b,12)[0]; g=json.loads(b[20:20+n]); start=20+n+8
def accessor(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]; k={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
 assert a['componentType']==5126 and v.get('byteStride',k*4)==k*4 and 'sparse' not in a
 return np.frombuffer(b,'<f4',a['count']*k,start+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k).astype(float)
nodes=g['nodes']; bone_ids=g['skins'][0]['joints'];names=[nodes[i]['name'] for i in bone_ids]
parent={c:i for i,node in enumerate(nodes) for c in node.get('children',[])}
def rest(i):
 n=nodes[i];return {k:np.array(n.get(k,d),dtype=float) for k,d in [('translation',[0,0,0]),('rotation',[0,0,0,1]),('scale',[1,1,1])]}
def sample(an, times):
 vals={i:{k:np.tile(v,(len(times),1)) for k,v in rest(i).items()} for i in bone_ids}
 for c in an['channels']:
  i=c['target']['node'];key=c['target']['path'];s=an['samplers'][c['sampler']];ts=accessor(s['input']).ravel();vs=accessor(s['output']);interp=s.get('interpolation','LINEAR');assert interp in ('LINEAR','STEP')
  tt=np.clip(times,ts[0],ts[-1])
  if interp=='STEP' or len(ts)==1:
   vals[i][key]=vs[np.maximum(0,np.searchsorted(ts,tt,side='right')-1)];continue
  vals[i][key]=Slerp(ts,Rotation.from_quat(vs))(tt).as_quat() if key=='rotation' else np.stack([np.interp(tt,ts,vs[:,j]) for j in range(vs.shape[1])],axis=1)
 return vals
def fk(vals):
 out={}
 for i in bone_ids:
  d=vals[i];m=np.repeat(np.eye(4)[None,:,:],len(d['translation']),axis=0)
  m[:,:3,:3]=Rotation.from_quat(d['rotation']).as_matrix()*d['scale'][:,None,:]
  m[:,:3,3]=d['translation'];out[i]=out[parent[i]]@m if parent.get(i) in out else m
 return out
def points(world):
 pts={nodes[i]['name']:m[:,:3,3] for i,m in world.items()}
 # lower bones have no terminal paw node: infer endpoint by extending their
 # local +Y rest-bone axis by matching parent segment length (0.071 m).
 for i in (6,8,13,15):
  m=world[i]; pts[nodes[i]['name'].replace('LowerLeg','Paw')]=m[:,:3,3]+m[:,:3,:3]@np.array([0,.071,0])
 return pts
out={'source':'Vuena cat CC0','sha256':hashlib.sha256(b).hexdigest(),'bones':names,'fps':30,'clips':{}}
base=points(fk({i:{k:v[None,:] for k,v in rest(i).items()} for i in bone_ids}));out['rest']={k:v[0].round(6).tolist() for k,v in base.items()}
for an in g['animations']:
 duration=max(accessor(s['input'])[-1,0] for s in an['samplers']);times=np.linspace(0,duration,round(duration*30)+1);vals=sample(an,times);world=fk(vals);pts=points(world)
 assert all(np.isfinite(v).all() for v in pts.values())
 positions={k:v.round(6).tolist() for k,v in pts.items()}
 out['clips'][an['name']]={'duration':float(duration),'times':times.round(6).tolist(),'positions':positions}
 if an['name'] in ['walk','run','jump','idle_alt','sit','sleep','eat']:
  print(an['name'],round(duration,3),len(times),'hip y',pts['Hips'][:,1].min().round(3),pts['Hips'][:,1].max().round(3),'paw ranges',[(k,np.ptp(v[:,[2,1]],axis=0).round(3).tolist()) for k,v in pts.items() if 'Paw' in k])
if args.full_output:args.full_output.write_text(json.dumps(out,separators=(',',':')))
curves={'source':'Vuena Cute Pets & Wildlife CC0; projected skeletal motion only','source_sha256':out['sha256'],'clips':{}}
for name in ('idle_alt','walk','run'):
 c=out['clips'][name];p={k:np.array(v) for k,v in c['positions'].items()};o={}
 def norm(v):
  v=np.asarray(v);v=v-(v.min(axis=0)+v.max(axis=0))/2
  m=np.max(np.abs(v),axis=0);return np.divide(v,m,out=np.zeros_like(v),where=m>1e-5).round(4).tolist()
 for lr in 'LR':
  for part in ('Front','Back'):
   upper=p[part+'UpperLeg_'+lr];lower=p[part+'LowerLeg_'+lr];paw=p[part+'Paw_'+lr]
   o[part+lr]={'paw':norm(paw[:,[2,1]]),'knee':norm((lower-upper)[:,[2,1]]),'wrist':norm((paw-lower)[:,[2,1]])}
 o['spine']=norm((p['Spine']-p['Hips'])[:,1])
 tail1=p['Tail_1']-p['Hips'];tail2=p['Tail_2']-p['Tail_1']
 o['tailBase']=norm(tail1[:,0]);o['tailTip']=norm(tail2[:,0]);o['tailLift']=norm(tail2[:,1])
 curves['clips'][name]=o
args.output.write_text(json.dumps(curves,separators=(',',':'))+'\n')
print(len(names),'bones',len(out['clips']),'clips',sum(len(c['times']) for c in out['clips'].values()),'sampled poses')
