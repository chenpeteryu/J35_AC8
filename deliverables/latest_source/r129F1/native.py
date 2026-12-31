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
 p=folder/'chunks/90f16f43593eee5900000001'
 b=bytearray(p.read_bytes())
 m={}
 for i,r in enumerate(json.loads((S/'suspension.json').read_text())['bones']):
  t=np.eye(4);t[:3,:3]=Rotation.from_quat(r['rotation_xyzw']).as_matrix()@np.diag(r['scale_xyz']);t[:3,3]=r['translation_xyz']
  m[i]=m.get(r['parent_index'],np.eye(4))@t;m[r['name']]=m[i]
 for name,old,z in [('F_Suspension_05', [3.841789933637523e-05, 39.43085998440673, -68.13079735473119], 2.6), ('L_Suspension_01', [23.272266745135052, 125.9585870597127, 43.92041747597832], 2.2), ('R_Suspension_01', [-23.282562312663526, -125.94939999345297, -43.92162649733447], 2.2), ('F_Suspension_02', [3.314789933637523e-05, 47.233041584406735, -86.72758475473118], 2.6)]:
  v=struct.pack('<3d',*old);assert b.count(v)==1
  mat=m['BN_'+name][:3,:3]
  new=old+np.linalg.solve(mat,[0,0,z])
  assert np.allclose(mat@(new-old),[0,0,z])
  change(b,b.index(v),'3d',old,new.tolist(),name)
 p.write_bytes(b)
 (D/'archive/r129F1/native.json').write_text(json.dumps(changes,indent=1))
with tempfile.TemporaryDirectory(dir=R/'cache') as w:
 src=Path(w)/'old';check=Path(w)/'new'
 run('unpack-raw',reg(D/'archive/r129C/source'),src)
 before=hashes(src);patch(src)
 run('pack-raw',src,reg(S));run('verify',reg(S));run('unpack-raw',reg(S),check)
 after=hashes(check)
 assert after==hashes(src) and before.keys()==after.keys() and len(after)==123
 assert {k[:6] for k in after if before[k]!=after[k]}=={'90f16f'}
 print('PASS 123 chunks, one changed')
