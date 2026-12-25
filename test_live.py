from unittest import TestCase
from tempfile import TemporaryDirectory
from live_bus import arrival,sightings

class Live(TestCase):
    def test_sightings(self):
        with TemporaryDirectory() as d:
            db=d+'/bus.db'
            sightings('R',3,True,db,100)
            self.assertIsNone(sightings('R',2,False,db,120))
            self.assertIsNone(sightings('X',4,False,db,120))
            self.assertEqual(sightings('R',4,False,db,120),(3,100))
            self.assertIsNone(sightings('R',4,False,db,400))
    def test_live(self):
        bus=dict(record_id='R',stop_seq=4,last_seq=2,timestamp=190,arrival=300,lat=24.9,lon=67.1)
        self.assertEqual(arrival([bus,dict(bus,arrival=340)],'R',4,200),bus)
        for override in [dict(timestamp=100),dict(timestamp=210),dict(arrival=180),dict(lat=0),dict(last_seq=6),dict(stop_seq=1),dict(record_id='X')]:
            self.assertIsNone(arrival([dict(bus,**override)],'R',4,200))

    def test_mapping(self):
        from karachi_tracker import match
        self.assertEqual(match('SMTA_R-2','NIPA'),'code=R2&dir=0&id=12012')
        self.assertIsNone(match('SMTA_R-2','Johar'))
        self.assertIsNone(match('RQ_R-2','Nipa'))
