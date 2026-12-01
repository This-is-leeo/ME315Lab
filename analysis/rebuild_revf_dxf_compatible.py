from pathlib import Path
import json, math

BASE=Path(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab')
SOURCE=BASE/'results/ME315_RevF/DXF_inches'
OUT=BASE/'results/ME315_DXF_Repair'
R12=OUT/'R12_inches'
R12.mkdir(parents=True,exist_ok=True)

def read_entities(path):
    lines=path.read_text().splitlines()
    assert len(lines)%2==0
    pairs=[(int(a.strip()),b.strip()) for a,b in zip(lines[::2],lines[1::2])]
    section=None; result=[]; current=None
    for i,(code,value) in enumerate(pairs):
        if code==0 and value=='SECTION': section=pairs[i+1][1]
        if code==0 and value=='ENDSEC':
            if current:result.append(current);current=None
            section=None
        if section!='ENTITIES':continue
        if code==0:
            if current:result.append(current)
            current={'type':value}
        elif current:current[code]=value
    return [e for e in result if e['type'] in ('LINE','ARC','CIRCLE')]

all_results=[]
for source in sorted(SOURCE.glob('*.dxf')):
    entities=read_entities(source)
    assert entities
    endpoints=[]
    for e in entities:
        if e['type']=='LINE':endpoints += [(float(e[10]),float(e[20])),(float(e[11]),float(e[21]))]
        else:
            x,y,r=float(e[10]),float(e[20]),float(e[40])
            endpoints += [(x-r,y-r),(x+r,y+r)]
    xmin,ymin=min(p[0] for p in endpoints),min(p[1] for p in endpoints)
    xmax,ymax=max(p[0] for p in endpoints),max(p[1] for p in endpoints)
    pairs=[]
    def add(*values):
        assert len(values)%2==0
        pairs.extend(zip(values[::2],values[1::2]))
    def section(name):add(0,'SECTION',2,name)
    def end():add(0,'ENDSEC')
    section('HEADER')
    add(9,'$ACADVER',1,'AC1009',9,'$DWGCODEPAGE',3,'ANSI_1252',9,'$INSBASE',10,0,20,0,30,0)
    add(9,'$EXTMIN',10,0,20,0,30,0,9,'$EXTMAX',10,xmax-xmin,20,ymax-ymin,30,0)
    add(9,'$LUNITS',70,2,9,'$LUPREC',70,8,9,'$AUNITS',70,0,9,'$AUPREC',70,6)
    add(9,'$INSUNITS',70,1,9,'$MEASUREMENT',70,0)
    end()
    section('TABLES')
    add(0,'TABLE',2,'LTYPE',70,1,0,'LTYPE',2,'CONTINUOUS',70,0,3,'Solid line',72,65,73,0,40,0,0,'ENDTAB')
    add(0,'TABLE',2,'LAYER',70,2)
    for layer in ['0','CUT']:add(0,'LAYER',2,layer,70,0,62,7,6,'CONTINUOUS')
    add(0,'ENDTAB')
    add(0,'TABLE',2,'STYLE',70,1,0,'STYLE',2,'STANDARD',70,0,40,0,41,1,50,0,71,0,42,1,3,'txt',4,'',0,'ENDTAB')
    for name in ['VPORT','VIEW','UCS','DIMSTYLE']:add(0,'TABLE',2,name,70,0,0,'ENDTAB')
    add(0,'TABLE',2,'APPID',70,1,0,'APPID',2,'ACAD',70,0,0,'ENDTAB')
    end()
    section('BLOCKS');end()
    section('ENTITIES')
    for e in entities:
        kind=e['type']
        add(0,kind,8,'CUT',10,float(e[10])-xmin,20,float(e[20])-ymin,30,0)
        if kind=='LINE':add(11,float(e[11])-xmin,21,float(e[21])-ymin,31,0)
        else:
            add(40,float(e[40]))
            if kind=='ARC':add(50,float(e[50]),51,float(e[51]))
    end();add(0,'EOF')
    def value(v):return format(v,'.12g') if isinstance(v,float) else str(v)
    dest=R12/source.name
    dest.write_bytes(('\r\n'.join(str(v) for pair in pairs for v in (pair[0],value(pair[1])))+'\r\n').encode('ascii'))
    reread=read_entities(dest)
    assert len(reread)==len(entities)
    # Ensure a pure rewrite and translation; no contour size or radius changes.
    for before,after in zip(entities,reread):
        assert before['type']==after['type']
        for code in (10,11,20,21,40,50,51):
            if code not in before:continue
            expected=float(before[code])-(xmin if code in (10,11) else ymin if code in (20,21) else 0)
            assert abs(expected-float(after[code]))<1e-9
    all_results.append({'file':dest.name,'entities':len(entities),'size_inches':[xmax-xmin,ymax-ymin],'source_translation_inches':[-xmin,-ymin]})
(OUT/'rewrite_validation.json').write_text(json.dumps(all_results,indent=2))
print(json.dumps(all_results,indent=2))
