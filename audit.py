import re,sys,json
from pathlib import Path
from datetime import date
from budget_engine import load,read,prices

def audit(html=None):
    routes=load()
    index=read('routes.csv')
    assert len(index)==len(routes)==len({r['record_id'] for r in index})
    for r in index:
        points=routes[r['record_id']]
        assert len(points)==int(r['point_count'])
        assert all(p['stop_name'].strip() and p['route_source'] and p['route_id']==r['route_id'] for p in points)
    rows=sum(routes.values(),[])
    for p in rows:
        assert bool(p['latitude'])==bool(p['longitude'])
        if p['latitude']:
            assert -90<=float(p['latitude'])<=90 and -180<=float(p['longitude'])<=180
        assert p['ready_for_routing']=='no'
    official=read('SMTA_original.csv')
    checked=0
    if html:
        page=Path(html).read_text()
        codes=re.findall(r"""x-show="!q \|\| '(route \d+|ev-\d+|double decker)""",page)
        records=dict(zip(['DD01' if c=='double decker' else c.upper().replace('ROUTE ','R-').replace('-0','-') for c in codes],re.findall('Via:</span> (.*)',page)))
        for r in official:
            assert records.get(r['route_id'])==r['published_description'],r['route_id']
            checked+=1
    return dict(date=str(date.today()),variants=len(routes),points=len(rows),official_descriptions_matched=checked,
                gps_missing=sum(not p['latitude'] for p in rows),flagged_rows=sum(bool(p['review_flag']) for p in rows),
                reviewed_fares=len(prices(routes,read('reviewed.csv'),date.today())),field_verified=0)
if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
