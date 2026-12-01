import adsk.core,adsk.fusion,os,json
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revb'
os.makedirs(OUT,exist_ok=True)
app=adsk.core.Application.get()
d=next(d for d in app.documents if d.name=='ME315 Contact Rig V2')
des=adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType'))
ex=des.exportManager
ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'V2_before_revision.f3d')))
info={'name':d.name,'intent':des.designIntent,'parameters':[(p.name,p.expression) for p in des.userParameters],'parts':[]}
for o in des.rootComponent.occurrences:
    c=o.component
    info['parts'].append({'name':c.name,'volume_mm3':sum(b.volume*1000 for b in c.bRepBodies),'body_count':c.bRepBodies.count,'visible':o.isLightBulbOn,'transform':o.transform2.asArray(),'features':[(f.name,f.objectType) for f in c.features]})
with open(os.path.join(OUT,'current_model.json'),'w') as h: json.dump(info,h,indent=2)
print('CURRENT_V2_BACKED_UP',len(info['parts']))
