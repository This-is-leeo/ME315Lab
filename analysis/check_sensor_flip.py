import adsk.core, adsk.fusion, json, traceback
app=adsk.core.Application.get()
design=adsk.fusion.Design.cast(app.activeProduct)
root=design.rootComponent
occ=next(o for o in root.occurrences if o.component.name.startswith('Load cell - inverted'))
data={'matrix':occ.transform2.asArray(),'grounded':occ.isGrounded,'joints':[],'rigid_groups':[], 'snapshots':design.snapshots.count,'pending':design.snapshots.hasPendingSnapshot}
for j in root.joints:
    data['joints'].append({'name':j.name,'a':j.occurrenceOne.name if j.occurrenceOne else None,'b':j.occurrenceTwo.name if j.occurrenceTwo else None})
for g in root.rigidGroups:
    data['rigid_groups'].append({'name':g.name,'occurrences':[o.name for o in g.occurrences]})
with open(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_RevF\sensor_flip_check.json','w') as f:json.dump(data,f,indent=2)
app.log('Sensor transform check saved')
