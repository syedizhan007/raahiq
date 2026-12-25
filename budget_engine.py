import csv
from datetime import date
from pathlib import Path
from collections import defaultdict

DATA = Path(__file__).resolve().parent / 'Karachi'

def read(file):
    with (DATA/file).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def load():
    routes = defaultdict(list)
    for row in read('Karachi_RaahiQ.csv'):
        routes[row['record_id']].append(row)
    for key, rows in routes.items():
        rows.sort(key=lambda x:int(x['sequence']))
        if [int(r['sequence']) for r in rows] != list(range(1,len(rows)+1)):
            raise ValueError(key)
    return dict(routes)

def canonical(s):
    return {'nipa':'NIPA','nipa chorangi':'NIPA Chorangi'}.get(s.casefold(),s)

def names(routes):
    return {canonical(r['stop_name']) for rows in routes.values() for r in rows}

def paths(routes, start, end, blocked=(), rick=False, two=False, walk_m=0):
    if start == end:
        return []
    first, last = defaultdict(list), defaultdict(list)
    found = set()
    for k, rows in routes.items():
        service = rows[0]['route_id']
        if service in blocked or (k.startswith('RK_') and not rick):
            continue
        stops = [canonical(r['stop_name']) for r in rows]
        for i,s in enumerate(stops):
            if s == start:
                for j in range(i+1,len(stops)):
                    leg = (k,i+1,j+1)
                    if stops[j] == end:
                        found.add((leg,))
                        break
                    if stops[j] != start:
                        first[stops[j]].append(leg)
            if s == end:
                for j in range(i):
                    if stops[j] not in (start,end):
                        last[stops[j]].append((k,j+1,i+1))
    for stop in first.keys() & last.keys():
        for a in first[stop]:
            for b in last[stop]:
                if routes[a[0]][0]['route_id'] != routes[b[0]][0]['route_id']:
                    found.add((a,b))
    if walk_m:
        # Approximate straight-line candidates only. Never infer walkability.
        for outgoing in first.values():
            for a in outgoing:
                x=routes[a[0]][a[2]-1]
                if not x["latitude"] or x["review_flag"]:
                    continue
                for incoming in last.values():
                    for b in incoming:
                        y=routes[b[0]][b[1]-1]
                        if x["route_id"]==y["route_id"] or not y["latitude"] or y["review_flag"]:
                            continue
                        if canonical(x["stop_name"])==canonical(y["stop_name"]):
                            continue
                        if 0 < distance(x,y) <= walk_m:
                            found.add((a,b))
    if two:
        for k,rows in routes.items():
            service=rows[0]["route_id"]
            if service in blocked or (k.startswith("RK_") and not rick):
                continue
            stops=[canonical(x["stop_name"]) for x in rows]
            for i,board in enumerate(stops):
                if board not in first:
                    continue
                for j in range(i+1,len(stops)):
                    exit_stop=stops[j]
                    if exit_stop in (start,end):
                        break
                    if exit_stop==board or exit_stop not in last:
                        continue
                    for a in first[board]:
                        for b in last[exit_stop]:
                            ids={service,routes[a[0]][0]["route_id"],routes[b[0]][0]["route_id"]}
                            if len(ids)==3:
                                found.add((a,(k,i+1,j+1),b))
    return sorted(found,key=lambda p:(len(p),sum(j-i for k,i,j in p),p))

def prices(routes, records, today):
    values=defaultdict(set)
    for r in records:
        if r['status']!='reviewed':
            continue
        k=r['record_id']
        i,j,lo,hi=[int(r[f]) for f in ('board_seq','exit_seq','min_pkr','max_pkr')]
        if not (1<=i<j<=len(routes[k]) and 0<lo<=hi and r['source'].strip()):
            raise ValueError(r)
        if 0 <= (today-date.fromisoformat(r['checked_on'])).days <= 30:
            values[k,i,j].add((lo,hi))
    return {k:next(iter(v)) for k,v in values.items() if len(v)==1}

def budget(total,paid,reserve,fares):
    cash=total-paid-reserve
    if min(total,paid,reserve,cash)<0:
        raise ValueError('Cash check karein')
    if not fares or any(f is None for f in fares):
        return 'unknown',None,None
    if any(not 0<lo<=hi for lo,hi in fares):
        raise ValueError('Kiraya range check karein')
    low=sum(f[0] for f in fares)
    high=sum(f[1] for f in fares)
    return ('fit' if high<=cash else 'risk' if low<=cash else 'short'),low,high

def distance(x,y):
    from math import hypot
    return round(hypot(111000*(float(x["latitude"])-float(y["latitude"])),
                       101000*(float(x["longitude"])-float(y["longitude"]))))
