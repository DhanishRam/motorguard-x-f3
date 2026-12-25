from screens_io import *
import json
data={k:read('reports/'+k) for k in ('Boards','Fixture','Motors','Traceability','Costs','Risks','Tests','Power','Score','CAM','Burst-grid','Gaps','Reserve-replay','OEM-crosscheck','Measurement','Stop-comparison','Stop-residual','Cut-sets','Start-status','Endurance','Portfolio')}
data['stagger']=read('manufacturing/RX-staggered')
data['yields']=[x for x in read('manufacturing/Yield') if x['Scope']=='All three' and x['Good_sets']=='100']
data['foil']=[]
groups=collections.defaultdict(list)
for x in read('manufacturing/Stencil'):groups[x['Board'],x['Foil_um'],x['Inset_per_edge_um']].append(x)
for (b,t,i),g in groups.items():
 worst=min(g,key=lambda x:float(x['Area_ratio']))
 data['foil'].append(dict(Board=b,Foil=t,Inset=i,Low=worst['Area_ratio'],Pattern=worst['Pattern'],Total=len(g),Fail=sum(x['Screen']=='Review' for x in g)))
data['Geometry']={}
for b in ['S1','T3','RX']:
 a=json.loads(Path('CAD/MGX-'+b+'-F3/engineering/board.json').read_text())
 data['Geometry'][b]=a
Path('Dashboard.html').write_text(Path('tools/dashboard.template').read_text().replace('DATA_HERE',json.dumps(data,ensure_ascii=False).replace('</','<\\/')),encoding='utf8')
