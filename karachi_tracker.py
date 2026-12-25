"""Map exact boarding names only to corresponding Karachi directional stop IDs."""
import json
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from functools import lru_cache
import time

BASE='https://raahiq-karachi-live.vercel.app'

@lru_cache(maxsize=1)
def directory():
    return json.loads(Path(__file__).with_name('tracker').joinpath('routes.json').read_text())

def match(key,stop):
    if not key.startswith('SMTA_'):
        return None
    code=key[5:]
    code='EV-03' if code=='EV-3' else code.replace('R-','R')
    direction='1' if code in ('R8','R11','R13') else '0'
    ids=[sid for r in directory() if (r['code'],r['dir'])==(code,direction)
         for sid,name,*_ in r['stops'] if name.strip().casefold()==stop.strip().casefold()]
    if len(ids)==1:
        return urlencode(dict(code=code,dir=direction,id=ids[0]))

def query(params):
    with urlopen(BASE+'/api/live?'+params,timeout=7) as response:
        data=json.load(response)
    if abs(time.time()-data['checked']/1000)>90:
        return None
    return data
