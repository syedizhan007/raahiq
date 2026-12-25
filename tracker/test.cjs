const assert=require('node:assert/strict')
const parse=require('./api/live').processFeed
const now=Date.now()
const p={displayRouteCode:'R2',direction:'0',busList:[{busId:17}],busStopList:[{stopId:'1',lat:24.9,lng:67.1,arrival_offset:'0',stopName:'A'},{stopId:'2',lat:24.91,lng:67.1,arrival_offset:'300',stopName:'B'}]}
const bus={displayRouteCode:'R2',vehicleKey:'17',lat:24.9,lng:67.1,trackingStatus:'live',lastSeenAt:new Date(now).toISOString()}
const data={checkedAt:bus.lastSeenAt,ok:true,selectedStopId:'2',coverage:{freshRouteDirections:2},routePaths:[p],buses:[bus],arrivals:[]}
const run=()=>parse(data,'R2','0','2',now)
assert.equal(run().buses[0].eta,5)
bus.trackingStatus='recently_seen'
assert.equal(run().buses.length,0)
bus.trackingStatus='live'
bus.lastSeenAt=new Date(now-120000).toISOString()
assert.equal(run().buses.length,0)
assert.throws(()=>parse(data,'R2','1','2',now))
data.coverage.retainedRouteDirections=1
assert.throws(run)
console.log('GPS fixture tests passed')
const early=Date.parse('2026-12-25T05:30:00+05:00')
const timed={...data,checkedAt:new Date(early).toISOString(),coverage:{freshRouteDirections:2},buses:[],routePaths:[{...p,timeTableList:[{departureTime:'06:00:00'}],busStopList:[{stopId:'2',arrival_offset:'2012'}]}]}
assert.deepEqual(parse(timed,'R2','0','2',early).upcoming,[Date.parse('2026-12-25T06:33:32+05:00')])
timed.routePaths[0].busStopList[0].arrival_offset=''
assert.deepEqual(parse(timed,'R2','0','2',early).upcoming,[])
bus.lastSeenAt=new Date(now).toISOString()
data.coverage.retainedRouteDirections=0
bus.lat=24.905
assert.equal(run().buses[0].eta,3)
bus.lat=24.91
assert.equal(run().buses[0].eta,null)
bus.lat=24.9
bus.lng=67.2
assert.equal(run().buses.length,0)
console.log('Midpoint, stop and off-route checks passed')
