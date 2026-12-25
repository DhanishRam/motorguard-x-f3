"""Reconstruct nets from native Altium SchDoc pin tips, wires, junctions and labels.
Only for our single sheet orthogonal wiring style. Does not emulate Altium ERC."""
from collections import defaultdict
def sheetgraph(sheet,records,params,olefile):
 with olefile.OleFileIO(sheet) as doc:
  rr=[params(b) for b, in records(doc.openstream("FileHeader").read())][1:]
 def pt(item):return int(item['LOCATION.X']),int(item['LOCATION.Y'])
 refs={int(item['OWNERINDEX']):item['TEXT'] for item in rr if item.get('RECORD')=='34'}
 links=defaultdict(set);wires=[];pins={};names={};labels=defaultdict(set);taps=set();fp={}
 for i,item in enumerate(rr):
  k=item.get('RECORD')
  if k=='45' and item['MODELTYPE']=='PCBLIB':
   model=rr[int(item['OWNERINDEX'])]
   fp[refs[int(model['OWNERINDEX'])]]=item['MODELNAME']
  if k=='2':
   x,y=pt(item);l=int(item['PINLENGTH']);d=int(item['PINCONGLOMERATE'])%4
   key=refs[int(item['OWNERINDEX'])],item['DESIGNATOR']
   assert key not in pins
   pins[key]=x+[l,0,-l,0][d],y+[0,l,0,-l][d]
   names[key]=item.get('NAME','')
  if k=='27':
   ps=[(int(item['X'+str(j)]),int(item['Y'+str(j)])) for j in range(1,1+int(item['LOCATIONCOUNT']))]
   for a,b in zip(ps,ps[1:]):
    assert a[0]==b[0] or a[1]==b[1]
    wires.append((a,b));links[a].add(b);links[b].add(a)
  if k=='25':labels[pt(item)].add(item['TEXT'])
  if k=='29':taps.add(pt(item))
 points=set(links)|set(pins.values())|set(labels)|taps
 for a,b in wires:
  lo,hi=sorted((a,b))
  for p in points:
   if lo[0]<=p[0]<=hi[0] and lo[1]<=p[1]<=hi[1]:
    links[a].add(p);links[p].add(a)
 nets={};seen=set()
 for p in points:
  if p in seen:continue
  q=[p];island=set()
  while q:
   t=q.pop()
   if t in island:continue
   island.add(t);q.extend(links[t]-island)
  seen.update(island)
  ns=set().union(*(labels[t] for t in island))
  terminals=[k for k,v in pins.items() if v in island]
  assert len(ns)<=1,(ns,terminals)
  assert (len(terminals)>=1 and len(ns)==1) or (len(terminals)==1 and len(island)==1 and not ns),(ns,terminals,island)
  for key in terminals:nets[key]=next(iter(ns),None)
 assert len(nets)==len(pins)
 assert len(fp)==len(refs)
 return nets,fp,names

