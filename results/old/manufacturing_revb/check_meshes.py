from pathlib import Path
import struct,json,math,collections
R=Path(__file__).parent
expected={q['file']+'.stl':q['print_bbox_mm'] for q in json.loads((R/'checks'/'jigs.json').read_text())}
report=[]
for path in sorted((R/'Print_Guides').glob('*.stl')):
    data=path.read_bytes();n=struct.unpack_from('<I',data,80)[0];assert len(data)==84+50*n
    pts=[];edges=collections.Counter();vertices=set();volume=0.0
    for i in range(n):
        tri=struct.unpack_from('<12fH',data,84+50*i)
        v=[tuple(tri[a:a+3]) for a in (3,6,9)];pts.extend(v)
        vv=[tuple(round(x,5) for x in q) for q in v]
        vertices.update(vv)
        for a,b in zip(vv,vv[1:]+vv[:1]):edges[tuple(sorted((a,b)))]+=1
        a,b,c=v
        volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
    dims=[max(p[a] for p in pts)-min(p[a] for p in pts) for a in range(3)]
    assert all(abs(a-b)<.01 for a,b in zip(dims,expected[path.name])),(path.name,dims)
    assert all(v==2 for v in edges.values()),(path.name,'non-manifold edges',collections.Counter(edges.values()))
    assert volume>0,(path.name,'negative winding')
    genus=(2-(len(vertices)-len(edges)+n))/2
    target=[1,4,3,1,2,0,7][int(path.name[1])-1]
    assert genus==target,(path.name,genus,target)
    report.append({'file':path.name,'triangles':n,'dimensions_mm':dims,'watertight_manifold':True,'volume_mm3':volume,'through_hole_topology':genus})
(R/'checks'/'mesh_checks.json').write_text(json.dumps(report,indent=2))
print('MESHES_VERIFIED',len(report),'watertight; positive volume; dimensions match mm source')
