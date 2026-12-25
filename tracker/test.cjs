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
