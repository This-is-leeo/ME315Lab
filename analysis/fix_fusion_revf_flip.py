import adsk.core, adsk.fusion, math, os, json, traceback
app=adsk.core.Application.get()
design=adsk.fusion.Design.cast(app.activeProduct)
root=design.rootComponent
out=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_RevF'
try:
    sensor=next(o for o in root.occurrences if o.component.name.startswith('Load cell - inverted'))
    lower=next(o for o in root.occurrences if o.component.name.startswith('Rev F lower'))
    for group in list(root.rigidGroups):
        if any(o==sensor for o in group.occurrences):
            keep=adsk.core.ObjectCollection.create()
            for o in group.occurrences:
                if o!=sensor: keep.add(o)
            group.deleteMe()
            keep.add(lower)
            newgroup=root.rigidGroups.add(keep,False)
            newgroup.name='Upper block, specimen, and support plate - sensor free'
    matrix=adsk.core.Matrix3D.create()
    matrix.setToRotation(math.pi,adsk.core.Vector3D.create(1,0,0),adsk.core.Point3D.create(0,0,0))
    matrix.translation=adsk.core.Vector3D.create(0,0,8.51475)
    sensor.transform2=matrix
    if design.snapshots.hasPendingSnapshot: design.snapshots.add()
    design.computeAll()
    actual=sensor.transform2.asArray()
    assert abs(actual[10]+1)<1e-8, 'Sensor orientation still constrained'
    assert abs(actual[11]-8.51475)<1e-8
    # Exact interference validation repeated after the persisted flip.
    manager=adsk.fusion.TemporaryBRepManager.get()
    changed=[o for o in root.occurrences if o.component.name.startswith(('Rev F lower','Rev F upper','Load cell - inverted'))]
    collisions=[]
    done=set()
    for a in changed:
        for b in root.allOccurrences:
            if not b.isVisible or a==b: continue
            key=tuple(sorted((a.fullPathName,b.fullPathName)))
            if key in done: continue
            done.add(key)
            for ba in a.component.bRepBodies:
                for bb in b.component.bRepBodies:
                    ta,tb=manager.copy(ba),manager.copy(bb)
                    manager.transform(ta,a.transform2)
                    manager.transform(tb,b.transform2)
                    if not ta.boundingBox.intersects(tb.boundingBox): continue
                    if manager.booleanOperation(ta,tb,adsk.fusion.BooleanTypes.IntersectionBooleanType) and ta.volume*1000>.01:
                        collisions.append({'a':a.name,'b':b.name,'volume_mm3':ta.volume*1000})
    health=[{'part':o.name,'feature':f.name,'message':f.errorOrWarningMessage} for o in root.allOccurrences for f in o.component.features if f.healthState!=adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    with open(os.path.join(out,'flip_validation.json'),'w') as f:json.dump({'status':'success' if not collisions and not health else 'failed','matrix':actual,'interferences':collisions,'feature_warnings':health},f,indent=2)
    assert not collisions and not health
    exec(open(os.path.join(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab','analysis','export_fusion_revf.py')).read())
    app.log('Sensor inversion verified after recompute; exports refreshed.')
except:
    with open(os.path.join(out,'flip_error.txt'),'w') as f:f.write(traceback.format_exc())
    app.log(traceback.format_exc())
