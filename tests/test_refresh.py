import unittest
from unittest.mock import patch
from scripts import refresh as r


class Refresh(unittest.TestCase):
    def test_sentinel(self):
        with patch.dict(r.CONFIG,min_city_rows=1):
            data=r.outlets(b'date,discharge_type,one,two,three,new\n2025-01-01,Gravity,1,0,,3.1')
            self.assertEqual(data['rows'][0][-1],[[0,None],[1,0.0],[3,3.1]])

    def test_missing_and_bad_count(self):
        with patch.dict(r.CONFIG,min_federal_rows=1):
            test=[100,2020,'owner','name','town','Quebec',None,None,None,'No Data / Pas de données',3]
            self.assertIsNone(r.counts(iter([r.HEADERS,test]))['rows'][0][7])
            with self.assertRaises(ValueError):
                r.counts(iter([r.HEADERS,test[:-2]+[4,3]]))

    def test_new_year_does_not_infer_split(self):
        data=r.annual('In 2099, there were 1,241 combined sewer overflow (CSO) events with an estimated discharge of 1,234 ML',{})
        self.assertTrue(data['pending'])
        self.assertNotIn('runoff',data['rows'][-1])

    def test_immutable_revisions(self):
        info,content=r.merge('city',b'a','city',{'last':2025,'rows':[1]},None)
        again,_=r.merge('city',b'b','city',{'last':2025,'rows':[1]},info)
        self.assertEqual(again,info)
        updated,_=r.merge('city',b'c','city',{'last':2025,'rows':[2]},info)
        self.assertNotEqual(updated['file'],info['file'])
        with self.assertRaises(ValueError):
            r.merge('city',b'd','city',{'last':2024,'rows':[2]},info)
