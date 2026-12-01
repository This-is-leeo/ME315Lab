from pathlib import Path
import zipfile,json,hashlib,py_compile,shutil
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'results/ME315_RevG'
assert json.loads((OUT/'fit_checks.json').read_text())['status']=='dimension_and_exchange_checks_passed'
assert all(a['converted'] and a['exit_code']==0 for a in json.loads((OUT/'independent_dxf_import.json').read_text()))
py_compile.compile(str(OUT/'ME315_RevG.py'),doraise=True)
native=OUT/'Source_RevF/ME315_Contact_Rig_V2_RevF.f3d'
assert hashlib.sha256(native.read_bytes()).hexdigest()==json.loads((OUT/'source.json').read_text())['sha256']
files=[OUT/n for n in ['README.txt','ME315_Contact_Rig_V2_RevG.step','RevG_Profile_Review.png','ME315_RevG.py','ME315_RevG.manifest','profiles.json','fit_checks.json','exchange_validation.json','independent_dxf_import.json','source.json']]+[native]+sorted((OUT/'DXF_inches').glob('*.dxf'))
dest=Path(r'C:\Users\leeoy\AppData\Local\Temp\ME315_RevG\ME315_RevG_CAD_Review.zip');dest.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
 for p in files:z.write(p,str(p.relative_to(OUT)))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None;assert len(z.namelist())==18
result={'archive':str(dest),'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'files':len(files),'model':'ME315_Contact_Rig_V2_RevG.step','kernel_validated':False}
(OUT/'package_receipt.json').write_text(json.dumps(result,indent=2))
shutil.copy2(OUT/'ME315_Contact_Rig_V2_RevG.step',dest.parent/'ME315_Contact_Rig_V2_RevG.step')
print(json.dumps(result,indent=2))
