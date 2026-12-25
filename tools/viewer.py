import json,csv
from pathlib import Path
root=Path(__file__).resolve().parents[1]
boards={}
for k in ['S1','T3','RX']:
 p=root/'CAD'/('MGX-'+k+'-F3')/'engineering'
 d=json.loads((p/'board.json').read_text())
 d['bom']={v['ref']:v for v in csv.DictReader((p/'BOM.csv').open())}
 d['pins']=list(csv.DictReader((p/'connections.csv').open()))
 assert d['bom'].keys()==d['parts'].keys()
 boards[k]=d
(root/'Board-explorer.html').write_text((root/'tools/viewer.template').read_text(encoding='utf-8-sig').replace('DATA_HERE',json.dumps(boards)),encoding='utf8')
