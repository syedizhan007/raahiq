// Match GPS to the closest section of the ordered stop sequence.
// Offset interpolation is only an estimate, especially on curved roads.
function progress(stops,lat,lon,target){
 let best=null
 for(let i=0;i<stops.length-1;i++){
  const a=stops[i],b=stops[i+1]
  const dx=(b.lng-a.lng)*101000,dy=(b.lat-a.lat)*111000
  const x=(lon-a.lng)*101000,y=(lat-a.lat)*111000
  const len=dx*dx+dy*dy
  if(!Number.isFinite(len)||len<1||len>5000**2)continue
  const t=Math.max(0,Math.min(1,(x*dx+y*dy)/len))
  const gap=Math.hypot(x-dx*t,y-dy*t)
  if(gap>350||(best&&gap>=best.gap))continue
  const offsets=[a,b,stops[target]].map(s=>s.arrival_offset==null||String(s.arrival_offset).trim()===''?NaN:Number(s.arrival_offset))
  const [start,end,goal]=offsets
  const remaining=goal-start-(end-start)*t
  const position=i+t-target
  const eta=position<0&&end>=start&&remaining>0&&remaining<10800?Math.max(1,Math.ceil(Math.round(remaining)/60)):null
  best={gap,position,eta}
 }
 return best
}
const routes=require('../routes.json')
function processFeed(d,code,dir,id,now){
 const checked=Date.parse(d.checkedAt)
 if(!d.ok||String(d.selectedStopId)!==id||!Number.isFinite(checked)||Math.abs(now-checked)>90000||d.coverage?.retainedRouteDirections||d.coverage?.unavailableRouteDirections||d.coverage?.freshRouteDirections!==2)throw Error('coverage')
 const p=d.routePaths.find(x=>x.displayRouteCode===code&&String(x.direction)===dir)
 const stops=p.busStopList, target=stops.findIndex(s=>s.stopId===id)
 if(target<0)throw Error('stop')
 const buses=[]
 for(const raw of p.busList||[]){
  const key=raw.busId??raw.vehicleId??raw.deviceId??raw.plateNumber??raw.plate
  if(!key)continue
  const b=d.buses.find(v=>String(v.vehicleKey)===String(key)&&v.trackingStatus==='live'&&v.displayRouteCode===code)
  if(!b||!(Math.abs(now-Date.parse(b.lastSeenAt))<90000))continue
  const lat=+b.lat,lon=+b.lng
  if(!(lat>24.6&&lat<25.45&&lon>66.55&&lon<68.1))continue
  const distances=stops.map(s=>Math.hypot((s.lat-lat)*111000,(s.lng-lon)*101000))
  const gap=Math.min(...distances),i=distances.indexOf(gap)
  if(i<0||gap>1800)continue
  const match=progress(stops,lat,lon,target)
  if(!match&&gap>160)continue
  const position=match?.position??(i-target)
  buses.push({lat,lon,near:stops[i].stopName,eta:match?.eta??null,position,seen:b.lastSeenAt})
 }
 buses.sort((a,b)=>(a.position>0)-(b.position>0)||Math.abs(a.position)-Math.abs(b.position))
 const times=d.arrivals.filter(a=>a.displayRouteCode===code&&String(a.direction)===dir)
 const scheduled=times.find(a=>/^\d\d?:\d\d(:\d\d)?$/.test(a.nextTripArrivalTime))?.nextTripArrivalTime
 const offset=Number(stops[target].arrival_offset)
 const day=86400000,start=Math.floor((now+18000000)/day)*day-18000000
 const upcoming=[]
 if(String(stops[target].arrival_offset??'').length&&offset>=0&&offset<18000){
  for(const t of p.timeTableList||[]){
   if(!/^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$/.test(t.departureTime))continue
   const [h,m,s]=t.departureTime.split(':').map(Number)
   const ts=start+(h*3600+m*60+s+offset)*1000
   if(ts>=now)upcoming.push(ts)
  }
 }
 return {checked,buses,scheduled:scheduled||null,upcoming:[...new Set(upcoming)].sort((a,b)=>a-b).slice(0,3)}
}
module.exports=async(req,res)=>{
 const {code,dir,id}=req.query
 res.setHeader('Cache-Control','no-store')
 if(!routes.some(r=>r.code===code&&r.dir===dir&&r.stops.some(s=>s[0]===id)))return res.status(400).json({error:'stop'})
 try{
 const r=await fetch('https://bus-kahan-hai.vercel.app/api/transit?route='+code+'&stopId='+id,{signal:AbortSignal.timeout(18000)})
 if(!r.ok)throw Error()
 const result=processFeed(await r.json(),code,dir,id,Date.now())
 res.setHeader('Cache-Control','public, max-age=0, s-maxage=20')
 res.json(result)
 }catch{res.status(503).json({error:'unavailable'})}
}
module.exports.processFeed=processFeed
