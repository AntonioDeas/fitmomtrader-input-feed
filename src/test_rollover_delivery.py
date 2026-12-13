import unittest,tempfile,subprocess
from pathlib import Path
from datetime import datetime,timezone,timedelta
from verify_release import verify,publish
from monitor_inputs import inspect,ROLL_CUTOFFS
class Delivery(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.key=cls.root/'TEST_ONLY.pem';cls.pub=cls.root/'TEST_ONLY_public.pem'
  subprocess.run(['openssl','genrsa','-out',str(cls.key),'2048'],check=True,capture_output=True)
  subprocess.run(['openssl','rsa','-in',str(cls.key),'-pubout','-out',str(cls.pub)],check=True,capture_output=True)
  cls.now=1797129000
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def wire(self,symbol='MNQH27',seq=5,age=60,scope='DEMO',policy='1.22|2|100|20'):
  first=self.now-3600;issued=self.now-age;last=self.now+3600
  start=datetime.fromtimestamp(first,timezone.utc).date()-timedelta(days=1);end=datetime.fromtimestamp(last,timezone.utc).date()+timedelta(days=1)
  dates=[]
  while start<=end:dates.append(start.strftime('%Y%m%d')+'|0|0');start+=timedelta(days=1)
  body=('\n'.join(['FMT_REVIEWED_2',f'{seq}|{issued}|{min(first,issued)}|{last}',f'AMPGlobalUSA-Demo|{symbol}|USD|{scope}|SOURCE_ALIGNED_R2_ORIGINAL_EXITS',policy,'0'*64,f'{min(first,issued)}|{last}|0']+dates)+'\n').encode()
  b=self.root/'body';sig=self.root/'sig';b.write_bytes(body);subprocess.run(['openssl','dgst','-sha256','-sign',str(self.key),'-out',str(sig),str(b)],check=True,capture_output=True)
  return body+b'SIGNATURE|'+sig.read_bytes().hex().encode()+b'\n'
 def test_reviewed_contracts(self):
  for s in ROLL_CUTOFFS:self.assertEqual(verify(self.wire(s),self.pub,self.now),5)
 def test_unreviewed_scope(self):
  for kw in ({'symbol':'MNQM27'},{'scope':'REAL'},{'policy':'0|0|1|0'}):
   with self.assertRaises(AssertionError):verify(self.wire(**kw),self.pub,self.now)
 def test_stale_publication(self):
  with self.assertRaises(AssertionError):verify(self.wire(age=86401),self.pub,self.now)
 def test_tamper(self):
  with self.assertRaises(subprocess.CalledProcessError):verify(self.wire().replace(b'1.22|',b'1.23|'),self.pub,self.now)
 def test_monotonic_atomic_and_idempotent(self):
  latest=self.root/'latest.fmt';candidate=self.root/'candidate.fmt';latest.write_bytes(self.wire('MNQZ26',4));candidate.write_bytes(self.wire())
  self.assertTrue(publish(candidate,self.pub,latest,self.now));self.assertFalse(publish(candidate,self.pub,latest,self.now));before=latest.read_bytes()
  for s,seq in [('MNQZ26',6),('MNQH27',4)]:
   candidate.write_bytes(self.wire(s,seq))
   with self.assertRaises(AssertionError):publish(candidate,self.pub,latest,self.now)
   self.assertEqual(latest.read_bytes(),before)
 def test_monitor_contract_specific(self):
  old=inspect(self.wire('MNQZ26'),self.pub,self.now);new=inspect(self.wire(),self.pub,self.now)
  self.assertIn('CONTRACT_ROLL_BLACKOUT_REQUIRES_VERIFIED_MIGRATION',old['alerts']);self.assertNotIn('CONTRACT_ROLL_BLACKOUT_REQUIRES_VERIFIED_MIGRATION',new['alerts']);self.assertEqual(new['symbol'],'MNQH27');self.assertFalse(new['authorizes_trading'])
if __name__=='__main__':unittest.main()
