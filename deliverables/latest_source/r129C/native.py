from pathlib import Path
import tempfile,subprocess,struct,json,re,hashlib
import numpy as np
from scipy.spatial.transform import Rotation
S=Path(__file__).resolve().parent
D=S.parents[1];R=D.parent
def reg(p):return next((p/'Game').rglob('AC8J35Registration_P.utoc'))
def run(*a):subprocess.run([R/'tools/retoc-v0.1.5/retoc.exe',*a],check=True)
def hashes(p):return {x.name:hashlib.sha256(x.read_bytes()).digest() for x in (p/'chunks').iterdir()}
def patch(folder):
 changes=[]
 def change(b,i,fmt,old,new,label):
  assert struct.pack('<'+fmt,*old)==b[i:i+struct.calcsize('<'+fmt)],(label,i,old,struct.unpack_from('<'+fmt,b,i))
  struct.pack_into('<'+fmt,b,i,*new)
  changes.append([label,i,old,new])
 p=folder/'chunks/1730bce86b8b32e500000001'
 b=bytearray(p.read_bytes())
 assert len(b)==32089 and b[398:401]==bytes([114,116,115])
 for n,val,at in re.findall(r'(MaxHealth|GraphDefense|SpeedRot[1-9]|Drift(?:Pitch|Yaw|Roll)Rate_PSM) = (.*?) @(\d+)',(S/'offsets.txt').read_text()):
  i=int(at)-881+368
  if n.startswith('SpeedRot'):
   values=list(map(float,val.strip('()').split(',')))
   change(b,i,'3d',values,[round(x*1.12,5) for x in values],n)
  elif n.startswith('Drift'):
   change(b,i,'f',[float(val)],[float(val)*1.2],n)
  else:change(b,i,'i',[int(val)],[round(int(val)*.85)],n)
 assert len(changes)==31*14
 p.write_bytes(b)
 p=folder/'chunks/90f16f43593eee5900000001'
 b=bytearray(p.read_bytes())
 m={}
 for i,r in enumerate(json.loads((S/'suspension.json').read_text())['bones']):
  t=np.eye(4);t[:3,:3]=Rotation.from_quat(r['rotation_xyzw']).as_matrix()@np.diag(r['scale_xyz']);t[:3,3]=r['translation_xyz']
  m[i]=m.get(r['parent_index'],np.eye(4))@t;m[r['name']]=m[i]
 for name,old,z in [('F_Suspension_05',[.00003948,45.6963483,-68.7893267],6.3),('L_Suspension_01',[22.59848143,134.33044813,44.05444725],8.4),('R_Suspension_01',[-22.60877664,-134.32126099,-44.05565908],8.4),('F_Suspension_02',[.00003421,53.4985299,-87.3861141],6.3)]:
  v=struct.pack('<3d',*old);assert b.count(v)==1
  mat=m['BN_'+name][:3,:3]
  new=old+np.linalg.solve(mat,[0,0,z])
  assert np.allclose(mat@(new-old),[0,0,z])
  change(b,b.index(v),'3d',old,new.tolist(),name)
 p.write_bytes(b)
 (D/'archive/r129B/native.json').write_text(json.dumps(changes,indent=1))
with tempfile.TemporaryDirectory(dir=R/'cache') as w:
 src=Path(w)/'old';check=Path(w)/'new'
 run('unpack-raw',reg(D/'archive/r128F2/source'),src)
 before=hashes(src);patch(src)
 run('pack-raw',src,reg(S));run('verify',reg(S));run('unpack-raw',reg(S),check)
 after=hashes(check)
 assert after==hashes(src) and before.keys()==after.keys() and len(after)==123
 assert {k[:6] for k in after if before[k]!=after[k]}=={'1730bc','90f16f'}
 print('PASS 123 chunks, two changed')
