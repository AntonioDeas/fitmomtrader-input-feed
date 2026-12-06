import importlib.util, pathlib, unittest
from unittest.mock import patch
P=pathlib.Path(__file__).parent
spec=importlib.util.spec_from_file_location('monitor',P/'monitor_inputs.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class MonitorTests(unittest.TestCase):
 def wire(self,expiry=300000,issued=100000):
  return (f'FMT_REVIEWED_2\n3|{issued}|90000|{expiry}\nAMPGlobalUSA-Demo|MNQZ26|USD|DEMO|SOURCE_ALIGNED_R2_ORIGINAL_EXITS\nSIGNATURE|'+('ab'*256)+'\n').encode()
 @patch.object(m.subprocess,'run')
 def test_thresholds(self,_):
  for now,level in [(100000,'healthy'),(220000,'approaching'),(280000,'urgent'),(300000,'expired')]:
   self.assertEqual(m.inspect(self.wire(),'unused',now)['level'],level)
 @patch.object(m.subprocess,'run')
 def test_old_publication_does_not_mean_expired_cache(self,_):
  r=m.inspect(self.wire(),'unused',220000);self.assertFalse(r['fresh_network_admission']);self.assertEqual(r['level'],'approaching')
 @patch.object(m.subprocess,'run',side_effect=ValueError('bad signature'))
 def test_signature_failure(self,_):
  with self.assertRaises(ValueError):m.inspect(self.wire(),'unused',100000)
 @patch.object(m.subprocess,'run')
 def test_future_issue_and_excessive_window(self,_):
  for wire in [self.wire(issued=110000),self.wire(expiry=400000)]:
   with self.assertRaises(ValueError):m.inspect(wire,'unused',100000)
if __name__=='__main__':unittest.main()
