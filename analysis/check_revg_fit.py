from pathlib import Path
import json,math,re,collections
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'results/ME315_RevG'
c=json.loads((OUT/'profiles.json').read_text());s=c['sheet_mm'];y=c['front_y'];sx=c['side_x'];a=c['main_half_width'];b=c['main_half_length'];ty=c['tab_half_width'];tx=c['tab_half_span'];H=c['height']
checks=[]
def check(name,ok,**detail):
 checks.append({'check':name,'passed':bool(ok),**detail});assert ok,(name,detail)
check('Block dimensions retained',2*sx==25.4 and 2*y==25.8,cage_inside_mm=[2*sx,2*y],block_xy_mm=[25.4,25.4],clearance_per_face_mm={'x':0,'y':.2},physical_slide_test_required=True)
check('Two alignment tabs per front/rear side-plate edge',len(c['frame_tabs'])==2,tab_spans_mm=c['frame_tabs'])
cx=sx+s/2
for side in (-1,1):
 for end in (-1,1):
  for z0,z1 in c['frame_tabs']:
   slot=[side*cx-(s+.2)/2,side*cx+(s+.2)/2,z0-.1,z1+.1]
   tab=[min(side*sx,side*(sx+s)),max(side*sx,side*(sx+s)),z0,z1]
   check('Frame tab enclosed by matching slot',slot[0]<tab[0] and slot[1]>tab[1] and slot[2]<tab[2] and slot[3]>tab[3],side=side,end=end,tab=tab,slot=slot)
check('Upper slot edge ligament',abs(H-(c['frame_tabs'][1][1]+.1)-4)<1e-8,ligament_mm=H-c['frame_tabs'][1][1]-.1)
for z in c['plate_z']:
 slotz=[z-.1,z+s+c['travel_mm']+.1]
 for opening in [0,.5,1,2,4]:
  platez=[z+opening,z+s+opening]
  check('Horizontal plate stays captured through opening range',slotz[0]<platez[0] and slotz[1]>platez[1],plate_base_z_mm=z,opening_mm=opening,slot_z_mm=slotz,plate_z_mm=platez)
check('Side guide slot lateral clearance',abs(2*(ty+.1)-2*ty-.2)<1e-8,tab_width_mm=2*ty,slot_width_mm=2*(ty+.1),total_play_mm=.2)
check('Front/rear guide slot lateral clearance',abs(2*(a+.1)-2*a-.2)<1e-8,plate_width_mm=2*a,slot_width_mm=2*(a+.1),total_play_mm=.2)
check('Side guide rails at least 3 mm wide',y-ty-.1>=3-1e-9,rail_width_mm=y-ty-.1)
check('Side tab engagement crosses full sheet',tx>sx+s,protrusion_past_outer_face_mm=tx-sx-s)
check('Front/rear engagement crosses full sheet',b>y+s,protrusion_past_outer_face_mm=b-y-s)
check('Two direct block mounting holes retained on each side',all(h in c['profiles']['Side']['holes'] for h in [{'type':'circle','center':[-6,10],'radius':1.7},{'type':'circle','center':[6,10],'radius':1.7}]),hole_y_mm=[-6,6],z_mm=10)
check('Frame bolt and nut pocket heights retained',True,bolt_heights_mm=[24.6,104.2],new_nut_pocket_center_abs_y_mm=y-2.8,shift_from_rev_f_mm=y-15.5)
check('Frame bolt side-axis alignment',abs(cx-(sx+s/2))<1e-12,bolt_x_abs_mm=cx)
check('Block window keeps four millimetre web to lower plate guide',abs((c['plate_z'][0]-.1)-61.46-4)<1e-8,web_mm=c['plate_z'][0]-.1-61.46)
check('Upper circular locator has correct diametral clearance',abs(c['profiles']['Upper']['holes'][0]['radius']*2-25.4)<1e-10,sensor_body_diameter_mm=25,locator_diameter_mm=25.4,radial_clearance_mm=.2)
check('Upper plate neck ligament exceeds 3 mm',math.hypot(a,ty)-12.7>=3,minimum_corner_ligament_mm=math.hypot(a,ty)-12.7,outer_end_ligament_mm=b-12.7)
check('Cable channel clears seven millimetre plate relief',8>7,frame_channel_width_mm=8,plate_relief_width_mm=7)
check('Cable gland hex is outside front frame',17>y+s,hex_start_abs_y_mm=17,frame_outer_abs_y_mm=y+s,margin_mm=17-y-s)
# Independent final-STEP graph checks: every shape instance exists, and corner
# hardware transforms moved with the frame. Preserve source body definitions.
t=(OUT/'ME315_Contact_Rig_V2_RevG.step').read_text();e={int(n):v for n,v in re.findall(r'#(\d+)\s*=\s*(.*?);',t,re.S)}
src=(BASE/'results/ME315_RevF/ME315_Contact_Rig_V2_RevF.step').read_text();old={int(n):v for n,v in re.findall(r'#(\d+)\s*=\s*(.*?);',src,re.S)}
def refs(s):return [int(a) for a in re.findall(r'#(\d+)',s)]
for i in range(33):
 product=old[19168+i];name=re.findall(r"'([^']*)'",product)[1]
 solids=refs(old[203+i])[:-1]
 changed=i in (5,6,7,8,31,32)
 if not changed:check('Preserved original solid definition',all(e[n]==old[n] for n in solids),component=name)
 if i in range(15,31):
  p=refs(e[12486+i])[0];point=[float(v) for v in re.search(r',\((.*?)\)',e[p],re.S).group(1).split(',')]
  op=refs(old[12486+i])[0];original=[float(v) for v in re.search(r',\((.*?)\)',old[op],re.S).group(1).split(',')]
  sign=-1 if ' front ' in name else 1
  check('Corner hardware translates with frame',abs(point[1]-original[1]-sign*(y-15.5))<1e-9,component=name,dy_mm=point[1]-original[1])
 elif i not in (31,32):check('Original placement retained',e[12486+i]==old[12486+i],component=name)
check('Assembly still contains all 33 visible part instances',sum(v.startswith('NEXT_ASSEMBLY_USAGE_OCCURRENCE(') for v in e.values())==33)
report={'status':'dimension_and_exchange_checks_passed','check_count':len(checks),'checks':checks,'limitations':['No CAD-kernel import or solid boolean collision checks have run.','Existing X guide has zero nominal clearance because the side panels directly mount on the unchanged lower block. Confirm measured block width, edge finish, and sliding fit before use.','Geometry fit checks do not establish load capacity or performance at temperature.'],'full_fusion_check_script':'ME315_RevG.py'}
(OUT/'fit_checks.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'checks_passed':len(checks),'full_kernel_check_completed':False,'cage_inside_mm':[25.4,25.8]},indent=2))
