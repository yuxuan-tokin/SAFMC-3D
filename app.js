import * as T from 'three'
import {OrbitControls} from './node_modules/three/examples/jsm/controls/OrbitControls.js'
const $=id=>document.getElementById(id),V=T.Vector3,pi=Math.PI
const scene=new T.Scene(),cam=new T.PerspectiveCamera(42,1,.04,160)
const renderer=new T.WebGLRenderer({antialias:true})
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5))
$('view').append(renderer.domElement)
const controls=new OrbitControls(cam,renderer.domElement)
controls.maxPolarAngle=pi*.495;controls.minDistance=1;controls.maxDistance=50
scene.background=new T.Color(0x0c1624)
scene.add(new T.HemisphereLight(0xffffff,0xa4bddf,1.85))
const light=new T.DirectionalLight(0xffffff,2.2);light.position.set(-6,14,6);scene.add(light)
new ResizeObserver(()=>{
 const w=$('view').clientWidth,h=$('view').clientHeight
 renderer.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()
}).observe($('view'))
let follow=false
function camera(pos,target=new V()){
 controls.target.copy(target);cam.position.copy(pos).add(target);controls.update()
}
$('reset').onclick=()=>{follow=false;camera(new V(12,17,21))}
$('top').onclick=()=>{follow=false;camera(new V(0,27,.01))}
$('follow').onclick=()=>{follow=true;camera(new V(2,2,3),fleet[+$('id').value].body.position)}
$('reset').click()
function mesh(parent,geo,c,x,y,z){
 const m=new T.Mesh(geo,new T.MeshStandardMaterial({color:c}))
 m.position.set(x,y,z);parent.add(m);return m
}
function box(parent,c,x,y,z,w,h,d){return mesh(parent,new T.BoxGeometry(w,h,d),c,x,y,z)}
box(scene,0x223549,0,-.06,0,18,.1,18)
scene.add(new T.GridHelper(18,18,0x648099,0x385066))
const arena=new T.Group();scene.add(arena)
function clear(g){
 while(g.children.length){const a=g.children[0];a.geometry.dispose();a.material.dispose();g.remove(a)}
}
function room(d){
 clear(arena)
 for(let [n,N,e,E,h] of d.walls){
  box(arena,0x829cb3,(e+E)/2,h/2,-(n+N)/2,E-e,h,N-n)
  box(arena,0xdce4ee,(e+E)/2,h,-(n+N)/2,E-e,.02,N-n)
 }
 for(let [n,e] of d.pillars){
  for(let [r,h,y,c] of [[.25,.15,.075,0x55728d],[.15,2,1,0xb8cad6],[.155,.14,1.77,0xff9868]])
   mesh(arena,new T.CylinderGeometry(r,r,h,24),c,e,y,-n)
 }
}
function line(c,segments=false){
 const mat=new T.LineBasicMaterial({color:c,transparent:true,opacity:segments?.44:1,vertexColors:segments})
 const l=new (segments?T.LineSegments:T.Line)(new T.BufferGeometry(),mat)
 l.frustumCulled=false;scene.add(l);return l
}
function put(l,pts,colors){
 const g=l.geometry
 if(!g.attributes.position||g.attributes.position.array.length!==pts.length){
  g.dispose();l.geometry=new T.BufferGeometry()
  l.geometry.setAttribute('position',new T.Float32BufferAttribute(pts,3))
  if(colors)l.geometry.setAttribute('color',new T.Float32BufferAttribute(colors,3))
 }else{
  for(const [key,a] of [['position',pts],['color',colors]])if(a){g.attributes[key].array.set(a);g.attributes[key].needsUpdate=true}
 }
}
const fleet=[0x50f4ce,0x6db2ff,0xff8098].map((c,i)=>{
 const body=new T.Group();scene.add(body)
 box(body,c,0,0,0,.28,.14,.4)
 box(body,0xffffff,0,.05,-.19,.16,.1,.09)
 for(let x of [-1,1])for(let z of [-1,1]){
  box(body,0x142338,x*.12,0,z*.12,.37,.055,.065).rotation.y=-x*z*pi/4
  mesh(body,new T.CylinderGeometry(.15,.15,.025,20),c,x*.246,.05,z*.246)
 }
 const ring=mesh(scene,new T.TorusGeometry(.53,.023,6,40),0xffda68,0,0,0);ring.rotation.x=pi/2
 return {body,ring,rays:line(0xffffff,true),truth:line(0x62e6c8),raw:line(0x65baff),est:line(0xffae58)}
})
const colors=['#62e6c8','#ff7280','#ffda68'],rgb=colors.map(x=>new T.Color(x).toArray())
for(let i=0;i<8;i++)$('sensor').add(new Option('S'+i+' · '+[45,0,-45,-90,-135,180,135,90][i]+'°',i))
$('sensor').value='1'
for(let i=0;i<64;i++)$('zones').append(document.createElement('div'))
function beams(obj,depth,inspect){
 let p=[],c=[]
 for(let s=0;s<8;s++){
  const a=(1-s)*pi/4,r=s%2?.039:.0335
  const origin=new V(r*Math.sin(a),.028,-r*Math.cos(a)).applyQuaternion(obj.body.quaternion).add(obj.body.position)
  for(let j=0;j<64;j++){
   const x=(3.5-j%8)*pi/32,b=(3.5-(j>>3))*pi/32
   const v=new V(Math.sin(a+x)*Math.cos(b),-Math.sin(b),-Math.cos(a+x)*Math.cos(b)).applyQuaternion(obj.body.quaternion)
   const mm=depth[s*64+j],k=Math.abs(v.y)>Math.sin(pi/18)?1:mm/(Math.cos(x)*Math.cos(b))<300||mm/(Math.cos(x)*Math.cos(b))>2500?2:0
   if(inspect&&s==+$('sensor').value){
    const cell=$('zones').children[j];cell.style.background=colors[k]
    cell.title=(Math.asin(v.y)*180/pi).toFixed(1)+'° · '+(mm<0?'no hit':mm+' mm axial')
   }
   if(!inspect||$('rays').value==='all'||s==+$('sensor').value){
    p.push(...origin.toArray(),...v.multiplyScalar(Math.abs(mm)*.001/Math.cos(x)/Math.cos(b)).add(origin).toArray())
    c.push(...rgb[k],...rgb[k])
   }
  }
 }
 put(obj.rays,p,c)
}
const ctx=$('grid').getContext('2d'),img=ctx.createImageData(360,360)
const palette=[[22,36,54],[78,114,140],[248,245,226],[98,77,153],[225,168,255]]
let world,run,t=24,playing=false,lastKey='',lastFrame='',request=0
function grid(k,id){
 const start=(k*world.poses.length+id)*129600
 for(let i=0;i<129600;i++){
  const a=k<0?0:run.cells[start+i]
  img.data.set(palette[a],4*i);img.data[4*i+3]=255
 }
 ctx.putImageData(img,0,0)
 $('pgo').textContent=(k+1)+' nodes · '+run.commits.slice(0,k+1).filter(a=>a[id]).length+' PGO'
 for(let [i,obj] of fleet.entries()){
  const pts=k<0||i>=world.poses.length?[]:run.paths[k][i].slice(0,k+1)
  obj.raw.visible=!!run.raw&&i===id
  if(obj.raw.visible)put(obj.raw,run.raw[i].slice(0,k+1).flatMap(([n,e])=>[e,1.02,-n]))
  put(obj.est,pts.flatMap(([n,e])=>[e,1.04,-n]))
  obj.est.visible=i===id&&i<world.poses.length
 }
}
function path(points,c){
 ctx.beginPath();ctx.strokeStyle=c;ctx.lineWidth=2
 for(let [n,e] of points)ctx.lineTo(180+20*e,180-20*n)
 ctx.stroke()
}
function bytes(b){return Uint8Array.from(atob(b),x=>x.charCodeAt(0))}
async function read(name){
 const r=await fetch('data/'+name+'.gz')
 if(!r.ok)throw Error('Missing replay')
 return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json()
}
function play(on){playing=on;$('play').textContent=on?'Pause':'Play'}
$('play').onclick=()=>{if(t>=$('time').max*1)t=0;play(!playing)}
$('time').oninput=()=>{t=+$('time').value;dirty=true;play(false)}
let live=false, liveStamp='',liveStart=0
function setup(d,a){
 if(!world||!live||JSON.stringify(world.walls)!==JSON.stringify(d.walls))room(d);world=d;run=a
 if(+$('id').value>=d.poses.length)$('id').value='0'
 for(const [i,obj] of fleet.entries()){
   $('id').options[i].disabled=i>=d.poses.length
   for(let part of Object.values(obj))part.visible=i<d.poses.length
 }
 $('rawKey').hidden=!run.raw
 if(a.mode)$('mode').value=a.mode
 world.rays=d.rays.map(x=>new Int16Array(bytes(x).buffer))
 run.cells=bytes(a.cells)
 dirty=true;lastKey=lastFrame=''
 $('time').max=d.poses[0].length/d.hz
 t=Math.min(t,+$('time').max)
 $('status').textContent=live?'● LIVE':'● REPLAY'
}
async function load(){
 const serial=++request,src=$('source').value,refresh=live&&src==='live'&&world!=null
 play(false);live=src==='live'
 $('mode').disabled=live||['record','solo'].includes(src)
 for(const option of $('mode').options){
   option.hidden=src!=='swarm'&&['px4','map-only','map-lossy','burst'].includes(option.value)
   if(option.hidden&&option.selected)$('mode').value='independent'
 }
 if(src==='solo')$('mode').value='independent'
 for(let id of ['time','play','speed'])$(id).disabled=live
 if(!refresh)$('status').textContent='Loading…'
 try{
  if(live||['record','solo','swarm'].includes(src)){
   const file=src==='swarm'?'data/swarm-'+$('mode').value+'.gz':src==='solo'?'data/solo.gz':'live/session.gz'
   const resp=await fetch(file,{cache:'no-store'})
   if(!resp.ok)throw Error('Start Gazebo bridge')
   const stamp=resp.headers.get('last-modified')+' '+resp.headers.get('content-length')
   if(refresh&&stamp===liveStamp){
    if(performance.now()-liveStart>4000)$('status').textContent='No new frames'
    setTimeout(()=>{if(serial===request)load()},650)
    return
   }
   liveStamp=stamp;liveStart=performance.now()
   const [d,a]=await new Response(resp.body.pipeThrough(new DecompressionStream('gzip'))).json()
   if(serial!==request)return
   setup(d,a)
   if(live){
    t=Math.max(0,+$('time').max-1)
    $('status').textContent=+$('time').max>=72?'● FINISHED':'● LIVE'
   }
  }else{
   const [d,a]=await Promise.all([read(src),read(src+'-'+$('mode').value)])
   if(serial===request)setup(d,a)
  }
 }catch(e){if(serial===request){$('status').textContent=e.message;world=null;scene.visible=false;ctx.clearRect(0,0,360,360);$('stats').textContent=$('net').textContent=$('pgo').textContent=''}}
 if(serial===request){scene.visible=!!world;if(live&&(!world||+$('time').max<72))setTimeout(()=>{if(serial===request)load()},600)}
}
$('source').onchange=$('mode').onchange=load
load()

function draw(){
 const id=+$('id').value, hz=world.hz
 const f=Math.min(Math.floor(t*hz),world.poses[0].length-1),u=Math.min(1,t*hz-f)
 let k=run.times.findLastIndex(x=>x<=t)
 let event=run.events.findLast(x=>x[0]<=t*1000)
 const key=[k,id].join(),frame=[f,id,$('sensor').value,$('rays').value].join()
 if(key!==lastKey)grid(k,id)
 if(frame!==lastFrame){
  ctx.putImageData(img,0,0)
  path(world.poses[id].slice(0,f+1),'#62e6c8')
  if(k>=0&&run.raw)path(run.raw[id].slice(0,k+1),'#65baff')
  if(k>=0)path(run.paths[k][id].slice(0,k+1),'#ffae58')
 }
 for(let [i,obj] of fleet.entries()){
  if(i>=world.poses.length)continue;const seq=world.poses[i],p=seq[f],q=seq[f+1]||p
  const [n,e,h,r,b,y]=p.map((x,j)=>x+u*(j===5?Math.atan2(Math.sin(q[j]-x),Math.cos(q[j]-x)):q[j]-x))
  obj.body.position.set(e,h,-n)
  obj.body.rotation.set(b,-y,-r,'YXZ')
  obj.ring.visible=event?.[1]===i
  obj.ring.position.set(e,h+.18,-n)
  obj.rays.visible=$('rays').value==='all'||(i===id&&$('rays').value==='one')
  if(frame!==lastFrame){
   put(obj.truth,seq.slice(0,f+1).flatMap(([n,e,h])=>[e,h,-n]))
   obj.truth.material.opacity=i===id?1:.33
   if(i===id||obj.rays.visible){
    obj.body.position.set(p[1],p[2],-p[0]);obj.body.rotation.set(p[4],-p[5],-p[3],'YXZ')
    beams(obj,world.rays[i].subarray(f*512),i===id)
    obj.body.position.set(e,h,-n);obj.body.rotation.set(b,-y,-r,'YXZ')
   }
  }
  if(i!==id)continue
  if(follow){cam.position.add(obj.body.position).sub(controls.target);controls.target.copy(obj.body.position)}
  if(frame!==lastFrame){
   const prev=seq[Math.max(0,f-1)]
   const speed=Math.hypot(...p.slice(0,3).map((x,j)=>x-prev[j]))*hz
   const values=[h.toFixed(2)+' m',speed.toFixed(2)+' m/s',event?'D'+event[1]:'—',...[r,b,y].map(x=>(x*180/pi).toFixed(1)+'°')]
   $('stats').innerHTML=['Height','Speed','Token','Roll','Pitch','Yaw'].map((l,j)=>'<div><small>'+l+'</small>'+values[j]+'</div>').join('')
   const bursts=(run.bursts||[]).filter(([a,b])=>a<=t*1000&&t*1000<b)
   const [sent,lost,received,recoveries]=run.network[k]||[0,0,0,0]
   $('net').textContent=event?'G'+event[2]+' · Round '+event[3]+' · '+recoveries+' recoveries · '+lost+'/'+sent+' packets lost · '+received+' peer scans':'No peer network'
   if(bursts.length)$('net').textContent='Burst '+bursts.map(([a,b,i,j])=>'D'+i+'↔D'+j).join(', ')+' · '+$('net').textContent
  }
 }
 lastKey=key;lastFrame=frame
 $('time').value=t;$('clock').textContent=t.toFixed(2)+' s'
}
let dirty=true
controls.addEventListener('change',()=>dirty=true)
for(const name of ['resize','change','input','click'])window.addEventListener(name,()=>dirty=true)
let then=performance.now()
function tick(now){
 requestAnimationFrame(tick)
 if(now-then<30)return
 if(live&&world&&t<+$('time').max){
  t=Math.min(+$('time').max,t+(now-then)/1000);dirty=true
 }
 if(playing){
  t=Math.min(+$('time').max,t+(now-then)*.001*+$('speed').value)
  if(t>=+$('time').max)play(false)
 }
 then=now
 if(!playing&&!dirty&&lastFrame&&world)return
 dirty=false
 if(world)draw()
 controls.update();renderer.render(scene,cam)
}
tick(then)
