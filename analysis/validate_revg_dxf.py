from pathlib import Path
import subprocess,json
OUT=Path(__file__).resolve().parents[1]/'results/ME315_RevG'
checks=OUT/'checks';checks.mkdir(exist_ok=True);rows=[]
for path in sorted((OUT/'DXF_inches').glob('*.dxf')):
 target=checks/(path.stem+'.idf');log=checks/(path.stem+'.log')
 text='\n'.join([str(path),'in','ME315','ME315','0.0625','',str(target),''])
 with log.open('wb') as f:
  try:
   p=subprocess.run([r'C:\Program Files\KiCad\9.0\bin\dxf2idf.exe','-'],input=text.encode(),stdout=f,stderr=subprocess.STDOUT,timeout=5)
   row={'file':path.name,'exit_code':p.returncode,'converted':target.exists() and target.stat().st_size>0}
  except subprocess.TimeoutExpired:row={'file':path.name,'timeout':True,'converted':target.exists() and target.stat().st_size>0}
 row['diagnostics']=log.read_text(errors='replace')[:2500];rows.append(row)
(OUT/'independent_dxf_import.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
