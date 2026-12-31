from pathlib import Path
import json,struct
p=Path(__file__).parent
d=next((p.parents[2]/'cache/f24check').rglob('A_PP0021_su57.uexp')).read_bytes()
assert struct.unpack_from('<84i',d,74)==tuple(range(84))
offset,count,rot,keys=struct.unpack_from('<4i',d,438+54*16)
assert (offset,count,rot,keys)==(83076,101,84288,1)
rows=[struct.unpack_from('<3f',d,1782+offset+12*i) for i in range(count)]
print(rows[0],rows[-1])
assert abs(rows[0][0]-559.21466)<.001 and abs(rows[-1][0]-493.09698)<.001
