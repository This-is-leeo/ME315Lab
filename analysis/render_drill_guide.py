from pathlib import Path
import struct, numpy as np
from PIL import Image,ImageDraw
from collections import Counter
base=Path(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_Bottom_Block_Drill_Guide')
raw=(base/'ME315_Bottom_Block_2_Hole_Drill_Guide.stl').read_bytes()
n=struct.unpack_from('<I',raw,80)[0]
triangles=np.array([struct.unpack_from('<12fH',raw,84+i*50)[3:12] for i in range(n)]).reshape(n,3,3)
# Independently check the finished binary STL, not just the source mesh.
edges=Counter()
for tri in triangles:
    pts=[tuple(p) for p in tri]
    for a,b in zip(pts,pts[1:]+pts[:1]):edges[tuple(sorted((a,b)))]+=1
assert all(v==2 for v in edges.values())
eye=np.array([.6,-.8,1.1]);eye=eye/np.linalg.norm(eye)
right=np.cross([0,0,1],eye);right=right/np.linalg.norm(right)
up=np.cross(eye,right)
flat=np.stack([triangles@right,triangles@up],axis=-1)
low=flat.reshape(-1,2).min(axis=0);high=flat.reshape(-1,2).max(axis=0)
scale=min(1000/(high-low)[0],700/(high-low)[1])
xy=(flat-(low+high)/2)*scale+np.array([650,465])
xy[:,:,1]=930-xy[:,:,1]
im=Image.new('RGB',(1300,1050),'#f4f7fa');draw=ImageDraw.Draw(im)
normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
light=np.array([-.3,-.5,1]);light/=np.linalg.norm(light)
depth=(triangles@eye).mean(axis=1)
for i in np.argsort(depth):
    if normals[i]@eye<=0:continue
    shade=.45+.55*max(0,normals[i]@light)
    color=tuple(int(v*shade) for v in (62,156,201))
    draw.polygon([tuple(p) for p in xy[i]],fill=color)
draw.text((45,35),'ME315 BOTTOM BLOCK - TWO-HOLE DRILL GUIDE',fill='#132d45',font_size=30)
draw.text((45,83),'12 mm hole spacing | 10 mm above bottom | 2.7 mm guide bores',fill='#385870',font_size=22)
draw.text((45,983),'Print flat face down, U-shaped stops up. Dimensions in mm.',fill='#385870',font_size=22)
im.save(base/'Guide_Preview.png')
print('Finished binary STL: manifold; each edge has exactly two adjoining triangles.')
