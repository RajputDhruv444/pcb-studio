import React,{useEffect,useState as state} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'
type Point=[number,number]
type Part={ref:string,value:string,at:Point,angle:number,name:string,locked:boolean,pads:{at:Point,size:Point,num:string,net:string,hole:number,layer:string,angle:number}[]}
type Issue={description:string,severity:string,items:{pos:{x:number,y:number},description:string}[]}
type Board={board:string,box:number[],layers:string[],parts:Part[],tracks:{a:Point,z:Point,width:number,hole:number,net:string,layer:string}[],report:{unconnected_items:Issue[],violations:Issue[]}}
function save(name:string,data:string){
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data]));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
function App(){
const [b,set]=state<Board>(),[sel,pick]=state(''),[busy,status]=state(''),[err,error]=state(''),[light,theme]=state(false),[zoom,scale]=state(1),[hidden,hide]=state<string[]>([]),[filter,search]=state(''),[tab,open]=state('Inspect'),[name,title]=state('Signal bridge'),[pan,move]=state<Point>([0,0])
const [last,before]=state<number>()
const ctrl=React.useRef<AbortController|null>(null)
const [op,tool]=state('select'),[kind,choose]=state('Resistor'),[net,label]=state('GND'),[side,flip]=state('F.Cu'),[width,size]=state(.4),[grid,snap]=state(.5),[start,begin]=state<Point>(),[measure,read]=state('')
const past=React.useRef<string[]>([]),future=React.useRef<string[]>([])
function rewind(reverse=false){
const src=reverse?future:past,dst=reverse?past:future
if(!b||busy||!src.current.length)return
dst.current.push(b.board);load(src.current.pop()!,'inspect',{history:true})}
useEffect(()=>{function key(e:KeyboardEvent){if(e.ctrlKey&&e.key==='z'&&!(e.target instanceof HTMLInputElement)){e.preventDefault();rewind(e.shiftKey)}if(e.key==='Escape'){tool('select');begin(undefined)}}window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)})
function edit(op:string,fields={}){if(b&&!busy)load(b.board,'edit',{op,ref:sel,...fields})}
function act(at:Point){
if(op==='add'){const ref=prompt('Unique reference');if(ref)edit(op,{at,kind,ref,value:kind})}
if(op==='move')edit(op,{at})
if(op==='via')edit(op,{at,net})
if(op==='track'||op==='measure'){
if(start){if(op==='track')edit(op,{net,side,width,at:start,end:at})
else read(Math.hypot(start[0]-at[0],start[1]-at[1]).toFixed(3)+' mm')}
begin(start&&op==='measure'?undefined:at)}
}
const pins=b?.parts.flatMap(p=>p.pads.map(a=>({ref:p.ref,pin:a.num,net:a.net})))||[]
async function load(board:string,action='inspect',options={}){
status(action);error('');const c=new AbortController();ctrl.current=c
try{
const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({board,action,...options}),signal:c.signal})
const d=await r.json();if(!r.ok||d.error)throw Error(d.error||d.detail||'Request failed')
if(d.download){const a=document.createElement('a');a.href='data:application/pdf;base64,'+d.download;a.download='artwork.pdf';a.click();return}
if(b&&b.board!==d.board&&!("history" in options)){past.current=[...past.current.slice(-14),b.board];future.current=[]}
set(d);try{localStorage.setItem("pcb.v1",d.board)}catch{error("Local recovery storage full. Save PCB.")}
}catch(e){error(String(e))}finally{status('')}}
useEffect(()=>{const saved=localStorage.getItem("pcb.v1");if(saved){title("Recovered board");load(saved);return}fetch('/examples/bridge.kicad_pcb').then(r=>r.text()).then(s=>load(s))},[])
const [x,y,w,h]=b?.box||[0,0,40,25],f=b?.parts.find(p=>p.ref===sel),issues=b?[...b.report.violations,...b.report.unconnected_items]:[]
const color=(l:string)=>l==='F.Cu'?'#ff8062':l==='B.Cu'?'#56abff':'#b596ff'
return <main className={light?'light':''}>
<header><strong>◈　PCB Studio</strong><span>{name}</span><i/><button onClick={()=>theme(!light)}>◐ Theme</button><label>Import PCB<input hidden type="file" accept=".kicad_pcb" onChange={async e=>{const file=e.target.files?.[0];if(file&&file.size<5000000){title(file.name);load(await file.text());scale(1);move([0,0])}else error('Select a PCB under 5 MB')}}/></label><button className="primary" disabled={!b} onClick={()=>save('studio.kicad_pcb',b!.board)}>↓ Save PCB</button></header>
<aside className="projects">
<h3>Projects</h3><button onClick={()=>{const w=prompt('Width mm','60'),h=prompt('Height mm','40');if(w&&h){title('Untitled');load('','new',{w,h})}}}>＋ Blank board</button>
{['indicator','bridge'].map(k=><button key={k} onClick={async()=>{title(k);load(await (await fetch('/examples/'+k+'.kicad_pcb')).text())}}>{k==='indicator'?'LED indicator':'Signal bridge'}</button>)}
<button disabled={!past.current.length} onClick={()=>rewind()}>↶ Undo</button><button disabled={!future.current.length} onClick={()=>rewind(true)}>↷ Redo</button>
<h3>Copper layers</h3>{b?.layers.map(l=><button key={l} onClick={()=>hide(hidden.includes(l)?hidden.filter(i=>i!==l):[...hidden,l])}><span style={{color:color(l)}}>■</span> {l}<i/>{hidden.includes(l)?'Hidden':'Visible'}</button>)}
<h3>Components · {b?.parts.length}</h3><input placeholder="Find reference or value" value={filter} onChange={e=>search(e.target.value)}/>
{b?.parts.filter(p=>(p.ref+p.value).toLowerCase().includes(filter.toLowerCase())).map((p,i)=><button key={i} className={p===f?'active':''} onClick={()=>pick(p.ref)}>{p.ref}<i/>{p.value}</button>)}</aside>
<section><nav>{['Inspect','Circuit','Edit','Route','Print'].map(t=><button className={tab===t?'active':''} key={t} onClick={()=>{open(t);tool("select");begin(undefined)}}>{t}</button>)}<i/><button onClick={()=>scale(zoom*.8)}>−</button>{Math.round(zoom*100)}%<button onClick={()=>scale(zoom*1.25)}>+</button><button onClick={()=>{scale(1);move([0,0])}}>Fit</button></nav>
<svg onClick={e=>{if(tab==="Edit"&&grid>0){const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(e.currentTarget.getScreenCTM()!.inverse());act([Math.round(p.x/grid)*grid,Math.round(p.y/grid)*grid])}}} viewBox={[x-w*.2+pan[0],y-h*.2+pan[1],w*1.4/zoom,h*1.4/zoom].join(' ')} onWheel={e=>scale(Math.min(12,Math.max(.4,zoom*(e.deltaY>0?.9:1.1))))} onPointerDown={e=>e.currentTarget.setPointerCapture(e.pointerId)} onPointerMove={e=>{if(e.buttons&&op==="select"){const k=e.currentTarget.getScreenCTM()!.a;move([pan[0]-e.movementX/k,pan[1]-e.movementY/k])}}}>
<rect x={x} y={y} width={w} height={h} fill="#103c38" stroke="#77b9a2" strokeWidth=".08"/>
{b?.tracks.map((t,i)=>hidden.includes(t.layer)?null:<line key={i} x1={t.a[0]} y1={t.a[1]} x2={t.z[0]} y2={t.z[1]} stroke={color(t.layer)} strokeWidth={t.width} strokeLinecap="round"/>)}
{b?.report.unconnected_items.map(({items:[a,z]},i)=>z&&<line key={i} x1={a.pos.x} y1={a.pos.y} x2={z.pos.x} y2={z.pos.y} stroke="#88dcec" strokeWidth=".08" strokeDasharray=".4 .25"/>)}
{b?.parts.map((p,i)=><g key={i} onPointerDown={()=>pick(p.ref)} style={{cursor:'pointer'}}>{p.pads.map(({at:[a,c],size:[u,v],hole,angle,net,layer},j)=>hidden.includes(layer)?null:<g key={j} transform={`translate(${a} ${c}) rotate(${-angle})`}><title>{p.ref} · {net}</title><rect x={-u/2} y={-v/2} width={u} height={v} rx={hole?u/2:.15} fill={f===p?'white':'#efbf70'}/><circle r={hole/2} fill="#101822"/></g>)}<text x={p.at[0]} y={p.at[1]-1.6} fontSize="1" textAnchor="middle" fill={p===f?'#60ffdd':'#fff'}>{p.ref}</text></g>)}
{issues.flatMap(v=>v.items.map(a=>a.pos)).map((a,i)=>a&&<circle key={i} cx={a.x} cy={a.y} r="1" stroke="#ff765a" strokeWidth=".09" fill="none" pointerEvents="none"/>)}</svg>
{busy&&<button className="busy" onClick={()=>ctrl.current?.abort()}>{busy} … Cancel</button>}
{err&&<button className="error" onClick={()=>error('')}>{err} ×</button>}
<footer>{w.toFixed(2)} × {h.toFixed(2)} mm<i/>{b?.tracks.length} tracks & vias · {b?.layers.length} layers</footer></section>
<aside>
{tab==='Edit'&&<>
<h3>Layout · mm</h3>
<select value={op} onChange={e=>{tool(e.target.value);begin(undefined)}}>{['select','add','move','track','via','measure'].map(v=><option key={v}>{v}</option>)}</select>
{op==='add'&&<select value={kind} onChange={e=>choose(e.target.value)}>{['Resistor','Capacitor','LED','Diode','Inductor','Header','Switch','TO92','DIP8'].map(k=><option key={k}>{k}</option>)}</select>}
Grid<input type="number" min=".1" step=".1" value={grid} onChange={e=>snap(+e.target.value)}/>
{['track','via'].includes(op)&&<>Net<input value={net} onChange={e=>label(e.target.value)}/><select onChange={e=>flip(e.target.value)}><option>F.Cu</option><option>B.Cu</option></select>Trace width<input type="number" value={width} step=".05" onChange={e=>size(+e.target.value)}/></>}
<p>Click canvas to apply · Esc to stop. {start?.join(', ')} {measure}</p>
<button onClick={()=>edit('place')}>Auto place unlocked</button>
{f&&<><button onClick={()=>edit('rotate')}>Rotate {sel} 90°</button><button onClick={()=>edit('lock')}>{f.locked?'Unlock':'Lock'} {sel}</button><button onClick={()=>{const value=prompt('Value',f.value);if(value)edit('value',{value})}}>Change value</button></>}
</>}
{tab==='Circuit'&&<>
<h3>Physical pin netlist</h3><p>Select a component. Assign matching labels to connect pins, including GND or VCC. Check device pinouts separately.</p>
{f?.pads.map((a,i)=><button key={i} onClick={()=>{const net=prompt('Net name',a.net||'GND');if(net)edit('pin',{pin:a.num,net})}}>{sel}.{a.num} → {a.net||'Assign'}</button>)}
<button onClick={()=>save('nets.json',JSON.stringify(pins,null,2))}>↓ Netlist</button>
{Array.from(new Set(pins.map(a=>a.net))).map(n=><article key={n}>{n||'Unassigned'}<p>{pins.filter(a=>a.net===n).map(a=>a.ref+'.'+a.pin).join(' — ')}</p></article>)}</>}
{tab==='Print'&&b&&<>
<h3>DIY · actual size</h3><form onSubmit={e=>{e.preventDefault();load(b.board,'pdf',Object.fromEntries(new FormData(e.currentTarget)))}}>
<select name="layer">{['F.Cu','B.Cu','drill','F.Silkscreen'].map(l=><option key={l}>{l}</option>)}</select>
<select name="paper"><option>A4</option><option>A3</option><option>Letter</option></select>
Copies<input type="number" min="1" max="64" defaultValue="1" name="copies"/>
{['mirror','centres','outline','landscape'].map(k=><label key={k}><input style={{width:16}} type="checkbox" name={k}/>{k}</label>)}
<button className="primary">↓ Print PDF</button></form>
<b>{issues.length?'Unresolved findings. Proof only. ':''}Print at 100%. Check the ruler.</b><p>Double-sided vias need manual connections. Avoid multilayer fabrication at home.</p></>}
{tab==='Route'&&b&&<>
<h3>Freerouting · local</h3>
<form onSubmit={e=>{e.preventDefault();before(b.report.unconnected_items.length);load(b.board,'route',Object.fromEntries(new FormData(e.currentTarget)))}}>
<select name="count" defaultValue={b.layers.length}>{[1,2,4,6,8].map(n=><option key={n} value={n}>{n===1?'Front only · no vias':n+' copper layers'}</option>)}</select>
{Object.entries({width:.4,gap:.3,via:.8,hole:.4}).map(([k,v])=><div key={k}>{k} (mm)<input type="number" step=".05" name={k} defaultValue={v} required/></div>)}
<button disabled={!!busy} className="primary">Route board</button></form>
<p>Default class only. Save a copy first. Single-sided keeps KiCad’s two-layer container.</p>
{last!=null&&<p>Open connections {last} → {b.report.unconnected_items.length}. {b.report.unconnected_items.length>0?'Consider insulated jumpers at dashed links.':''}</p>}</>}
<h3>{f?f.ref+' · '+f.value:'Board inspection'}</h3>{f&&<article>{f.name}<p>{f.at.join(', ')} mm · {f.angle}°</p>{f.pads.map((a,i)=><p key={i}>Pin {a.num}　{a.net||'—'} · Ø {a.hole}</p>)}</article>}
<button onClick={()=>b&&load(b.board)}>Run KiCad DRC</button><h3>Findings · {issues.length}</h3>{issues.map((v,i)=><article key={i}><b>{v.severity} · {v.description}</b>{v.items.map((a,j)=><p key={j}>{a.description}</p>)}</article>)}<button onClick={()=>save('drc.json',JSON.stringify(b?.report,null,2))}>↓ Download report</button><p>Board-only checks use KiCad defaults. Review electrical intent and fabrication limits separately.</p></aside>
</main>}
createRoot(document.getElementById('root')!).render(<App/>)
