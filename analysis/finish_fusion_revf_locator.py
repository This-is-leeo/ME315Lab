import adsk.core, adsk.fusion, os, math, traceback
app=adsk.core.Application.get()
design=adsk.fusion.Design.cast(app.activeProduct)
root=design.rootComponent
out=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_RevF'
try:
    occ=next(o for o in root.occurrences if o.component.name.startswith('Rev F upper'))
    c=occ.component
    if not any(f.name=='Cable fitting clearance - 7 mm wide' for f in c.features):
        sketch=c.sketches.add(c.xYConstructionPlane)
        sketch.name='Cable fitting clearance for inverted load cell'
        sketch.sketchCurves.sketchLines.addTwoPointRectangle(adsk.core.Point3D.create(-.35,-1.7,0),adsk.core.Point3D.create(.35,-1.15,0))
        inp=c.features.extrudeFeatures.createInput(sketch.profiles.item(0),adsk.fusion.FeatureOperations.CutFeatureOperation)
        inp.setDistanceExtent(False,adsk.core.ValueInput.createByString('sheet_thickness'))
        feature=c.features.extrudeFeatures.add(inp)
        feature.name='Cable fitting clearance - 7 mm wide'
        sketch.isVisible=False
    design.computeAll()
    # Replace only the upper plate's DXF, extracting its final outline including the circular arc.
    body=c.bRepBodies.item(0)
    face=max([f for f in body.faces if isinstance(f.geometry,adsk.core.Plane) and abs(f.geometry.normal.z)>.99],key=lambda f:f.area)
    data=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','1','9','$MEASUREMENT','70','0','0','ENDSEC','0','SECTION','2','ENTITIES']
    def add(*v):data.extend(str(x) for x in v)
    def flat(p):return [p.x/2.54,p.y/2.54]
    for loop in face.loops:
        for edge in loop.edges:
            g=edge.geometry
            if isinstance(g,adsk.core.Line3D):
                p,q=flat(edge.startVertex.geometry),flat(edge.endVertex.geometry)
                add(0,'LINE',8,'CUT',10,p[0],20,p[1],30,0,11,q[0],21,q[1],31,0)
            elif isinstance(g,adsk.core.Circle3D):
                p=flat(g.center)
                add(0,'CIRCLE',8,'CUT',10,p[0],20,p[1],30,0,40,g.radius/2.54)
            elif isinstance(g,adsk.core.Arc3D):
                p=flat(g.center)
                ok,t0,t1=edge.evaluator.getParameterExtents()
                ok,start=edge.evaluator.getPointAtParameter(t0)
                ok,end=edge.evaluator.getPointAtParameter(t1)
                ok,mid=edge.evaluator.getPointAtParameter((t0+t1)/2)
                def angle(pt):return math.degrees(math.atan2(pt.y-g.center.y,pt.x-g.center.x))%360
                a,b,m=angle(start),angle(end),angle(mid)
                if (m-a)%360>(b-a)%360:a,b=b,a
                add(0,'ARC',8,'CUT',10,p[0],20,p[1],30,0,40,g.radius/2.54,50,a,51,b)
            else:raise RuntimeError('Unsupported edge '+g.objectType)
    add(0,'ENDSEC',0,'EOF')
    path=os.path.join(out,'DXF_inches','Rev_F_upper_rectangular_locator_plate_-_diameter_25_4.dxf')
    with open(path,'w',newline='\n') as f:f.write('\n'.join(data)+'\n')
    exec(open(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\analysis\fix_fusion_revf_flip.py').read())
except:
    with open(os.path.join(out,'locator_error.txt'),'w') as f:f.write(traceback.format_exc())
    app.log(traceback.format_exc())
