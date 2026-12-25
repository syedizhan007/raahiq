// npm install --no-save jsdom@26 leaflet@1.9.4
const {JSDOM}=require('jsdom'),fs=require('node:fs'),assert=require('node:assert/strict')
const data=require('./routes.json')
const stops=data.find(r=>r.code==='R4'&&r.dir==='0').stops
const start=stops.find(s=>s[0]==='14013')
const requests=[]
let denied=false
const dom=new JSDOM(fs.readFileSync('index.html','utf8'),{runScripts:'dangerously',url:'https://test.example',beforeParse(w){
 w.SVGSVGElement.prototype.createSVGRect=()=>({})
 w.navigator.geolocation={getCurrentPosition(yes,no){if(denied)return no({code:1})
  yes({coords:{latitude:start[2],longitude:start[3],accuracy:10}})}}
 w.fetch=async u=>{
  requests.push(u)
  return {ok:true,json:()=>u==='/routes.json'?data:{checked:Date.now(),buses:[{lat:stops[9][2],lon:stops[9][3],seen:new Date().toISOString(),position:-3,near:stops[9][1],eta:7}]}}
 }
}})
const wait=()=>new Promise(resolve=>setTimeout(resolve,50))
;(async()=>{
 const w=dom.window,$=id=>w.document.getElementById(id)
 w.eval(fs.readFileSync(require.resolve("leaflet/dist/leaflet.js"),"utf8"))
 await wait()
 assert.equal(requests.length,1)
 $('locate').click()
 assert.equal($('stop').value,'Liaquatabad 10')
 assert.equal($('nearby').children.length,3)
 assert.equal(w.document.querySelectorAll('.near-marker').length,3)
 assert.match($('nearby').firstChild.textContent,/0 m/)
 $('to').value='Tower';$('go').click()
 await wait()
 assert(requests.at(-1).endsWith('dir=0&id=14013'))
 assert.match($('headline').textContent,/7 min/)
 assert.equal(w.document.querySelectorAll('.busicon').length,1)
 assert.equal($('fare').textContent,'Rs 80–120 / sawari')
 $('cash').value=150;$('cash').oninput()
 assert.match($('balance').textContent,/30–70/)
 $('swap').click()
 assert(requests.at(-1).endsWith('dir=1&id=14071'))
 $('stop').value='Nipa';$('to').value='Liaquatabad 10';$('go').click()
 assert.match($('fare').textContent,/160–240/)
 $('choices').lastChild.click()
 assert.equal($('tag').textContent,'R4')
 $('forget').click();denied=true;$('locate').click()
 assert.match($('gps').textContent,/ijazat/)
 assert.equal($('stop').value,'')
 assert(!requests.join('').includes(String(start[2])))
 console.log('Location fixture, permission, transfer, map and cost checks passed')
 await wait()
})().finally(()=>dom.window.close())
