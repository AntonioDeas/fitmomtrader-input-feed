import unittest
from monitor_inputs import expiry_band
class Thresholds(unittest.TestCase):
 def test_boundaries(self):
  for hours,want in [(73,'beyond_72h'),(72,'72h'),(49,'72h'),(48,'48h'),(25,'48h'),(24,'24h'),(7,'24h'),(6,'6h'),(0,'expired'),(-1,'expired')]:self.assertEqual(expiry_band(hours*3600),want)
if __name__=='__main__':unittest.main()
