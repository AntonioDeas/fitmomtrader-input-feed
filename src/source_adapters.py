"""Conservative extraction, not trading authorization or completeness certification."""
from html.parser import HTMLParser
from datetime import date
from decimal import Decimal
import re,calendar
class TableRows(HTMLParser):
 def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None
 def handle_starttag(self,tag,attrs):
  if tag=='tr':self.row=[]
  if tag in ('td','th') and self.row is not None:self.cell=[]
 def handle_data(self,data):
  if self.cell is not None:self.cell.append(data)
 def handle_endtag(self,tag):
  if tag in ('td','th') and self.cell is not None:self.row.append(' '.join(''.join(self.cell).split()));self.cell=None
  if tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None

def mnq_margin(raw):
 p=TableRows();p.feed(raw.decode('utf-8'));rows=[r for r in p.rows if len(r)>1 and r[1]=='MNQ']
 if len(rows)!=1:raise ValueError('Missing or ambiguous MNQ row')
 r=rows[0]
 if len(r)!=6 or r[:4]!=['Micro E-mini Nasdaq-100','MNQ','MNQ','CME']:raise ValueError('Margin table schema changed')
 def dollars(v):
  if not re.fullmatch(r'\$[0-9,]+\.[0-9]{2}',v):raise ValueError('Unrecognized currency amount')
  return Decimal(v[1:].replace(',',''))
 maintenance,day=map(dollars,r[4:])
 if not 0<day<=maintenance:raise ValueError('Invalid margin ordering')
 return {'symbol':'MNQ','maintenance_usd':str(maintenance),'day_usd':str(day),'matches_frozen_floor':day==100,'can_authorize_trading':False,'limitations':'Does not certify news-margin overrides, account-specific margin or future stability.'}

def fomc_dates(raw,year):
 text=raw.decode('utf-8');anchor=f'{year} FOMC Meetings'
 if text.count(anchor)!=1:raise ValueError('Missing or ambiguous year heading')
 section=text.split(anchor,1)[1].split('<h4',1)[0]
 months=re.findall(r'class="[^"]*fomc-meeting__month[^\"]*"[^>]*>\s*<strong>([^<]+)</strong>',section)
 dates=re.findall(r'class="[^"]*fomc-meeting__date[^\"]*"[^>]*>([^<]+)</div>',section)
 if not months or len(months)!=len(dates):raise ValueError('Incomplete calendar structure')
 out=[]
 for m,d in zip(months,dates):
  if m not in list(calendar.month_name):raise ValueError('Unrecognized month')
  m=list(calendar.month_name).index(m);d=d.strip().rstrip('*')
  if not re.fullmatch(r'\d{1,2}(?:-\d{1,2})?',d):raise ValueError('Unrecognized meeting date')
  parts=list(map(int,d.split('-')));first,last=parts[0],parts[-1]
  if first>last or last-first>2:raise ValueError('Unrecognized meeting span')
  out.append({'first':date(year,m,first).isoformat(),'last':date(year,m,last).isoformat(),'decision_date':date(year,m,last).isoformat()})
 if out!=sorted(out,key=lambda x:x['first']) or len({x['first'] for x in out})!=len(out):raise ValueError('Unordered or duplicate meetings')
 return {'year':year,'scheduled_meetings':out,'can_authorize_trading':False,'limitations':'Scheduled meetings only; does not establish unscheduled announcements, complete news coverage or release time.'}
