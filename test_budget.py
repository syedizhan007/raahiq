import unittest
from datetime import date
from budget_engine import *
from audit import audit
class Test(unittest.TestCase):
    def test_data(self):
        self.assertEqual(audit()['points'],2086)
    def test_direct(self):
        self.assertIn((('SMTA_R-2',6,7),),paths(load(),'NIPA','Johar'))
    def test_recovery(self):
        result=paths(load(),'NIPA','Johar',['R-2'])
        self.assertTrue(result)
        self.assertTrue(all(len(p)==2 and all('R-2' not in leg[0] for leg in p) for p in result))
    def test_direction(self):
        r={'SMTA_R-2':load()['SMTA_R-2']}
        self.assertFalse(paths(r,'Johar','NIPA'))
    def test_rick(self):
        r={'RK_rick786':load()['RK_rick786']}
        self.assertFalse(paths(r,'NIPA','Hasan Square'))
        self.assertTrue(paths(r,'NIPA','Hasan Square',rick=True))
    def test_money(self):
        self.assertEqual(budget(150,60,20,[(30,30),(40,40)]),('fit',70,70))
        self.assertEqual(budget(150,60,20,[(60,80)])[0],'risk')
        self.assertEqual(budget(150,60,20,[(80,80)])[0],'short')
        self.assertEqual(budget(150,60,20,[None])[0],'unknown')
        with self.assertRaises(ValueError):budget(50,60,0,[])
    def test_fares(self):
        r=dict(record_id='SMTA_R-2',board_seq=6,exit_seq=7,min_pkr=20,max_pkr=30,checked_on='2026-01-01',source='unit test',status='reviewed')
        def check(*rows):return prices(load(),rows,date(2026,1,5))
        self.assertTrue(check(r))
        self.assertFalse(check(r,dict(r,max_pkr=35)))
        for d in ('2025-01-01','2027-01-01'):
            self.assertFalse(check(dict(r,checked_on=d)))
    def test_two(self):
        data=paths(load(),'NIPA','Johar',two=True)
        self.assertTrue(any(len(p)==3 for p in data))
    def test_walk(self):
        def stop(id,name,lat):
            return dict(route_id=id,stop_name=name,latitude=lat,longitude=67,review_flag='')
        routes={'x':[stop('x','a',24.8),stop('x','b',24.9)],'y':[stop('y','c',24.901),stop('y','d',25)]}
        self.assertFalse(paths(routes,'a','d',walk_m=100))
        self.assertTrue(paths(routes,'a','d',walk_m=200))
        routes['y'][0]['review_flag']='disagreement'
        self.assertFalse(paths(routes,'a','d',walk_m=200))
    def test_reports(self):
        from tempfile import TemporaryDirectory
        from reports import submit
        import sqlite3
        with TemporaryDirectory() as d:
            file=d+'/db'
            submit(load(),('SMTA_R-2',6,7),40,file)
            with sqlite3.connect(file) as conn:
                self.assertEqual(conn.execute('SELECT status,fare_pkr FROM fare_reports').fetchall(),[('pending',40)])
            with self.assertRaises(ValueError):
                submit(load(),('SMTA_R-2',7,6),40,file)
