import json,subprocess,os
from pathlib import Path
import pcbnew as p
if os.name=='posix':
 import resource
 resource.setrlimit(resource.RLIMIT_FSIZE,(64000000,64000000))
 resource.setrlimit(resource.RLIMIT_CPU,(100,105))
mm=p.ToMM
def xy(v):return [mm(v.x),mm(v.y)]
def run(*args):
 r=subprocess.run(args,capture_output=True,timeout=90)
 if r.returncode:raise ValueError((r.stderr+r.stdout).decode(errors='replace')[-500:] or 'Tool failed')
def cli(*args):run('kicad-cli','pcb',*args,'board.kicad_pcb')
file=Path('board.kicad_pcb')
def main(q):
 raw=q['board']
 if not raw.lstrip().startswith('(kicad_pcb') or '\0' in raw:raise ValueError('Expected a KiCad PCB')
 file.write_text(raw,encoding='utf8')
 b=p.LoadBoard(str(file))
 if not b:raise ValueError('Invalid PCB')
 action=q.get('action','inspect')
 if action!='inspect':raise ValueError('Unknown operation')
 cli('drc','--format','json','-o','report.json')
 report=json.loads(Path('report.json').read_bytes())
 box=b.GetBoardEdgesBoundingBox()
 if box.GetWidth()<=0:raise ValueError('Missing board outline')
 def part(f):
  return dict(ref=f.GetReference(),value=f.GetValue(),at=xy(f.GetPosition()),angle=f.GetOrientationDegrees(),locked=f.IsLocked(),name=f.GetFPID().GetLibItemName().__str__(),pads=[dict(at=xy(a.GetPosition()),size=xy(a.GetSize()),hole=mm(a.GetDrillSize().x),num=a.GetNumber(),net=a.GetNetname(),angle=a.GetOrientationDegrees(),layer='both' if a.IsOnLayer(p.F_Cu) and a.IsOnLayer(p.B_Cu) else 'F.Cu' if a.IsOnLayer(p.F_Cu) else 'B.Cu') for a in f.Pads()])
 return dict(board=raw,report=report,box=xy(box.GetOrigin())+xy(box.GetSize()),parts=[part(f) for f in b.GetFootprints()],layers=[b.GetLayerName(i) for i in [p.F_Cu,*[getattr(p,'In%d_Cu'%i) for i in range(1,b.GetCopperLayerCount()-1)],p.B_Cu]],tracks=[dict(a=xy(t.GetStart()),z=xy(t.GetEnd()),width=mm(t.GetWidth()),layer=t.GetLayerName(),hole=mm(t.GetDrillValue()) if isinstance(t,p.PCB_VIA) else 0,net=t.GetNetname()) for t in b.GetTracks()])
if __name__=='__main__':
 try:result=main(json.loads(Path('input.json').read_bytes()))
 except Exception as e:result=dict(error=str(e)[:600])
 Path('result.json').write_text(json.dumps(result))
