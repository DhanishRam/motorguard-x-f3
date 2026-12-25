"""Reimport the STEP with Open Cascade independent of the live editor."""
import sys,json,site
from pathlib import Path
d=json.loads((Path(sys.argv[1]).resolve().parent/'engineering/board.json').read_text())
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.IFSelect import IFSelect_RetDone
reader=STEPControl_Reader()
assert reader.ReadFile(str(Path(sys.argv[1]).resolve()))==IFSelect_RetDone
reader.TransferRoots()
shape=reader.OneShape()
def bounds(shape):
 b=Bnd_Box();BRepBndLib.AddOptimal_s(shape,b,False,False)
 return [round(x,4) for p in [b.CornerMin(),b.CornerMax()] for x in [p.X(),p.Y(),p.Z()]]
exp=TopExp_Explorer(shape,TopAbs_SOLID);sizes=[];bad=[]
while exp.More():
 s=exp.Current();lo=bounds(s)
 if not BRepCheck_Analyzer(s).IsValid():bad.append(len(sizes))
 sizes.append([round(b-a,4) for a,b in zip(lo[:3],lo[3:])]);exp.Next()
print('STEP solid instances:',len(sizes))
print('Invalid solids:',len(bad))
print('Assembly bounds (mm):',bounds(shape))
print('Largest solids (mm):',sorted(sizes,reverse=True)[:4])
assert not bad and len(sizes)==1+len(d['bodies'])+sum(1+int(a['d']>0) for a in d['pads'].values())
assert any(abs(w-d['W'])<.005 and abs(h-d['H'])<.005 and abs(t-1.6)<.001 for w,h,t in sizes)
assert bounds(shape)==[0,0,0,d['W'],d['H'],round(1.6+max(a['z']+a['t'] for a in d['bodies']),4)]


