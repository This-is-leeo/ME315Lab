import adsk.core, adsk.fusion, json, os, traceback
OUT = r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2'
os.makedirs(OUT, exist_ok=True)
app = adsk.core.Application.get()
source_design = adsk.fusion.Design.cast(app.activeProduct)
source_doc = app.activeDocument
def xyz(p): return [round(v*10,6) for v in (p.x,p.y,p.z)]
items=[]
for c in source_design.allComponents:
    for b in c.bRepBodies:
        bb=b.boundingBox
        info={'component':c.name,'body':b.name,'min_mm':xyz(bb.minPoint),'max_mm':xyz(bb.maxPoint),'faces':[]}
        for f in b.faces:
            g=f.geometry
            fi={'type':g.objectType,'area_mm2':round(f.area*100,4)}
            if isinstance(g,adsk.core.Cylinder):
                fi.update(radius_mm=g.radius*10,origin_mm=xyz(g.origin),axis=[g.axis.x,g.axis.y,g.axis.z])
            if isinstance(g,adsk.core.Plane):
                fi.update(origin_mm=xyz(g.origin),normal=[g.normal.x,g.normal.y,g.normal.z])
            info['faces'].append(fi)
        items.append(info)
with open(os.path.join(OUT,'source_geometry.json'),'w') as h: json.dump(items,h,indent=2)
print('SOURCE_INSPECTED: '+str(len(items))+' bodies')
