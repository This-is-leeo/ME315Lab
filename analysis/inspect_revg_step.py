from pathlib import Path
import re,collections,json
p=Path(__file__).resolve().parents[1]/'results/ME315_RevF/ME315_Contact_Rig_V2_RevF.step'
t=p.read_text(); e={int(n):s for n,s in re.findall(r'#(\d+)\s*=\s*(.*?);',t,re.S)}
print(collections.Counter(re.match(r'\w+',v).group() if re.match(r'\w+',v) else 'COMPLEX' for v in e.values()))
for n,s in e.items():
 if any(s.startswith(k) for k in ['PRODUCT(','MANIFOLD_SOLID_BREP(','ADVANCED_BREP_SHAPE_REPRESENTATION(','SHAPE_REPRESENTATION(','SHAPE_DEFINITION_REPRESENTATION(']):print(n,s.replace('\n',''))
