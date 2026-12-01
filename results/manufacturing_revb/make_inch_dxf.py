import json,math,csv
from pathlib import Path
ROOT=Path(__file__).parent
def entities(path):
    lines=path.read_text().splitlines(); pairs=[(int(lines[i]),lines[i+1].strip()) for i in range(0,len(lines)-1,2)]
    section=False; found=False; cur=None; out=[]
    for i,(code,value) in enumerate(pairs):
        if code==2 and value=='ENTITIES' and i and pairs[i-1]==(0,'SECTION'): section=True;found=True;continue
        if section and code==0:
            if cur: out.append(cur)
            if value=='ENDSEC': break
            cur={'type':value,'data':[]}
        elif section and cur: cur['data'].append((code,value))
    assert found
    return out
def get(e,code,default=0): return float(next((v for c,v in e['data'] if c==code),default))
def primitive(e):
    t=e['type']; d=e['data']
    if t=='LINE': return [('LINE',[get(e,10),get(e,20),get(e,11),get(e,21)])]
    if t=='CIRCLE': return [('CIRCLE',[get(e,10),get(e,20),get(e,40)])]
    assert t=='LWPOLYLINE',t
    assert int(get(e,70))&1,'Open polyline'
    assert all(abs(float(v))<1e-12 for c,v in d if c==42),'Unexpected curved polyline'
    xs=[float(v) for c,v in d if c==10]; ys=[float(v) for c,v in d if c==20]
    assert len(xs)==len(ys)
    p=list(zip(xs,ys))
    return [('LINE',[*a,*b]) for a,b in zip(p,p[1:]+p[:1])]
def bounds(prims):
    pts=[]
    for t,v in prims:
        if t=='LINE': pts.extend([(v[0],v[1]),(v[2],v[3])])
        else: pts.extend([(v[0]-v[2],v[1]-v[2]),(v[0]+v[2],v[1]+v[2])])
    return [min(p[i] for p in pts) for i in (0,1)]+[max(p[i] for p in pts) for i in (0,1)]
def write(path,prims):
    p=[(0,'SECTION'),(2,'HEADER'),(9,'$ACADVER'),(1,'AC1015'),(9,'$INSUNITS'),(70,1),(9,'$MEASUREMENT'),(70,0),(9,'$LUNITS'),(70,2),(9,'$LUPREC'),(70,8),(0,'ENDSEC'),(0,'SECTION'),(2,'TABLES'),(0,'TABLE'),(2,'LAYER'),(70,1),(0,'LAYER'),(2,'CUT'),(70,0),(62,7),(6,'CONTINUOUS'),(0,'ENDTAB'),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES')]
    for t,values in prims:
        v=[x/25.4 for x in values]
        p.extend([(0,t),(100,'AcDbEntity'),(8,'CUT'),(100,'AcDbLine' if t=='LINE' else 'AcDbCircle'),(10,v[0]),(20,v[1]),(30,0)])
        p.extend([(11,v[2]),(21,v[3]),(31,0)] if t=='LINE' else [(40,v[2])])
    p.extend([(0,'ENDSEC'),(0,'EOF')])
    path.write_text('\n'.join(str(c)+'\n'+(format(v,'.12g') if isinstance(v,float) else str(v)) for c,v in p)+'\n',encoding='ascii')
def write_native_scaled(path,source,prims,shim=False):
    # Preserve Fusion's complete DXF tables, handles and object structure.
    lines=source.read_text().splitlines()
    pairs=[(int(lines[i]),lines[i+1].strip()) for i in range(0,len(lines)-1,2)]
    result=[]; inside=False; header_var=None; typ=None; inserted=False
    for i,(code,val) in enumerate(pairs):
        if code==9: header_var=val
        if header_var=='$INSUNITS' and code==70: val='1'; header_var=None
        if code==2 and val=='ENTITIES' and pairs[i-1]==(0,'SECTION'): inside=True
        elif inside and code==0 and val=='ENDSEC': inside=False
        if inside and shim and not(code==2 and val=='ENTITIES'):
            if not inserted:
                for idx,(_,v) in enumerate(prims):
                    x,y,r=[t/25.4 for t in v]
                    result.extend([(0,'CIRCLE'),(5,format(1280+idx,'X')),(100,'AcDbEntity'),(8,'0'),(100,'AcDbCircle'),(10,f'{x:.12g}'),(20,f'{y:.12g}'),(30,'0'),(40,f'{r:.12g}'),(210,'0'),(220,'0'),(230,'1')])
                inserted=True
            continue
        if inside and not shim:
            if code==0: typ=val
            if code in (10,11,12,13,20,21,22,23,30,31,32,33) or (code==40 and typ in ('CIRCLE','ARC','LWPOLYLINE')) or (code in (41,43) and typ=='LWPOLYLINE'):
                val=f'{float(val)/25.4:.12g}'
        result.append((code,val))
    path.write_text('\n'.join(str(c)+'\n'+str(v) for c,v in result)+'\n',encoding='ascii')
files=[('Left_patterned_side_plate',1,3.175,[32,106]),('Right_patterned_side_plate',1,3.175,[32,106]),('Front_window_frame',1,3.175,[40,106]),('Rear_window_frame',1,3.175,[40,106]),('Load_cell_mounting_plate',1,3.175,[25.4,25.4]),('Sliding_press_plate',1,3.175,[34.35,25.4]),('Bottom_mounting_plate',1,3.175,[65.4,65.4]),('Guide_spacing_shim',4,.3,[6,6])]
manifest=[]
for name,qty,thick,expected in files:
    raw=[('CIRCLE',[0,0,3]),('CIRCLE',[0,0,1.7])] if name=='Guide_spacing_shim' else [p for e in entities(ROOT/'source_dxf_mm'/f'{name}.dxf') for p in primitive(e)]
    b=bounds(raw); dims=[b[2]-b[0],b[3]-b[1]]
    assert all(abs(a-b)<1e-5 for a,b in zip(sorted(dims),sorted(expected))),(name,dims,expected)
    # Every straight contour must form closed loops. Circles are closed inherently.
    degrees={}
    for typ,v in raw:
        if typ=='LINE':
            for p in ((v[0],v[1]),(v[2],v[3])):
                k=tuple(round(x,6) for x in p); degrees[k]=degrees.get(k,0)+1
    assert all(n==2 for n in degrees.values()),(name,'open or duplicate contour',degrees)
    radii=[v[2] for t,v in raw if t=='CIRCLE']
    if name=='Bottom_mounting_plate': assert sorted(round(x*2,3) for x in radii)==[3.4]*4+[4.5]*4
    if name=='Load_cell_mounting_plate': assert all(abs(r-1.7)<1e-6 for r in radii) and len(radii)==7
    outfile=ROOT/'DXF_Inches'/f'{name}_IN.dxf'
    source=ROOT/'source_dxf_mm'/('Load_cell_mounting_plate.dxf' if name=='Guide_spacing_shim' else name+'.dxf')
    write_native_scaled(outfile,source,raw,name=='Guide_spacing_shim')
    re=[p for e in entities(outfile) for p in primitive(e)]
    rb=bounds(re)
    assert all(abs(a/25.4-b)<1e-9 for a,b in zip(b,rb))
    manifest.append({'file':outfile.name,'quantity':qty,'material':'Aluminum shim stock' if thick<1 else 'Aluminum sheet','thickness_in':thick/25.4,'thickness_mm':thick,'width_in':dims[0]/25.4,'height_in':dims[1]/25.4,'units':'inch','countersink_geometry':False,'entities':len(raw),'primitives_mm':raw,'bbox_mm':b})
with open(ROOT/'checks'/'laser_manifest.json','w') as f: json.dump(manifest,f,indent=2)
with open(ROOT/'DXF_Inches'/'CUT_LIST_INCHES.csv','w',newline='') as f:
    keys=['file','quantity','material','thickness_in','thickness_mm','width_in','height_in','units','countersink_geometry']
    w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows({k:r[k] for k in keys} for r in manifest)
print('INCH_DXFS_COMPLETE',len(manifest),'closed geometry; through holes only; inch coordinates and INSUNITS=1')
