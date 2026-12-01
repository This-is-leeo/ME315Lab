from pathlib import Path
import subprocess, json
base=Path(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_DXF_Repair')
out=base/'kicad_checks'
out.mkdir(exist_ok=True)
report=[]
for path in sorted((base/'R12_inches').glob('*.dxf')):
    target=out/(path.stem+'.idf')
    request='\n'.join([str(path),'in','ME315','ME315','0.0625','',str(target),''])
    # Feed the documented complete batch input; timeout and bounded on-disk output prevent interactive retry loops.
    log=out/(path.stem+'.log')
    with log.open('wb') as stream:
        try:
            result=subprocess.run([r'C:\Program Files\KiCad\9.0\bin\dxf2idf.exe','-'],input=request.encode(),stdout=stream,stderr=subprocess.STDOUT,timeout=3)
            entry={'file':path.name,'exit_code':result.returncode,'converted':target.exists() and target.stat().st_size>0}
        except subprocess.TimeoutExpired:entry={'file':path.name,'timeout':True,'converted':target.exists() and target.stat().st_size>0}
    entry['diagnostics']=log.read_bytes()[:2500].decode(errors='replace')
    report.append(entry)
(base/'kicad_validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
