from pathlib import Path
import json,hashlib,zipfile
from pypdf import PdfReader
R=Path(__file__).parent
assert len(PdfReader(R/'Drawings'/'ME315_RevB_Fabrication_Drawings.pdf').pages)==14
assert len(list((R/'DXF_Inches').glob('*.dxf')))==8
assert len(list((R/'Print_Guides').glob('*.stl')))==7
roundtrip=json.loads((R/'checks'/'dxf_fusion_roundtrip.json').read_text())
meshes=json.loads((R/'checks'/'mesh_checks.json').read_text())
assert len(roundtrip)==8 and all(x['units_correct'] for x in roundtrip)
assert len(meshes)==7 and all(x['watertight_manifold'] for x in meshes)
for name,num in [('CAD/ME315_Contact_Rig_V2_RevB.step',19),('Print_Guides/ME315_RevB_Drill_Guides.step',7)]:
    assert (R/name).read_text().count('MANIFOLD_SOLID_BREP')==num
files=[]
for folder in ('CAD','DXF_Inches','Drawings','Print_Guides'):
    for p in sorted((R/folder).iterdir()):
        if p.is_file(): files.append((p,folder+'/'+p.name))
files.append((R/'README_MANUFACTURING.md','README_MANUFACTURING.md'))
for name in ('source_geometry.json','laser_manifest.json','jigs.json','mesh_checks.json','dxf_fusion_roundtrip.json','drawing_index.json'):
    files.append((R/'checks'/name,'Checks/'+name))
manifest=[{'path':n,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p,n in files]
zip_path=R/'ME315_RevB_Manufacturing_Package.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p,n in files:z.write(p,n)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(zip_path) as z:
    assert z.testzip() is None
    assert not any('source_dxf_mm' in n or 'block_guide_pad' in n for n in z.namelist())
request={'uploads':[
    {'local_path':str(zip_path.resolve()),'purpose':'create_library_file','library_artifact_type':'other','directory_id':'6b039e3309e88191ac0ddc9634a8fd60'},
    {'local_path':str((R/'Drawings'/'ME315_RevB_Fabrication_Drawings.pdf').resolve()),'purpose':'create_library_file','library_artifact_type':'report','directory_id':'6b039e3309e88191ac0ddc9634a8fd60'}
]}
(R/'_publish_helpers'/'request.json').write_text(json.dumps(request))
print('PACKAGE_READY',len(files),'files;',zip_path.stat().st_size,'bytes; eight inch DXFs, 14 drawing sheets, seven watertight STLs')
