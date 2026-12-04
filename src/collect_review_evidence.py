"""Bounded official-source snapshots. Extraction assists review; never signs or publishes."""
import hashlib,json,argparse
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlparse
from source_adapters import mnq_margin,fomc_dates
SOURCES={'bls':'https://www.bls.gov/schedule/news_release/bls.ics','fomc':'https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm','sessions':'https://www.cmegroup.com/trading-hours.html','margin':'https://www.ampfutures.com/trading-info/margins','news_margin':'https://www.ampfutures.com/news/margin-changes-economic-news-releases'}
def parse_bls(raw):
 text=raw.decode('utf-8').replace('\r\n ','').replace('\r\n\t','')
 if 'BEGIN:VCALENDAR' not in text or 'END:VCALENDAR' not in text:raise ValueError('Not a complete iCalendar response')
 events=[]
 for block in text.split('BEGIN:VEVENT')[1:]:
  if 'END:VEVENT' not in block:raise ValueError('Truncated event')
  lines=block.split('END:VEVENT')[0].splitlines();fields={l.split(':',1)[0]:l.split(':',1)[1] for l in lines if ':' in l}
  summary=fields.get('SUMMARY','');matches=[label for label,needle in [('PAYROLL','Employment Situation'),('CPI','Consumer Price Index'),('PPI','Producer Price Index')] if needle.lower() in summary.lower()]
  if not matches:continue
  starts=[(k,v) for k,v in fields.items() if k.split(';')[0]=='DTSTART']
  if len(starts)!=1:raise ValueError('Missing or ambiguous event time')
  k,v=starts[0]
  if k=='DTSTART' and v.endswith('Z'):
   datetime.strptime(v,'%Y%m%dT%H%M%SZ')
  elif k in ('DTSTART;TZID=America/New_York','DTSTART;TZID=US/Eastern'):
   datetime.strptime(v,'%Y%m%dT%H%M%S')
  else:raise ValueError('Unverified event timezone')
  events.append(dict(type=matches[0],source_time=v,time_property=k,title=summary))
 if not events:raise ValueError('No named events parsed')
 return events

def collect(dest):
 dest.mkdir(parents=True,exist_ok=True);result={'retrieved_utc':datetime.now(timezone.utc).isoformat(),'automatic_authorization':False,'sources':{}}
 for name,url in SOURCES.items():
  item={'url':url,'human_review_required':True}
  try:
   with urlopen(Request(url,headers={'User-Agent':'FitMomTraderReviewedInputs/1.0'}),timeout=15) as r:
    if urlparse(r.geturl()).hostname!=urlparse(url).hostname or urlparse(r.geturl()).scheme!='https':raise ValueError('Unexpected redirect')
    raw=r.read(2000001)
    if not raw or len(raw)>2000000:raise ValueError('Invalid response size')
   h=hashlib.sha256(raw).hexdigest();(dest/(h+'.evidence')).write_bytes(raw);item.update(fetch_ok=True,sha256=h,bytes=len(raw))
   if name=='bls':item['extracted_events']=parse_bls(raw)
   elif name=='margin':item['extracted_margin']=mnq_margin(raw)
   elif name=='fomc':item['extracted_calendar']=fomc_dates(raw,datetime.now(timezone.utc).year)
  except Exception as e:item.update(fetch_or_parse_ok=False,error=f'{type(e).__name__}: {e}')
  result['sources'][name]=item
 result['manual_requirements']=['Product-specific sessions and holiday exceptions','Complete named-news exclusions including FOMC','Broker server offset verified against fresh timestamp evidence','Applicable broker margin and news-related margin changes','Commission/fee basis and continued validity of disclosed assumptions']
 (dest/'collection.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('output');v=a.parse_args();print(json.dumps(collect(Path(v.output)),indent=2))
