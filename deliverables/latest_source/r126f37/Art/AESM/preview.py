"""Rasterize the source mesh with the v1.0 material equations, in software."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def h(x,a,b,u,v):
 return (2*x**3-3*x*x+1)*a+(x**3-2*x*x+x)*u+(-2*x**3+3*x*x)*b+(x**3-x*x)*v
def envelope(age):
 t=min(2.5,max(0,age))
 s=h(t/2.5,0,1,0,2.5*1.01658165)
 m=h(t/.5,0,1,0,-.5*1.20007896) if t<.5 else h((t-.5)/2,1,0,-2*1.20007813,0)
 return (1+2*s)/3,max(0,min(m,1))
workspace=Path(__file__).resolve().parent/'input'
output=workspace.parent/'work/r73.png'
output.parent.mkdir(exist_ok=True)
vertices, texcoords, faces = [], [], []
for line in (workspace / "mesh-ue-export.obj").read_text().splitlines():
    values = line.split()
    if not values:
        continue
    if values[0] == "v":
        x, z, neg_y = map(float, values[1:4])
        vertices.append((x, -neg_y, z))
    elif values[0] == "vt":
        texcoords.append(tuple(map(float, values[1:3])))
    elif values[0] == "f":
        faces.append([tuple(int(x) - 1 for x in item.split("/")[:2]) for item in values[1:]])
assert len(vertices) == 144 and len(faces) == 48
points = np.array(vertices)
uvs = np.array(texcoords)
image = Image.open(workspace / "mip-00.png").convert("RGB")
pixels = np.asarray(image)[:, :, 0] / 255
profile = (pixels[255] + pixels[256]) / 2

def view(direction, age):
    size, magnitude = envelope(age)
    normal = np.array(direction, dtype=float)
    normal /= np.linalg.norm(normal)
    right = np.cross(normal, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, normal)
    xy = points @ np.stack((right, -up)).T
    xy = 300 * (xy - (xy.max(0) + xy.min(0))/2) / 6.3 + (310, 255)
    depth = points @ normal
    raster = np.broadcast_to((0.008, 0.014, 0.025), (510, 620, 3)).copy()
    for face in sorted(faces, key=lambda f: np.mean([depth[i] for i, _ in f])):
        screen = xy[[i for i, _ in face]]
        uv = uvs[[i for _, i in face]]
        x0,y0 = np.maximum(np.floor(screen.min(0)).astype(int), 0)
        x1,y1 = np.minimum(np.ceil(screen.max(0)).astype(int)+1, (620,510))
        xx, yy = np.meshgrid(np.arange(x0,x1)+0.5, np.arange(y0,y1)+0.5)
        basis = np.stack((screen[1]-screen[0],screen[2]-screen[0]),axis=1)
        if abs(np.linalg.det(basis)) < 1e-8:
            continue
        weights = (np.stack((xx,yy),axis=-1)-screen[0]) @ np.linalg.inv(basis).T
        valid = (weights.min(axis=-1) >= 0) & (weights.sum(axis=-1) <= 1)
        coords = uv[0] + weights[valid] @ (uv[1:] - uv[0])
        radius = np.clip(coords[:, 1] / (uvs[:, 1].max() * size), 0, 1)
        wave = np.interp(radius, np.linspace(0,1,256), profile)
        def smooth(low, high):
            t = np.clip((radius-low)/(high-low),0,1)
            return t*t*(3-2*t)
        band = np.maximum(smooth(.61,.69)*(1-smooth(.75,.86)),
                          .38*smooth(.31,.41)*(1-smooth(.45,.55)))
        emissive = ((.08+1.6*wave)*band)[:,None]*np.array((.25,.85,1))
        alpha = np.clip((.05+wave)*band*.9*magnitude,0,1)[:,None]
        region = raster[y0:y1,x0:x1]
        region[valid] = emissive*alpha+region[valid]*(1-alpha)
    rgb = np.clip(np.where(raster <= .0031308, 12.92*raster, 1.055*raster**(1/2.4)-.055),0,1)
    return Image.fromarray((rgb*255+.5).astype("uint8"))


font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
frames = (0.5, 1.1, 1.65, 2.05)
result = Image.new("RGB", (1264, 630), "#151d29")
draw = ImageDraw.Draw(result)
draw.text((12, 9), "AESM 涟漪扩散 · AC7 原版时间曲线 · 同一视角和比例", font=font, fill="white")
for index, age in enumerate(frames):
    x = 8 + (index % 2) * 628
    y = 42 + (index // 2) * 290
    result.paste(view((0, -1, 0), age).crop((0, 124, 620, 386)), (x, y))
    size, magnitude = envelope(age)
    radius = 21 * size * 0.72
    draw.text((x + 6, y + 262), f"{age:.2f} s   外环约 {radius:.1f} m   强度 {magnitude:.0%}", font=font, fill="white")
result.save(output)
gif = [view((0, -1, 0), i / 20).crop((175, 120, 445, 390)) for i in range(61)]
gif[0].save(output.with_suffix(".gif"), save_all=True, append_images=gif[1:], duration=50, loop=0, disposal=2)
