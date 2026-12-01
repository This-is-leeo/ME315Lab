import adsk.core,adsk.fusion
app=adsk.core.Application.get()
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
doc.activate()
d=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
r=d.rootComponent
for name in ('Left patterned side plate - 1-8 aluminum','Right patterned side plate - 1-8 aluminum'):
    c=next(o.component for o in r.occurrences if o.component.name==name)
    f=next(f for f in c.features.extrudeFeatures if f.operation==adsk.fusion.FeatureOperations.CutFeatureOperation)
    f.timelineObject.rollTo(True)
    f.participantBodies=[c.bRepBodies.item(0)]
    d.timeline.moveToEnd()
slider=next(o.component for o in r.occurrences if o.component.name=='Sliding press plate - 1-8 aluminum')
assert slider.bRepBodies.count==1,slider.bRepBodies.count
assert abs(slider.bRepBodies.item(0).volume*1000-2332.5455)<1e-4
doc.save('Restricted side-window cuts to their own plates; retained complete one-piece slider')
print('SLIDER_RESTORED',slider.bRepBodies.count,slider.bRepBodies.item(0).volume*1000)
