import {chromium} from 'playwright'
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
const p=await browser.newPage({viewport:{width:1280,height:860}})
const errors=[]
p.on('pageerror',e=>{console.log(e.message);errors.push(e.message)})
if(!process.env.VIEWER_URL)await p.route('http://127.0.0.1:8765/**',route=>route.fulfill({path:new URL(route.request().url()).pathname.slice(1)||'index.html'}))
await p.goto(process.env.VIEWER_URL||'http://127.0.0.1:8765')
await p.waitForSelector('#stats div')
await p.waitForTimeout(800)
await p.screenshot({path:'preview.png'})
await p.click('#follow')
await p.selectOption('#rays','all')
await p.click('#play')
await p.waitForTimeout(500)
await p.click('#play')
console.log(await p.locator('#clock').innerText(),await p.locator('#net').innerText())
await p.selectOption('#source','83')
await p.selectOption('#mode','independent')
await p.waitForFunction(()=>document.querySelector('#net').textContent==='No peer network')
for(let [src,n] of [['solo',1],['swarm',3]]){
 await p.selectOption('#source',src)
 await p.waitForFunction(n=>document.querySelectorAll('#id option:enabled').length===n&&document.querySelector('#status').textContent.includes('REPLAY'),n)
 await p.locator('#time').evaluate(el=>{el.value=72;el.dispatchEvent(new Event('input'))})
 await p.waitForFunction(()=>document.querySelector('#pgo').textContent.startsWith('48 nodes'))
 console.log(src, await p.locator('#pgo').innerText(),await p.locator('#net').innerText())
}
for(let mode of ['reliable','lossy','map-only','map-lossy','burst']){
 await p.selectOption('#mode',mode)
 await p.waitForFunction(m=>document.querySelector('#status').textContent.includes('REPLAY')&&document.querySelector('#net').textContent.includes('peer scans')&&(['reliable','map-only'].includes(m))===document.querySelector('#net').textContent.includes('· 0/'),mode)
}
for(const [time,active] of [[4.1,true],[4.6,false]]){
 await p.locator('#time').evaluate((el,t)=>{el.value=t;el.dispatchEvent(new Event('input'))},time)
 await p.waitForFunction(on=>document.querySelector('#net').textContent.includes('Burst D1↔D2')===on,active)
}
await p.locator('#time').evaluate(el=>{el.value=72;el.dispatchEvent(new Event('input'))})
await p.selectOption('#mode','px4')
await p.waitForFunction(()=>document.querySelector('#pgo').textContent.endsWith('· 0 PGO')&&document.querySelector('#net').textContent==='No peer network')
await p.selectOption('#source','17')
await p.waitForFunction(()=>document.querySelector('#mode').value==='independent'&&document.querySelector('#status').textContent.includes('REPLAY'))
await browser.close()
if(errors.length)throw Error(errors.join())
