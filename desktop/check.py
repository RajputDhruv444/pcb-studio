"""Exercise the packaged worker with only its shipped Python and CAD tools."""
import json, os, subprocess,tempfile, sys, base64
from pathlib import Path
root=Path(sys.argv[1]).resolve()
bin=root/'cad'/'bin'
env=dict(os.environ,PATH=str(bin)+';'+os.environ['SystemRoot']+'\\System32',PYTHONPATH=str(root/'worker'),PCB_HOME=str(root/'worker'),PCB_ROUTER=str(root/'router'/'freerouting-cli.exe'),KICAD9_DATA=str(root/'cad/share/kicad'),KICAD9_FOOTPRINT_DIR=str(root/'cad/share/kicad/footprints'),KICAD9_SYMBOL_DIR=str(root/'cad/share/kicad/symbols'))
env.pop('PYTHONHOME',None)
def call(**request):
 with tempfile.TemporaryDirectory() as name:
  path=Path(name)
  (path/'input.json').write_text(json.dumps(request))
  subprocess.run([str(bin/'python.exe'),'-s','-X','utf8',str(root/'worker/engine.py')],cwd=name,env=env,check=True,timeout=120)
  data=json.loads((path/'result.json').read_bytes())
  if 'error' in data:raise ValueError(data['error'])
  return data
assert len(call(action='library',key='Timer:NE555P')['pads'])==8
raw=(root/'ui/examples/bridge.kicad_pcb').read_text()
assert call(board=raw)['report']['unconnected_items']
for n in (1,2,4,6,8):
 result=call(board=raw,action='route',count=n)
 assert len(result['layers'])==max(n,2) and result['tracks'] and not result['report']['unconnected_items']
 assert not any(i['severity']=='error' for i in result['report']['violations'])
 if n==1:assert all(t['layer']=='F.Cu' and not t['hole'] for t in result['tracks'])
assert base64.b64decode(call(board=result['board'],action='pdf')['download']).startswith(b'%PDF')
