import adsk.core, adsk.fusion, json, traceback
app=adsk.core.Application.get()
design=adsk.fusion.Design.cast(app.activeProduct)
def xyz(p): return [round(p.x*10,5),round(p.y*10,5),round(p.z*10,5)]
info=[]
for occ in design.rootComponent.allOccurrences:
    c=occ.component
    if not any(x in c.name for x in ['Front narrowed','Rear narrowed']): continue
    item={'name':c.name,'faces':[], 'sketches':[]}
    for b in c.bRepBodies:
        for face in b.faces:
            g=face.geometry
            f={'type':g.objectType,'area':round(face.area*100,5),'bbox':[xyz(face.boundingBox.minPoint),xyz(face.boundingBox.maxPoint)]}
            if isinstance(g,adsk.core.Cylinder): f.update({'origin':xyz(g.origin),'axis':g.axis.asArray(),'radius':g.radius*10})
            if isinstance(g,adsk.core.Plane):
                f.update({'origin':xyz(g.origin),'normal':g.normal.asArray()})
                if abs(g.normal.z)>.9 or abs(g.normal.x)>.9 or abs(g.normal.y)>.9:
                    f['loops']=[{'outer':loop.isOuter,'edges':[{'type':e.geometry.objectType,'start':xyz(e.startVertex.geometry),'end':xyz(e.endVertex.geometry)} for e in loop.edges]} for loop in face.loops]
            item['faces'].append(f)
    for s in c.sketches:
        item['sketches'].append({'name':s.name,'transform':s.transform.asArray(),'lines':[[xyz(l.startSketchPoint.geometry),xyz(l.endSketchPoint.geometry)] for l in s.sketchCurves.sketchLines]})
    info.append(item)
with open(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\fusion_revf_details.json','w') as f: json.dump(info,f)
app.log('ME315 detailed geometry saved.')
