import unittest
from calendar_sources import *
def ics(month=12):
 return ('BEGIN:VCALENDAR\n'+''.join(f'BEGIN:VEVENT\nUID:{k}\nDTSTART;TZID=US-Eastern:2026{month:02}{d:02}T083000\nSUMMARY:{name}\nEND:VEVENT\n' for (k,name),d in zip(NEWS.items(),(4,10,15)))+'END:VCALENDAR').encode()
def monthly():
 return ('December 2026 All times on calendar are Eastern Time<table>'+''.join(f'<tr><td>{date(2026,12,d).strftime("%A, %B %d, %Y")}</td><td>08:30 AM</td><td>{name}</td></tr>' for name,d in zip(NEWS.values(),(4,10,15)))+'</table>').encode()
class Calendars(unittest.TestCase):
 def test_official_alias_and_crosscheck(self):self.assertEqual(crosscheck(parse_ics(ics(),2026,12),parse_month(monthly(),2026,12))[0]['utc'],'2026-12-04T13:30:00+00:00')
 def test_summer_dst(self):self.assertEqual(parse_ics(ics(7),2026,7)[0]['utc'],'2026-07-04T12:30:00+00:00')
 def test_missing_event(self):
  with self.assertRaises(ValueError):parse_ics(ics().replace(b'Producer Price Index',b'Unknown release'),2026,12)
 def test_duplicate_event(self):
  x=ics();event=x.split(b'BEGIN:VEVENT')[1].split(b'END:VEVENT')[0]
  with self.assertRaises(ValueError):parse_ics(x.replace(b'END:VCALENDAR',b'BEGIN:VEVENT'+event+b'END:VEVENT\nEND:VCALENDAR'),2026,12)
 def test_wrong_month(self):
  with self.assertRaises(ValueError):parse_month(monthly(),2027,1)
 def test_missing_timezone(self):
  with self.assertRaises(ValueError):parse_month(monthly().replace(b'All times on calendar are Eastern Time',b''),2026,12)
 def test_disagreement(self):
  a=parse_ics(ics(),2026,12);b=parse_month(monthly(),2026,12);b[0]['utc']='changed'
  with self.assertRaises(ValueError):crosscheck(a,b)
 def test_200_error_page(self):
  for fn in (lambda:parse_ics(b'<html>Access denied</html>',2026,12),lambda:parse_month(b'<html>Access denied</html>',2026,12),lambda:parse_holidays(b'<html>Access denied</html>',2026),lambda:parse_rolls(b'<html>Access denied</html>')):
   with self.assertRaises(ValueError):fn()
 def test_unknown_timezone(self):
  with self.assertRaises(ValueError):parse_ics(ics().replace(b'US-Eastern',b'UTC_FAKE'),2026,12)
 def test_holiday_crossyear(self):self.assertEqual(parse_range('31 December 2026 - 1 January 2027')['through'],'2027-01-01')
 def test_bad_range(self):
  with self.assertRaises(ValueError):parse_range('1 - 31 December 2026')
 def test_roll_duplicate(self):
  row='<tr>'+''.join('<td>'+x+'</td>' for x in ['2026','12','12/18','12/14','12/11','12/7'])+'</tr>'
  with self.assertRaises(ValueError):parse_rolls(('Equity Index Roll Dates U.S. Indexes'+row+row).encode())
if __name__=='__main__':unittest.main()
