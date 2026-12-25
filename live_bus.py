"""Short-lived sightings and operator stop predictions. No rider location history."""
import json
import os
import sqlite3
import time
from contextlib import closing
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

TTL = 300

def sightings(route, stop, report=False, db=None, now=None):
    now = int(time.time() if now is None else now)
    url = os.getenv("FARE_DATABASE_URL") if db is None else None
    if url:
        import psycopg
        conn = psycopg.connect(url, connect_timeout=4)
        mark = '%s'
    else:
        conn = sqlite3.connect(db or 'pending.sqlite3', timeout=3)
        mark = '?'
    with closing(conn), conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS bus_sightings (
          route TEXT, seq INTEGER, seen BIGINT, PRIMARY KEY(route, seq))""")
        conn.execute(f'DELETE FROM bus_sightings WHERE seen <= {mark}', (now-TTL,))
        if report:
            conn.execute(f"""INSERT INTO bus_sightings VALUES ({mark},{mark},{mark})
              ON CONFLICT(route,seq) DO UPDATE SET seen=excluded.seen
              WHERE bus_sightings.seen < excluded.seen""", (route, stop, now))
        return conn.execute(f"""SELECT seq, seen FROM bus_sightings
          WHERE route={mark} AND seq<={mark} AND seen<={mark}
          ORDER BY seen DESC,seq DESC LIMIT 1""", (route,stop,now)).fetchone()

def fetch():
    url = os.getenv('BUS_FEED_URL','')
    if not url:
        return []
    if urlsplit(url).scheme != 'https':
        raise ValueError('HTTPS required')
    headers = {'Accept':'application/json'}
    if os.getenv('BUS_FEED_TOKEN'):
        headers['Authorization']='Bearer '+os.environ['BUS_FEED_TOKEN']
    req = Request(url, headers=headers)
    if 'Authorization' in headers:
        req.remove_header('Authorization')
        req.add_unredirected_header('Authorization',headers['Authorization'])
    with urlopen(req, timeout=4) as response:
        raw = response.read(1000001)
        if len(raw)>1000000:
            raise ValueError('feed too large')
        data=json.loads(raw)
        if not isinstance(data,list):
            raise ValueError('expected predictions')
        return data

def arrival(data, route, board, now):
    valid=[]
    for row in data:
        if not isinstance(row,dict) or row.get('record_id')!=route:
            continue
        if not all(type(row.get(k)) is int for k in ('stop_seq','last_seq','timestamp','arrival')):
            continue
        if row['stop_seq']!=board or not 1<=row['last_seq']<=board:
            continue
        if not (0<=now-row['timestamp']<=90 and now<=row['arrival']<=now+7200):
            continue
        if not all(type(row.get(k)) in (int,float) for k in ('lat','lon')):
            continue
        if 24.6<=row['lat']<=25.45 and 66.55<=row['lon']<=68.1:
            valid.append(row)
    return min(valid,key=lambda x:x['arrival'],default=None)
