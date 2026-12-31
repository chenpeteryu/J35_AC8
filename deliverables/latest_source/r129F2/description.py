from pathlib import Path
import tempfile,struct,subprocess,hashlib
S=Path(__file__).resolve().parent
D=S.parents[1];R=D.parent
desc="作为新一代中型隐身多用途舰载战斗机，歼-35兼顾机动性能与低可探测性，能执行从舰队制空护航，到突破敌方防空体系、实施近距空中支援的各种任务。高度综合化的航电系统与机载 EODAS 光电分布式孔径系统大幅提高态势感知能力。昵称为「BlueShark（蓝鲨）」。"
nickname="BlueShark（蓝鲨）"
def wide(t):
 b=(t+'\0').encode('utf-16le')
 return struct.pack('<i',-len(b)//2)+b
def reg(p):return next((p/'Game').rglob('AC8J35Registration_P.utoc'))
def run(*a):subprocess.run([R/'tools/retoc-v0.1.5/retoc.exe',*a],check=True)
def hashes(p):return {x.name:hashlib.sha256(x.read_bytes()).digest() for x in (p/'chunks').iterdir()}
with tempfile.TemporaryDirectory(dir=R/'cache') as w:
 src=Path(w)/'old';check=Path(w)/'new'
 run('unpack-raw',reg(D/'archive/r129B/source'),src)
 before=hashes(src)
 p=src/'chunks/4593279079619d4e00000001'
 b=bytearray(p.read_bytes());base=26471
 assert len(b)==base+406 and struct.unpack_from('<Q',b,26104)==(402,)
 assert b[base+256:base+310]==(b'\x05\0\0\0J-35\0'*6)
 b[base+283:base+310]=wide(desc)*2+wide(nickname)
 size=len(b)-base-4
 struct.pack_into('<Q',b,26104,size)
 p.write_bytes(b)
 run('pack-raw',src,reg(S));run('verify',reg(S));run('unpack-raw',reg(S),check)
 after=hashes(check)
 assert after==hashes(src) and before.keys()==after.keys() and [k for k in before if before[k]!=after[k]]==[p.name]
 head=next((R/'registration_staging').rglob('DT_LiveAircraft.uasset'))
 h=bytearray(head.read_bytes())
 assert struct.unpack_from('<Q',h,27667)==(402,)
 struct.pack_into('<Q',h,27667,size)
 struct.pack_into('<Q',h,223,len(h)+size)
 out=Path(w)/head.name;out.write_bytes(h);out.with_suffix('.uexp').write_bytes((check/'chunks'/p.name).read_bytes()[base:])
 tool=R.parent/"DeepSeek's Workspace/ac8_dt_tools"
 result=subprocess.check_output([tool/'dt_dump/bin/Debug/net9.0/dt_dump.exe',out,'--usmap',tool/'AC8.usmap']).decode('utf8')
 for key,value in [('PlaneDescriptionTextID',desc),('PlaneDataViewerDescriptionTextID',desc),('PlaneNicknameTextID',nickname),('PlaneNameTextID','J-35')]:
  assert key+' = '+value in result
 (D/'archive/r129C/readback.txt').write_text(result,encoding='utf8')
 print('PASS 1/123 changed, both descriptions and nickname')

