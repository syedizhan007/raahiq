// Read-only live smoke test. Vehicle IDs stay in memory for comparison only.
const {execFileSync}=require('node:child_process')
const routes=require('./routes.json')
const {processFeed}=require('./api/live.js')
function read(url){
 const bytes=execFileSync('curl',['-fsSL','--max-time','45',url],{maxBuffer:12*1024*1024})
 return JSON.parse(bytes)
}
const source='https://bus-kahan-hai.vercel.app/api/transit'
const deployed='https://raahiq-karachi-live.vercel.app/api/live'
function active(d){
 const map=new Map()
 for(const p of d.routePaths){
  const route=routes.find(r=>r.code===p.displayRouteCode&&r.dir===p.direction)
  if(!route)continue
  for(const b of p.busList||[]){
   const id=b.busId??b.vehicleId??b.deviceId??b.plateNumber??b.plate
   const row=d.buses.find(x=>String(x.vehicleKey)===String(id)&&x.trackingStatus==='live'&&x.displayRouteCode===route.code)
   if(!id||!row||!(Math.abs(Date.now()-Date.parse(row.lastSeenAt))<90000))continue
   map.set([route.code,route.dir,id].join('/'),{route,lat:+row.lat,lon:+row.lng,seen:row.lastSeenAt})
  }
 }
 console.log('Source check',d.checkedAt,'Karachi vehicles matched',map.size)
 return map
}
async function run(){
 const a=active(read(source))
 if(!a.size){process.exitCode=2;return}
 await new Promise(done=>setTimeout(done,40000))
 const b=active(read(source))
 const moves=[]
 for(const [id,r] of b){
  if(!a.has(id))continue
  const prev=a.get(id), dt=(Date.parse(r.seen)-Date.parse(prev.seen))/1000
  const metres=Math.round(Math.hypot(111000*(prev.lat-r.lat),101000*(prev.lon-r.lon)))
  if(dt>=15&&dt<180&&metres>=30&&metres/dt<32)moves.push({...r,dt,metres})
 }
 console.log('Plausible movement samples',moves.length)
 if(!moves.length){process.exitCode=3;return}
 for(const r of moves.slice(0,3)){
  const {code,dir,stops}=r.route
  const d=stops.map(s=>Math.hypot(111000*(s[2]-r.lat),101000*(s[3]-r.lon)))
  const pos=d.indexOf(Math.min(...d))
  const target=Math.min(stops.length-2,pos+4)
  if(target<=pos)continue
  const id=stops[target][0],query=new URLSearchParams({code,dir,id})
  console.log('Movement',code,dir,r.metres,'m over',r.dt,'s near',stops[pos][1])
  const raw=read(source+'?route='+code+'&stopId='+id)
  const local=processFeed(raw,code,dir,id,Date.now())
  const remote=read(deployed+'?'+query)
  console.log('Test stop',stops[target][1],'local / deployed counts',local.buses.length,remote.buses.length)
  const bus=remote.buses.find(x=>x.position<0&&x.eta>0&&Math.abs(Date.now()-Date.parse(x.seen))<90000)
  if(bus){
   console.log('Deployed response',bus.near,bus.eta,'min',bus.seen,'#'+code+'-'+id+'~'+stops.at(-1)[0])
   return
  }
 }
 process.exitCode=4
}
run().catch(e=>{console.error(e.message);process.exitCode=1})
