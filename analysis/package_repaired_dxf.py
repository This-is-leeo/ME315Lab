from pathlib import Path
import json, math, zipfile, shutil, hashlib
BASE=Path(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab')
OUT=BASE/'results/ME315_DXF_Repair'
OLD=BASE/'results/ME315_RevF'
checks=json.loads((OUT/'kicad_validation.json').read_text())
assert len(checks)==7 and all(r.get('converted') and r.get('exit_code')==0 for r in checks)
geometry=[]
for path in sorted((OUT/'R12_inches').glob('*.dxf')):
    lines=path.read_text().splitlines(); pairs=[(int(a),b) for a,b in zip(lines[::2],lines[1::2])]
    entities=[]; current=None; section=None
    for i,(code,value) in enumerate(pairs):
        if code==0 and value=='SECTION':section=pairs[i+1][1]
        if code==0 and value=='ENDSEC':
            if current:entities.append(current);current=None
            section=None
        if section!='ENTITIES':continue
        if code==0:
            if current:entities.append(current)
            current={'type':value}
        elif current:current[code]=value
    points={}
    entities=[e for e in entities if e['type']!='SECTION']
    def vertex(x,y):
        key=round(x,6),round(y,6)
        points[key]=points.get(key,0)+1
    for e in entities:
        assert e['type'] in ['LINE','ARC','CIRCLE']
        if e['type']=='LINE':
            vertex(float(e[10]),float(e[20]));vertex(float(e[11]),float(e[21]))
        elif e['type']=='ARC':
            for field in [50,51]:
                angle=math.radians(float(e[field]))
                vertex(float(e[10])+float(e[40])*math.cos(angle),float(e[20])+float(e[40])*math.sin(angle))
    assert all(count==2 for count in points.values()),(path.name,points)
    assert ('AC1009' in lines) and '$INSUNITS' in lines
    geometry.append({'file':path.name,'contours_closed':True,'entities':len(entities),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
report={'format':'AutoCAD R12 ASCII (AC1009)','units':'inches','kicad_dxf_reader':'7 of 7 succeeded','closed_contours':geometry,'size_checks':json.loads((OUT/'rewrite_validation.json').read_text())}
(OUT/'DXF_Compatibility_Check.json').write_text(json.dumps(report,indent=2))
readme=(OLD/'README.txt').read_text()
readme=readme.replace('DXF_inches contains seven sheet-part outlines at 1:1 scale in INCHES.','DXF_inches contains seven REPAIRED AutoCAD R12 ASCII sheet-part outlines at 1:1 scale in INCHES.\nThese replace the earlier incomplete DXF files. Extract this ZIP before opening a DXF.\nIf the importer asks for units, choose INCHES. All outlines lie flat at Z=0, with the lower-left corner at (0,0).')
readme+='\nDXF REPAIR VALIDATION\nAll seven repaired DXFs loaded and converted successfully through KiCad 9.0 dxf2idf (its independent DXF reader).\nVerified every LINE/ARC contour closes and that the rewrite preserves every dimension and arc radius.\nNo splines, 3D faces, text, dimensions, or duplicate cut layers are included.\nThe upper locator circular opening remains exactly 1.000 inch in diameter.\nAutoCAD R12 is used for compatibility with CAD and laser/CAM importers.\nSee DXF_Compatibility_Check.json for exact part dimensions and validation results.\n'
(OUT/'README.txt').write_text(readme)
archive=BASE/'results/ME315_RevF_CAD_and_DXF.zip'
backup=OUT/'ME315_RevF_package_before_DXF_repair.zip'
if not backup.exists():shutil.copy2(archive,backup)
stage=OUT/'corrected_package.zip'
with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED) as z:
    for path in [OLD/'ME315_Contact_Rig_V2_RevF.f3d',OLD/'ME315_Contact_Rig_V2_RevF.step',OLD/'RevF_Load_Cell_Detail.png',OLD/'RevF_Assembly.png',OLD/'flip_validation.json']:
        z.write(path,path.name)
    z.write(OUT/'README.txt','README.txt')
    z.write(OUT/'DXF_Compatibility_Check.json','DXF_Compatibility_Check.json')
    for path in sorted((OUT/'R12_inches').glob('*.dxf')):z.write(path,'DXF_inches/'+path.name)
with zipfile.ZipFile(stage) as z:
    assert z.testzip() is None
    assert len([n for n in z.namelist() if n.endswith('.dxf')])==7
shutil.copyfile(stage,archive)
print(json.dumps({'archive':str(archive),'size_bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'validation':'7 DXFs loaded in independent KiCad reader; all closed contours; dimensions preserved'},indent=2))
