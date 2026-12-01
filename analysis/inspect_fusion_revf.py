import adsk.core, adsk.fusion, json, traceback, os

out = r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\fusion_revf_inspection.json'
try:
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    def xyz(p): return [round(p.x*10,6),round(p.y*10,6),round(p.z*10,6)]
    def box(b): return [xyz(b.minPoint),xyz(b.maxPoint)]
    info = {'document':app.activeDocument.name,'root':design.rootComponent.name,'components':[], 'parameters':[]}
    for p in design.userParameters:
        info['parameters'].append({'name':p.name,'expression':p.expression})
    for occ in design.rootComponent.allOccurrences:
        if not occ.component.name.startswith(('Rev F','Load cell - inverted','Upper aluminum')): continue
        c=occ.component
        d={'name':occ.name,'component':c.name,'bbox':box(occ.boundingBox),'transform':occ.transform2.asArray(),'bodies':[], 'sketches':[], 'features':[]}
        for b in c.bRepBodies:
            d['bodies'].append({'name':b.name,'bbox':box(b.boundingBox),'volume_mm3':b.volume*1000})
        for s in c.sketches:
            d['sketches'].append({'name':s.name,'lines':s.sketchCurves.sketchLines.count,'circles':s.sketchCurves.sketchCircles.count})
        for f in c.features:
            d['features'].append({'name':f.name,'type':f.objectType,'health':int(f.healthState)})
        info['components'].append(d)
    with open(out,'w') as f: json.dump(info,f,indent=2)
    app.log('ME315 inspection saved: '+out)
except:
    with open(out,'w') as f: f.write(traceback.format_exc())
