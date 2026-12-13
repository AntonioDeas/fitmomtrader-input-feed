"""Official calendar parsers: extraction/consistency evidence, never trading authorization."""
import re,html,calendar
from html.parser import HTMLParser
from datetime import datetime,date,timedelta,timezone
from zoneinfo import ZoneInfo
NEWS={'PAYROLL':'Employment Situation','CPI':'Consumer Price Index','PPI':'Producer Price Index'}
def need(x,msg):
 if not x:raise ValueError(msg)
def flat(s):return ' '.join(html.unescape(re.sub('<[^>]*>',' ',s)).split())
def rows(s):
 return [[flat(c) for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',r,re.S|re.I)] for r in re.findall(r'<tr\b[^>]*>(.*?)</tr>',s,re.S|re.I)]
def kind(s):return next((k for k,n in NEWS.items() if s.lower().startswith(n.lower())),None)
def normalized(k,t):return {'kind':k,'local':t.isoformat(),'utc':t.astimezone(timezone.utc).isoformat()}
def validate_month(events,year,month):
 selected=[e for e in events if datetime.fromisoformat(e['local']).year==year and datetime.fromisoformat(e['local']).month==month]
 keys=[(e['kind'],e['utc']) for e in selected];need(len(keys)==len(set(keys)),'Duplicate named event')
 need({e['kind'] for e in selected}==set(NEWS),'Missing payroll/CPI/PPI event; exceptional schedule requires review')
 for k in NEWS:need(sum(e['kind']==k for e in selected)==1,'Unexpected multiple monthly named events')
 return sorted(selected,key=lambda e:e['utc'])
def parse_ics(raw,year,month):
 s=re.sub(r'\r?\n[ \t]','',raw.decode('utf-8-sig'));need(s.strip().startswith('BEGIN:VCALENDAR') and s.strip().endswith('END:VCALENDAR'),'Incomplete ICS')
 need(s.count('BEGIN:VEVENT')==s.count('END:VEVENT'),'Truncated VEVENT');events=[]
 for b in s.split('BEGIN:VEVENT')[1:]:
  fields={}
  for l in b.split('END:VEVENT')[0].splitlines():
   if ':' in l:
    k,v=l.split(':',1);need(k not in fields,'Duplicate ICS property');fields[k]=v
  k=kind(fields.get('SUMMARY',''))
  if not k:continue
  starts=[(a,v) for a,v in fields.items() if a.split(';')[0]=='DTSTART'];need(len(starts)==1,'Missing or duplicate DTSTART');prop,value=starts[0]
  if prop=='DTSTART' and value.endswith('Z'):t=datetime.strptime(value,'%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).astimezone(ZoneInfo('America/New_York'))
  else:
   need(prop in {'DTSTART;TZID=US-Eastern','DTSTART;TZID=US/Eastern','DTSTART;TZID=America/New_York'},'Unsupported timezone')
   naive=datetime.strptime(value,'%Y%m%dT%H%M%S');t=naive.replace(tzinfo=ZoneInfo('America/New_York'))
   need(t.astimezone(timezone.utc).astimezone(ZoneInfo('America/New_York')).replace(tzinfo=None)==naive,'Nonexistent DST time')
   need(t.utcoffset()==t.replace(fold=1).utcoffset(),'Ambiguous DST time')
  events.append(normalized(k,t))
 return validate_month(events,year,month)
def parse_month(raw,year,month):
 s=raw.decode('utf-8-sig');text=flat(s);need(f'{calendar.month_name[month]} {year}' in text and 'All times on calendar are Eastern Time' in text,'Wrong month or timezone marker');events=[]
 for r in rows(s):
  if len(r)!=3 or not re.match(r'\w+, \w+ \d{2}, \d{4}$',r[0]):continue
  k=kind(r[2])
  if k:
   t=datetime.strptime(r[0]+' '+r[1],'%A, %B %d, %Y %I:%M %p').replace(tzinfo=ZoneInfo('America/New_York'));events.append(normalized(k,t))
 return validate_month(events,year,month)
def crosscheck(a,b):need(a==b,'ICS/monthly calendar disagreement');return a

def parse_range(s):
 s=s.replace('–','-').replace('—','-');s=' '.join(s.split())
 m=re.fullmatch(r'(\d{1,2})\s*-\s*(\d{1,2}) (\w+) (\d{4})',s)
 if m:a,b,mon,y=m.groups();first=datetime.strptime(f'{a} {mon} {y}','%d %B %Y').date();last=datetime.strptime(f'{b} {mon} {y}','%d %B %Y').date()
 else:
  m=re.fullmatch(r'(\d{1,2} \w+ \d{4})\s*-\s*(\d{1,2} \w+ \d{4})',s);need(m,'Unrecognized holiday range');first,last=(datetime.strptime(x,'%d %B %Y').date() for x in m.groups())
 need(first<=last and (last-first).days<=7,'Invalid holiday range');return {'from':first.isoformat(),'through':last.isoformat()}
def parse_holidays(raw,year):
 s=raw.decode('utf-8');need('U.S. Central Time' in flat(s),'Missing CME timezone marker')
 m=re.search(r'<h[1-6][^>]*>\s*'+str(year)+r' CME Globex Trading Schedule\s*</h[1-6]>(.*?)(?=<h[1-6]|\Z)',s,re.S|re.I)
 need(m,'Year-specific Globex section missing');rs=rows(m[1]);out=[]
 for r in rs:
  if len(r)==3 and r[0]!='U.S. HOLIDAY':out.append({'name':r[0],**parse_range(r[1])})
 need(len(out)==11 and len({(r['name'],r['from']) for r in out})==11,'Missing, duplicate or changed holiday table')
 need(any(r['name']=='Christmas' for r in out) and any(r['name']=='Thanksgiving' for r in out),'Holiday labels missing')
 return {'year':year,'holiday_windows':out,'timezone':'America/Chicago','policy':'All intersecting dates blocked; product-specific shortened sessions NOT authorized','product_specific_hours_verified':False}
def parse_rolls(raw):
 s=raw.decode('utf-8');need('Equity Index Roll Dates' in flat(s) and 'U.S. Indexes' in flat(s),'Not official equity roll table');out=[]
 for r in rows(s):
  if len(r)==6 and re.fullmatch(r'20\d\d',r[0]):
   y,mo=int(r[0]),int(r[1]);ex=datetime.strptime(f'{y}/{r[2]}','%Y/%m/%d').date();roll=datetime.strptime(f'{y}/{r[3]}','%Y/%m/%d').date();need(mo in (3,6,9,12) and ex.month==mo and roll.month==mo and 0<(ex-roll).days<=7,'Bad roll row');out.append({'year':y,'month':mo,'expiration':ex.isoformat(),'customary_roll':roll.isoformat()})
 need(out and len({(r['year'],r['month']) for r in out})==len(out),'Missing/duplicate roll rows');return out
