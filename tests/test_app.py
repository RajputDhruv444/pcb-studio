from fastapi.testclient import TestClient
from app import app,root
client=TestClient(app)
board=(root/'examples/bridge.kicad_pcb').read_text()
def call(raw=board,**kwargs):
 data=client.post('/api',json=dict(board=raw,**kwargs)).json()
 assert 'parts' in data,data
 return data
def test_import():
 d=call()
 assert d['board']==board and len(d['parts'])==2 and len(d['report']['unconnected_items'])==1
 assert client.post('/api',json={'board':'../bad'}).json()['error']
import pytest
@pytest.mark.parametrize('count',[1,2,4,6,8])
def test_route(count):
 d=call(action='route',count=count)
 assert len(d['layers'])==max(count,2)
 assert not d['report']['violations'] and not d['report']['unconnected_items']
 assert d['tracks'] and all(t['width']==(.8 if t['hole'] else .4) and t['net']=='SIGNAL' for t in d['tracks']),d['tracks']
 if count==1:assert all(t['layer']=='F.Cu' and not t['hole'] for t in d['tracks'])
 assert sorted(p['at'] for p in d['parts'])==[[55,62],[85,62]]
