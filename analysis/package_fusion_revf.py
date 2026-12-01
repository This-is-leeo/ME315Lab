from pathlib import Path
import math, json, zipfile, hashlib

base=Path(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_RevF')
validation=json.loads((base/'flip_validation.json').read_text())
assert validation['status']=='success'
assert not validation['interferences'] and not validation['feature_warnings']
report=[]
for path in sorted((base/'DXF_inches').glob('*.dxf')):
    text=path.read_text().splitlines()
    pairs=list(zip(text[0::2],text[1::2]))
    assert ('9','$INSUNITS') in pairs
    ix=pairs.index(('9','$INSUNITS'))
    assert pairs[ix+1]==('70','1')
    entities=[]
    current=None
    for code,value in pairs:
        if code=='0':
            if current: entities.append(current)
            current={'type':value}
        elif current: current[code]=value
    endpoints={}
    def addpoint(x,y):
        key=(round(x,6),round(y,6))
        endpoints[key]=endpoints.get(key,0)+1
    for e in entities:
        if e['type']=='LINE':
            addpoint(float(e['10']),float(e['20']))
            addpoint(float(e['11']),float(e['21']))
        elif e['type']=='ARC':
            x,y,r=map(float,[e['10'],e['20'],e['40']])
            for field in ['50','51']:
                a=math.radians(float(e[field]))
                addpoint(x+r*math.cos(a),y+r*math.sin(a))
    assert all(v==2 for v in endpoints.values()), (path.name,endpoints)
    counts={kind:sum(e['type']==kind for e in entities) for kind in ['LINE','CIRCLE','ARC']}
    report.append({'name':path.name,'units':'inches','closed_contours':True,'entities':counts})
    if path.name.startswith('Rev_F_lower'):assert counts=={'LINE':12,'CIRCLE':0,'ARC':0}
    if path.name.startswith('Rev_F_upper'):assert counts['ARC']==1 and counts['CIRCLE']==0
(base/'dxf_validation.json').write_text(json.dumps(report,indent=2))
files=[base/'ME315_Contact_Rig_V2_RevF.f3d',base/'ME315_Contact_Rig_V2_RevF.step',base/'README.txt',base/'RevF_Load_Cell_Detail.png',base/'RevF_Assembly.png',base/'flip_validation.json',base/'dxf_validation.json']
files+=sorted((base/'DXF_inches').glob('*.dxf'))
archive=base.parent/'ME315_RevF_CAD_and_DXF.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files:
        assert f.stat().st_size>0
        z.write(f,str(f.relative_to(base)))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'archive':str(archive),'size':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(files),'dxf_validation':report},indent=2))
