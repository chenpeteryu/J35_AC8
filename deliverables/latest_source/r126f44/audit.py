from pathlib import Path
import json,struct,re,math,sys,subprocess
S=Path(__file__).resolve().parent
R=S.parents[2]
sys.path.insert(0,str(S/'inputs'))
from mesh_reference_pose import pose_offset
u=next((S/'Game').rglob('AC8J35Registration_P.utoc'))
r=R/'tools/retoc-v0.1.5/retoc.exe'
o=R/'cache/F43Audit';o.mkdir(exist_ok=True)
required={'SK_J35_Body':['MI_J35_Default','S_PP0021_su57'],'DT_Skin':['MI_J35_Default'],'MI_J35_Default':['T_J35_Body_C','T_J35_Body_MRO','T_J35_Body_N']}
for kind in ['Player','Display']:required['BP_'+kind+'Plane_J350001_j35']=['SK_J35_Body','ABP_PlayerPlane_PP0021_su57_Body']
for line in subprocess.check_output([r,'list','--path',u],text=True).splitlines():
 if not line.endswith('.uasset'):continue
 name=Path(line.split()[-1]).stem
 if name not in required:continue
 subprocess.run([r,'dump-test',u,o,str(int.from_bytes(bytes.fromhex(line.split()[1])[:8],'little'))],check=True,stdout=subprocess.DEVNULL)
 header=(o/(name+'.header.txt')).read_text()
 imports=header.split('imported_package_names: [',1)[1].split('],',1)[0]
 if name=="DT_Skin":
  names=re.findall(r'^            "([^"]*)",',header.split('        names: [',1)[1].split('        ],',1)[0],re.M)
  entry=(o/(name+'.uasset')).read_bytes()[int(re.search(r'header_size: (\d+)',header)[1]):]
  assert struct.unpack_from('<I',entry,68)[0]==93501001
  index,num=struct.unpack_from('<II',entry,99)
  assert names[index]=='/Game/Mods/AC8J35/Materials/MI_J35_Default' and num==0
  imports=names[index]+'"'

 for ref in required.pop(name):assert '/'+ref+'"' in imports,(name,ref)
assert not required
bones=json.loads((S/'inputs/donor_reference_poses.json').read_text())['S_PP0021_su57']['bones']
data=(o/'SK_J35_Body.uasset').read_bytes()
k=pose_offset(data,bones)
assert len(bones)==84
out=['bone,perpendicular_offset_cm,illustrative_15deg_displacement_cm']
for name,ax,pivot in re.findall(r'"(BN_[^"]+)", \{([^}]+)\}, \{([^}]+)\}',(next((S/'Game').rglob('hinge_geometry.lua'))).read_text()):
 i=next(i for i,b in enumerate(bones) if b['name']==name)
 assert bones[i]['parent_index']==0
 center=struct.unpack_from('<10d',data,k+i*80)[4:7]
 axis=list(map(float,ax.split(',')))
 delta=[x-float(y) for x,y in zip(center,pivot.split(','))]
 proj=sum(x*y for x,y in zip(delta,axis))/math.hypot(*axis)
 distance=math.sqrt(max(0,math.hypot(*delta)**2-proj**2))
 out.append(f'{name},{distance:.2f},{2*distance*math.sin(math.radians(7.5)):.2f}')
assert len(out)==9
(S/'pivot_check.csv').write_text('\n'.join(out)+'\n')
print(*out,sep='\n')
