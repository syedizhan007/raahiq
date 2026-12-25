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
  const remaining=Number(stops[target].arrival_offset)-Number(stops[i].arrival_offset)
  const eta=i<target&&gap<650&&remaining>0&&remaining<10800&&stops[i].arrival_offset!==''?Math.round(remaining/60):null
  buses.push({lat,lon,near:stops[i].stopName,eta,position:i-target,seen:b.lastSeenAt})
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
