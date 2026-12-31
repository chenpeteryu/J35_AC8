"""Private control rig for F43R. No game writes."""
import sys,subprocess,struct,re,json,shutil,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
S=Path(__file__).resolve().parent
R=S.parents[2]
sys.path.insert(0,str(S/'inputs'))
from mesh_reference_pose import pose_offset
import tempfile
W=Path(tempfile.mkdtemp(prefix='F43Rig_',dir=R/'cache'))
print(W)
W.mkdir(exist_ok=True)
U=W/'output';U.mkdir(exist_ok=True)
T=R/'tools/retoc-v0.1.5/retoc.exe'
def run(*cmd):subprocess.run([T,*cmd],check=True)
def stage(old):
 return old.replace('/PP0021_su57/','/J350001_j35/')
def key(path):
 return '/Game/'+path.as_posix().split('Live/Content/')[1].split('.')[0]
D=W/'private'
D.mkdir(exist_ok=True)
shutil.copyfile(R/'ac8_reference/scriptobjects.bin',D/'scriptobjects.bin')
bones=json.loads((S/'inputs/donor_reference_poses.json').read_text())['S_PP0021_su57']['bones']
names=[b['name'] for b in bones]
rig={}
for name,ax,piv in re.findall(r'"(BN_[^"]+)", \{([^}]+)\}, \{([^}]+)\}',next((S/'Game').rglob('hinge_geometry.lua')).read_text()):
 i=names.index(name)
 assert bones[i]['parent_index']==0 and all(b['parent_index']!=i for b in bones)
 axis=np.fromstring(ax,sep=',')
 rig[i]=(axis/np.linalg.norm(axis),np.fromstring(piv,sep=','))
assert len(rig)==8
def poses(b):
 k=pose_offset(b,bones)
 for i,(axis,piv) in rig.items():
  before=struct.unpack_from('<10d',b,k+80*i)
  assert np.allclose(before[4:7],bones[i]['translation_xyz'],atol=0.001)
  struct.pack_into('<3d',b,k+80*i+32,*piv)
def tracks(b):
 n,fmt,size,nt,ns,strip,valid=struct.unpack_from('<7i',b,len(b)-32)
 assert (n,fmt,nt,ns,valid)==(101,0,336,0,1)
 start=b.index(b'AnimCompress_BitwiseCompressOnly')-4-size
 rows=[]
 for i,(axis,piv) in rig.items():
  t,ntk,r,nrk=struct.unpack_from('<4i',b,start-nt*4+16*i)
  assert ntk in (1,101) and nrk==101 and t+ntk*12<=r
  orig=Rotation.from_quat(np.frombuffer(b,'<f4',404,start+r).reshape(101,4).copy())
  ref=Rotation.from_quat(bones[i]['rotation_xyzw'])
  delta=(orig*ref.inv()).as_rotvec()
  assert np.linalg.norm(delta[50])<0.001
  angles=np.linalg.norm(delta,axis=1)*np.where(delta@axis<0,-1,1)
  angles[50]=0
  out=(Rotation.from_rotvec(angles[:,None]*axis)*ref).as_quat()
  out[(out*orig.as_quat()).sum(axis=1)<0]*=-1
  b[start+r:start+r+1616]=out.astype('<f4').tobytes()
  for j in range(ntk):struct.pack_into('<3f',b,start+t+12*j,*piv)
  after=Rotation.from_quat(np.frombuffer(b,'<f4',404,start+r).reshape(101,4).copy())*ref.inv()
  trans=np.frombuffer(b,'<f4',ntk*3,start+t).reshape(ntk,3)
  assert np.max(np.abs(trans-piv))<0.0001
  error=max(np.linalg.norm(after.apply(axis*100)-axis*100,axis=1))
  assert error<0.0001 and np.max(np.abs(after.magnitude()-abs(angles)))<1e-5
  rows.append([names[i],ntk,min(np.degrees(angles)),max(np.degrees(angles)),error])
  print(rows[-1])
 (W/'tracks.json').write_text(json.dumps(rows,indent=2))
paths={}
for folder,stem in [('ac8_reference','S_PP0021_su57'),('cache/hinge_donor','A_PP0021_su57'),('cache/hinge_donor','A_PP0021_su57_Flap_Ad'),('cache/f24check','ABP_PlayerPlane_PP0021_su57_Body')]:
 src=next((S/'inputs').rglob(stem+'.uasset'))
 path=key(src)
 paths[path.encode()]=stage(path).encode()
 dest=D/'Live/Content'/(stage(path)[6:]+'.uasset')
 dest.parent.mkdir(parents=True,exist_ok=True)
 header=src.read_bytes()
 assert path.encode() in header
 dest.write_bytes(header.replace(b'/PP0021_su57/',b'/J350001_j35/'))
 b=bytearray(src.with_suffix('.uexp').read_bytes())
 if stem.startswith('S_'):poses(b)
 if stem=='A_PP0021_su57':tracks(b)
 dest.with_suffix('.uexp').write_bytes(b)
run('to-zen','--version','UE5_4',D,U/'J35Flight_P.utoc')
run('unpack-raw',U/'J35Flight_P.utoc',W/'donors')
def catalog(folder):
 return {k:key(Path(v)) for k,v in json.loads((folder/'manifest.json').read_text())['chunk_paths'].items() if k.endswith('01')}
def batch(b,offset):
 count,size,ver=struct.unpack_from('<IIQ',b,offset)
 if count==0:return []
 assert ver==0xc1640000
 hashes=offset+16
 cursor=hashes+10*count
 rows=[]
 for i in range(count):
  length=struct.unpack_from('>H',b,hashes+8*count+2*i)[0]
  n=(length&32767)*(2 if length&32768 else 1)
  rows.append((bytes(b[cursor:cursor+n]),cursor,hashes+8*i))
  cursor+=n
 return rows
def batches(b):
 start=b.index(struct.pack('<Q',0xc1640000),52)-8
 return batch(b,start),batch(b,struct.unpack_from('<I',b,48)[0])
hashes={};ids={}
for chunk,path in catalog(W/'donors').items():
 b=(W/'donors/chunks'/chunk).read_bytes()
 ids[path.encode()]=bytes.fromhex(chunk[:16])
 for rows in batches(b):
  for name,c,h in rows:hashes[name]=b[h:h+8]
assert set(ids)==set(paths.values())
raw=W/'raw'
run('unpack-raw',next((S/'Game').rglob('AC8J35Registration_P.utoc')),raw)
head,=(raw/'chunks').glob('*06')
data=bytearray(head.read_bytes())
count=struct.unpack_from('<I',data,16)[0]
changed=[]
for chunk,path in catalog(raw).items():
 stem=Path(path).name
 if stem not in ['SK_J35_Body','BP_PlayerPlane_J350001_j35','BP_DisplayPlane_J350001_j35']:continue
 file=raw/'chunks'/chunk
 b=bytearray(file.read_bytes())
 header=struct.unpack_from('<I',b,4)[0]
 if stem=='SK_J35_Body':poses(b)
 at=data.index(bytes.fromhex(chunk[:16]),20,20+count*8)
 assert (at-20)%8==0
 row=24+count*8+16*((at-20)//8)
 size,off=struct.unpack_from('<II',data,row)
 nm,refs=batches(b)
 assert size==len(refs)
 updates=0
 for i,(name,c,h) in enumerate(refs):
  if name not in paths:continue
  slot=row+off+i*8
  data[slot:slot+8]=ids[paths[name]]
  updates+=1
  print(stem,name)
 assert updates==1
 for name,c,h in nm+refs:
  if name in paths:
   target=paths[name]
   assert len(name)==len(target)
   b[c:c+len(name)]=target
   b[h:h+8]=hashes[target]
 file.write_bytes(b)
 changed.append(chunk)
assert len(changed)==3
head.write_bytes(data)
run('pack-raw',raw,U/'AC8J35Registration_P.utoc')
run('unpack-raw',U/'AC8J35Registration_P.utoc',W/'check')
for f in (raw/'chunks').iterdir():assert (W/'check/chunks'/f.name).read_bytes()==f.read_bytes(),f.name
print('all registration chunks match')
paks=Path('E:/SteamLibrary/steamapps/common/ACE COMBAT 8/Game/Content/Paks')
for ext in ['utoc','ucas']:shutil.copyfile(paks/('global.'+ext),U/('global.'+ext))
verify=W/'verify'
run('to-legacy','--no-shaders','--no-script-objects','--version','UE5_4',U,verify,'-f','J350001_j35','-f','SK_J35_Body')
for src in D.rglob('*.uexp'):
 assert src.read_bytes()==(verify/src.relative_to(D)).read_bytes()
for kind in ('Player','Display'):
 bp=next(verify.rglob('BP_'+kind+'Plane_J350001_j35.uasset')).read_bytes()
 assert b'/J350001_j35/ABP_PlayerPlane_PP0021_su57_Body' in bp
 assert b'/PP0021_su57/ABP_PlayerPlane_PP0021_su57_Body' not in bp
mesh=next(verify.rglob('SK_J35_Body.uasset'))
assert b'/J350001_j35/Skeleton/S_PP0021_su57' in mesh.read_bytes()
assert b'/Game/Mods/AC8J35/Materials/MI_J35_Default' in mesh.read_bytes()
for target in [mesh.with_suffix('.uexp'),next(verify.rglob('S_PP0021_su57.uexp'))]:
 buf=target.read_bytes()
 start=pose_offset(buf,bones)
 for i,(_,piv) in rig.items():
  assert np.allclose(struct.unpack_from('<3d',buf,start+80*i+32),piv,rtol=0,atol=1e-7)
assert all(b'/PP0021_su57/' not in p.read_bytes() for p in (verify/'Live/Content/Vehicles/Aircraft/PP/J350001_j35').rglob('*.uasset'))
out=S/'native'
out.mkdir(exist_ok=True)
for name in ('J35Flight_P','AC8J35Registration_P'):
 for f in U.glob(name+'.*'):shutil.copyfile(f,out/f.name)
shutil.copyfile(W/'tracks.json',S/'tracks.json')
(R/'cache/F43Rig-current.txt').write_text(str(W))
print('F43R private flight chain OK',W)
