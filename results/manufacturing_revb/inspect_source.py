import adsk.core,adsk.fusion,os,json
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\manufacturing_revb'
app=adsk.core.Application.get()
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
doc.activate(); adsk.doEvents()
d=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
r=d.rootComponent
for folder in ('CAD','source_dxf_mm','Print_Guides','DXF_Inches','Drawings','checks'): os.makedirs(os.path.join(OUT,folder),exist_ok=True)
result={'name':doc.name,'components':[],'source_dxf':[]}
for o in r.occurrences:
    c=o.component
    item={'name':c.name,'visible':o.isVisible,'bodies':[]}
    for b in c.bRepBodies:
        bb=b.boundingBox
        bd={'volume_mm3':b.volume*1000,'min_mm':[bb.minPoint.x*10,bb.minPoint.y*10,bb.minPoint.z*10],'max_mm':[bb.maxPoint.x*10,bb.maxPoint.y*10,bb.maxPoint.z*10],'cylinders':[]}
        for f in b.faces:
            g=f.geometry
            if isinstance(g,adsk.core.Cylinder):
                fb=f.boundingBox
                bd['cylinders'].append({'diameter_mm':g.radius*20,'origin_mm':[g.origin.x*10,g.origin.y*10,g.origin.z*10],'axis':[g.axis.x,g.axis.y,g.axis.z],'min_mm':[fb.minPoint.x*10,fb.minPoint.y*10,fb.minPoint.z*10],'max_mm':[fb.maxPoint.x*10,fb.maxPoint.y*10,fb.maxPoint.z*10]})
        item['bodies'].append(bd)
    result['components'].append(item)
    laser=[s for s in c.sketches if s.name.startswith('LASER CUT')]
    if laser:
        fname={'Left patterned side plate - 1-8 aluminum':'Left_patterned_side_plate','Right patterned side plate - 1-8 aluminum':'Right_patterned_side_plate','Front window frame - 1-8 aluminum':'Front_window_frame','Rear window frame - 1-8 aluminum':'Rear_window_frame','Bottom mounting plate - 1-8 aluminum':'Bottom_mounting_plate'}.get(c.name)
        if fname:
            ok=laser[-1].saveAsDXF(os.path.join(OUT,'source_dxf_mm',fname+'.dxf'))
            result['source_dxf'].append({'part':c.name,'file':fname+'.dxf','ok':ok})
    for needle,fname in [('Laser mounting-plate outline','Load_cell_mounting_plate'),('Laser sliding plate profile','Sliding_press_plate')]:
        sk=next((s for s in c.sketches if s.name.startswith(needle)),None)
        if sk:
            ok=sk.saveAsDXF(os.path.join(OUT,'source_dxf_mm',fname+'.dxf'))
            result['source_dxf'].append({'part':c.name,'file':fname+'.dxf','ok':ok})
with open(os.path.join(OUT,'checks','source_geometry.json'),'w') as f: json.dump(result,f,indent=2)
ex=d.exportManager
assert ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'CAD','ME315_Contact_Rig_V2_RevB.f3d')))
assert ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,'CAD','ME315_Contact_Rig_V2_RevB.step'),r))
print('SOURCE_READY',len(result['components']),len(result['source_dxf']))
