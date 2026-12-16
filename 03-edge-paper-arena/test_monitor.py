import tempfile
import unittest
from pathlib import Path
from monitor import make_demo,read_db

class TestMonitor(unittest.TestCase):
    def test_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);make_demo(path);p=path/'daily-base.sqlite'; before=p.read_bytes()
            r=read_db(p);self.assertEqual(r['closed'],3);self.assertAlmostEqual(r['realized_equity'],20.37)
            self.assertIsNone(r['wallet_equity']);self.assertEqual(before,p.read_bytes())
            self.assertGreater(r['realized_drawdown_pct'],0)
if __name__=='__main__': unittest.main()
