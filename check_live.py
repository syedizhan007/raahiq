import time
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

now=int(time.time())
fixture=dict(record_id='SMTA_R-2',last_seq=5,stop_seq=6,lat=24.9,lon=67.1,timestamp=now,arrival=now+360)
with patch('live_bus.fetch',return_value=[fixture]), patch('live_bus.sightings',return_value=(4,now-60)):
    app=AppTest.from_file('app.py').run()
    app.selectbox[0].select('NIPA')
    app.selectbox[1].select('Johar')
    app.run()
    app.button[0].click().run()
    assert not app.exception
    assert any('Operator GPS' in x.value for x in app.success)
    assert any('Musafir ki report' in x.value for x in app.info)
    app.selectbox[1].select('NIPA').run()
    assert not app.success
    print('Fixture arrival, report and changed search passed')
