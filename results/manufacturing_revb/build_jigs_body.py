OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\manufacturing_revb'
PD=os.path.join(OUT,'Print_Guides'); os.makedirs(PD,exist_ok=True)
source=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
folder=source.dataFile.parentFolder
doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
design.designType=adsk.fusion.DesignTypes.ParametricDesignType
design.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
root=design.rootComponent
parts=[]; jigs=[]
def cutrect(c,x0,x1,y0,y1,z0,z1,name):
    sk=sketch(c,'z',z0,name); rect(sk,'z',z0,(x0,y0),(x1,y1)); extrude(c,sk,z1-z0,name,cut=True)
def cap(name,w,h,holes,col,row):
    oc,c=newpart(name,matrix(x=col*45,y=row*45))
    # Block seats on z=8; push against the X=0 and Y=0 inner datum walls.
    box(c,-4,w+.3+4,-4,h+.3+4,0,20,'Cap blank')
    cutrect(c,0,w+.3,0,h+.3,8,20,'Open block-locating socket')
    # Two shallow external corner grooves identify the X0/Y0 datum corner.
    cutrect(c,-4,-2,-4,1,17,20,'Datum corner marker')
    for x,y,diam in holes: bore(c,'z',0,(x,y,0),diam,8,'Printed spotting guide - '+str(diam)+' mm')
    color(c,65+col*35,155,160+row*25)
    jigs.append({'file':name,'kind':'block cap','block_face_mm':[w,h],'socket_mm':[w+.3,h+.3],'plate_thickness_mm':8,'socket_depth_mm':12,'holes_mm':holes,'print_bbox_mm':[w+8.3,h+8.3,20]})
    return c
cap('J1_Pin_Seat_Guide',25.4,25.4,[(12.7,12.7,8.25)],0,0)
cap('J2_Four_M3_Holes_Guide',25.4,25.4,[(x,y,2.7) for x in (3.2,22.2) for y in (3.2,22.2)],1,0)
with open(os.path.join(OUT,'checks','source_geometry.json')) as h: src=json.load(h)
up=next(c for c in src['components'] if c['name']=='Upper aluminum block')
relief=[(f['origin_mm'][0]+12.7,f['origin_mm'][1]+12.7,6.0) for f in up['bodies'][0]['cylinders'] if abs(f['diameter_mm']-5.8)<.01]
assert len(relief)==3
cap('J3_Load_Cell_Relief_Guide',25.4,25.4,relief,2,0)
cap('J4_Heater_Bore_Guide',25.4,17.78,[(12.7,4,6.25)],0,1)
cap('J5_Side_M3_Holes_Guide',25.4,17.78,[(4.7,10,2.7),(20.7,10,2.7)],1,1)

oc,c=newpart('J6_Pin_TC_V_Block',matrix(x=90,y=45))
box(c,-14,14,0,32,0,15,'V-block and integral contact-face stop')
cutrect(c,-14,14,3,32,10,15,'Open upper channel; retain end stop')
sk=sketch(c,'y',3,'90 degree V groove')
poly(sk,[(-6,3,10),(0,3,4),(6,3,10)])
extrude(c,sk,-29,'V-groove cut',cut=True)
for x in (-10,10):
    for y in (8,24): bore(c,'z',10,(x,y,10),2.5,-8,'M3 mounting tap pilot - tap after printing')
color(c,85,150,195)
jigs.append({'file':'J6_Pin_TC_V_Block','kind':'pin V block','print_bbox_mm':[28,32,15],'pin_axis_z_mm':4+4*math.sqrt(2),'contact_stop_y_mm':3,'guide_stations_y_mm':[6,11]})

oc,c=newpart('J7_Pin_TC_Guide_Cover',matrix(x=135,y=45))
box(c,-14,14,3,31,0,6,'Cover plate - print this broad face on bed')
for x0,x1 in [(-14,-8),(8,14)]: box(c,x0,x1,3,31,6,10,'Integral mounting foot')
tools=adsk.core.ObjectCollection.create()
for b in list(c.bRepBodies)[1:]: tools.add(b)
ci=c.features.combineFeatures.createInput(c.bRepBodies.item(0),tools); ci.operation=F.JoinFeatureOperation
c.features.combineFeatures.add(ci)
for x in (-10,10):
    for y in (8,24): bore(c,'z',0,(x,y,0),3.4,10,'M3 mounting screw clearance')
for y in (6,11): bore(c,'z',0,(0,y,0),1.7,6,'1.5 mm TC drill spotting guide')
bore(c,'z',0,(0,21,0),2.5,6,'M3 clamp screw tap pilot - tap after printing')
color(c,195,135,75)
jigs.append({'file':'J7_Pin_TC_Guide_Cover','kind':'pin guide cover','print_bbox_mm':[28,28,10],'guide_hole_mm':1.7,'guide_stations_y_mm':[6,11],'assembly':'Invert cover over V block: transform x->-x, z->20-z; feet land at z=10. Pin axis z=9.656854 mm.'})
for oc,c in parts:
    assert c.bRepBodies.count==1,c.name
    assert c.bRepBodies.item(0).isSolid and c.bRepBodies.item(0).isValid,c.name
    c.isOriginFolderLightBulbOn=False
    for p in c.constructionPlanes: p.isLightBulbOn=False
    for s in c.sketches: s.isVisible=False
doc.saveAs('ME315 RevB Drill Guides',folder,'Separate printable spotting guides; not part of hot load-bearing assembly','')
with open(os.path.join(OUT,'checks','jigs.json'),'w') as h: json.dump(jigs,h,indent=2)
print('JIG_GEOMETRY_COMPLETE',len(jigs))
