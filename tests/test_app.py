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
