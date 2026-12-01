"""Create Rev F from the active Rev E design; run inside Fusion's Python console."""
import adsk.core, adsk.fusion, json, math, os, traceback

BASE = r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab'
OUT = os.path.join(BASE, 'results', 'ME315_RevF')
os.makedirs(OUT, exist_ok=True)
STATUS = os.path.join(OUT, 'build_status.json')

def run():
    app = adsk.core.Application.get()
    source_doc = next(d for d in app.documents if 'Rev E' in d.name)
    # Preserve the complete open state, including existing unsaved work.
    backup = os.path.join(OUT, 'ME315_RevE_before_update.f3d')
    folder = source_doc.dataFile.parentFolder if source_doc.dataFile else None
    if app.activeDocument.name=='ME315 Contact Rig V2 Rev F' and not app.activeDocument.dataFile:
        doc=app.activeDocument
    else:
        if app.activeDocument != source_doc or os.path.exists(backup):
            raise RuntimeError('Expected Rev E with no previous backup; inspect before rerunning.')
        source_design = adsk.fusion.Design.cast(app.activeProduct)
        assert source_design.exportManager.execute(source_design.exportManager.createFusionArchiveExportOptions(backup))
        doc = app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(backup))
    if not doc: raise RuntimeError('Could not open independent working copy.')
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    doc.name = 'ME315 Contact Rig V2 Rev F'
    def occurrence(prefix):
        matches = [o for o in root.occurrences if o.component.name.startswith(prefix)]
        if len(matches) != 1: raise RuntimeError('Expected one component: '+prefix)
        return matches[0]
    old_lower = occurrence('Load-cell mounting plate')
    old_upper = occurrence('Sliding press plate')
    sensor = occurrence('Existing load cell')
    thickness = 1.5875
    block_top = 65.56
    sensor_bottom = block_top + thickness
    sensor_top = sensor_bottom + 18.0
    # Main rectangle fits the existing front/rear opening (25.0 mm).
    # Tabs enter the existing side openings (21.4 mm wide).
    a, b, tab_x, tab_y = 12.45, 16.5, 16.7, 8.9259818305
    outline = [(-a,-b),(a,-b),(a,-tab_y),(tab_x,-tab_y),
               (tab_x,tab_y),(a,tab_y),(a,b),(-a,b),
               (-a,tab_y),(-tab_x,tab_y),(-tab_x,-tab_y),(-a,-tab_y)]
    params = design.userParameters
    for name, value, comment in [
        ('revF_locator_diameter','25.4 mm','25 mm sensor body plus 0.4 mm diametral clearance'),
        ('revF_plate_main_width','24.9 mm','Fits existing 25.0 mm front/rear window'),
        ('revF_plate_main_length','33 mm','Main rectangle length'),
        ('revF_plate_tab_span','33.4 mm','Overall span across side tabs')]:
        if not params.itemByName(name): params.add(name,adsk.core.ValueInput.createByString(value),'mm',comment)
    def make_plate(name, z, locator=False):
        matrix = adsk.core.Matrix3D.create()
        matrix.translation = adsk.core.Vector3D.create(0,0,z/10)
        occ = root.occurrences.addNewComponent(matrix)
        c = occ.component
        c.name = name
        sketch = c.sketches.add(c.xYConstructionPlane)
        sketch.name = 'Rev F rectangular outline with two guide tabs'
        for i, p in enumerate(outline):
            q=outline[(i+1)%len(outline)]
            line=sketch.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(p[0]/10,p[1]/10,0),adsk.core.Point3D.create(q[0]/10,q[1]/10,0))
            line.isFixed=True
        if locator:
            circle=sketch.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0,0,0),1.27)
            circle.isFixed=True
        profiles = list(sketch.profiles)
        profile = next(p for p in profiles if p.profileLoops.count==2) if locator else profiles[0]
        inp = c.features.extrudeFeatures.createInput(profile,adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        inp.setDistanceExtent(False,adsk.core.ValueInput.createByString('sheet_thickness'))
        feature=c.features.extrudeFeatures.add(inp)
        feature.name = 'Rev F plate - 1-16 inch aluminum'
        feature.bodies.item(0).name = 'Upper circular locator plate' if locator else 'Lower solid support plate'
        try: feature.bodies.item(0).material = old_lower.component.bRepBodies.item(0).material
        except: pass
        sketch.isVisible=False
        return occ
    lower=make_plate('Rev F lower rectangular support plate - no screw holes',block_top)
    upper=make_plate('Rev F upper rectangular locator plate - diameter 25.4',sensor_top-thickness,True)
    # Rx(180 deg): former upper flange faces downward; cable stays on -Y.
    matrix=adsk.core.Matrix3D.create()
    matrix.setToRotation(math.pi,adsk.core.Vector3D.create(1,0,0),adsk.core.Point3D.create(0,0,0))
    matrix.translation=adsk.core.Vector3D.create(0,0,sensor_top/10)
    sensor.transform2=matrix
    sensor.component.name='Load cell - inverted - screwless locating'
    old_upper.deleteMe()
    old_lower.deleteMe()
    if design.snapshots.hasPendingSnapshot: design.snapshots.add()
    design.computeAll()
    # Check actual solids, rather than inflated occurrence bounding boxes.
    manager=adsk.fusion.TemporaryBRepManager.get()
    collisions=[]
    def worldbody(occ,body):
        temp=manager.copy(body)
        manager.transform(temp,occ.transform2)
        return temp
    checks=[lower,upper,sensor]
    pairs=set()
    for changed in checks:
        for other in root.allOccurrences:
            if not other.isVisible or changed==other: continue
            key=tuple(sorted((changed.fullPathName,other.fullPathName)))
            if key in pairs: continue
            pairs.add(key)
            for b1 in changed.component.bRepBodies:
                for b2 in other.component.bRepBodies:
                    t1,t2=worldbody(changed,b1),worldbody(other,b2)
                    if not t1.boundingBox.intersects(t2.boundingBox): continue
                    if manager.booleanOperation(t1,t2,adsk.fusion.BooleanTypes.IntersectionBooleanType):
                        volume=t1.volume*1000
                        if volume>0.01: collisions.append({'a':changed.name,'b':other.name,'volume_mm3':volume})
    health=[]
    for occ in root.allOccurrences:
        for feat in occ.component.features:
            if feat.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                health.append({'component':occ.name,'feature':feat.name,'message':feat.errorOrWarningMessage})
    if collisions or health:
        with open(STATUS,'w') as f: json.dump({'status':'validation_failed','interferences':collisions,'feature_warnings':health},f,indent=2)
        raise RuntimeError('Validation failed; see build_status.json. Copy is open for inspection.')
    # Exact inch DXFs from the final solid's planar outline, with no screw holes in either new plate.
    dxf_dir=os.path.join(OUT,'DXF_inches')
    os.makedirs(dxf_dir,exist_ok=True)
    dxf_files=[]
    for occ in root.occurrences:
        name=occ.component.name
        if not ('plate' in name.lower() or 'window frame' in name.lower()): continue
        if not occ.isVisible: continue
        body=occ.component.bRepBodies.item(0)
        bb=body.boundingBox
        extents=[bb.maxPoint.x-bb.minPoint.x,bb.maxPoint.y-bb.minPoint.y,bb.maxPoint.z-bb.minPoint.z]
        normal_axis=min(range(3),key=lambda i:extents[i])
        flat_axes=[i for i in range(3) if i!=normal_axis]
        faces=[face for face in body.faces if isinstance(face.geometry,adsk.core.Plane) and abs(face.geometry.normal.asArray()[normal_axis])>.99]
        face=max(faces,key=lambda face:face.area)
        def flat(point):
            values=point.asArray()
            return [values[i]/2.54 for i in flat_axes]
        data=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','1','9','$MEASUREMENT','70','0','0','ENDSEC','0','SECTION','2','ENTITIES']
        def add(*values): data.extend(str(v) for v in values)
        for loop in face.loops:
            for edge in loop.edges:
                g=edge.geometry
                if isinstance(g,adsk.core.Line3D):
                    p,q=flat(edge.startVertex.geometry),flat(edge.endVertex.geometry)
                    add(0,'LINE',8,'CUT',10,p[0],20,p[1],30,0,11,q[0],21,q[1],31,0)
                elif isinstance(g,adsk.core.Circle3D):
                    center=flat(g.center)
                    add(0,'CIRCLE',8,'CUT',10,center[0],20,center[1],30,0,40,g.radius/2.54)
                else: raise RuntimeError('Unsupported DXF edge '+g.objectType+' in '+name)
        add(0,'ENDSEC',0,'EOF')
        safe=''.join(ch if ch.isalnum() or ch in '-_ ' else '_' for ch in name).replace(' ','_')+'.dxf'
        path=os.path.join(dxf_dir,safe)
        with open(path,'w',newline='\n') as f: f.write('\n'.join(data)+'\n')
        dxf_files.append(safe)
    native=os.path.join(OUT,'ME315_Contact_Rig_V2_RevF.f3d')
    assert design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(native))
    cloud_saved=False
    cloud_error=None
    if folder:
        try: cloud_saved=doc.saveAs('ME315 Contact Rig V2 Rev F',folder,'Rectangular tabbed plates, inverted load cell, upper circular locator, no load-cell mounting screws.','')
        except: cloud_error=traceback.format_exc()
    app.activeViewport.fit()
    result={'status':'success','native_file':native,'dxf_files':dxf_files,'source_unchanged':source_doc.name,
            'cloud_saved':cloud_saved,'cloud_error':cloud_error,'interferences':collisions,'feature_warnings':health,
            'dimensions_mm':{'thickness':thickness,'main_rectangle':[24.9,33.0],'overall_span':33.4,'tab_width':2*tab_y,'locator_diameter':25.4,'sensor_diameter':25.0,'lower_plate_z':[block_top,sensor_bottom],'upper_plate_z':[sensor_top-thickness,sensor_top]}}
    with open(STATUS,'w') as f: json.dump(result,f,indent=2)
    app.log('ME315 REV F COMPLETE: '+native)

try: run()
except:
    with open(os.path.join(OUT,'build_error.txt'),'w') as f: f.write(traceback.format_exc())
    adsk.core.Application.get().log(traceback.format_exc())
