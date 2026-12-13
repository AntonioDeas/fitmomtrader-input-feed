"""Official AMP regular-session evidence supplement; never replaces holiday review."""
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,sys,re
URL='https://www.ampfutures.com/trading-info/trading-hours'
class Rows(HTMLParser):
 def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None
 def handle_starttag(self,tag,attrs):
  if tag=='tr':self.row=[]
  if tag in ('td','th') and self.row is not None:self.cell=[]
 def handle_data(self,text):
  if self.cell is not None:self.cell.append(text)
 def handle_endtag(self,tag):
  if tag in ('td','th') and self.cell is not None:self.row.append(' '.join(''.join(self.cell).split()));self.cell=None
  if tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None
def extract(raw):
 text=raw.decode('utf-8');p=Rows();p.feed(text)
 if 'U.S. Central Time (Chicago)' not in text:raise ValueError('Timezone statement missing')
 rows=[r for r in p.rows if len(r)>1 and r[1]=='MNQ']
 if len(rows)!=1:raise ValueError('Missing or ambiguous MNQ row')
 r=rows[0]
 if len(r)!=6 or r[:4]!=['Micro E-mini Nasdaq-100','MNQ','MNQ','CME']:raise ValueError('Session table schema changed')
 if r[4:]!=['5:00 PM','4:00 PM']:raise ValueError('Regular-session change requires review')
 return {'symbol':'MNQ','timezone':'America/Chicago','open_local':'17:00','close_local':'16:00','overnight':True,'holiday_exceptions_verified':False,'broker_session_table_verified':False,'authorizes_trading':False}
def collect(dest):
 dest.mkdir(parents=True,exist_ok=True);r={'url':URL,'retrieved_utc':datetime.now(timezone.utc).isoformat(),'automatic_authorization':False,'human_review_required':True}
 try:
  with urlopen(Request(URL,headers={'User-Agent':'FitMomTraderReviewedInputs/1.0'}),timeout=20) as response:
   if response.geturl()!=URL:raise ValueError('Unexpected redirect')
   raw=response.read(2000001)
  if not 0<len(raw)<=2000000:raise ValueError('Invalid response size')
  digest=hashlib.sha256(raw).hexdigest();(dest/(digest+'.evidence')).write_bytes(raw)
  r.update(sha256=digest,extracted=extract(raw),fetch_parse_ok=True)
 except Exception as e:r.update(fetch_parse_ok=False,error=str(e))
 r['limitations']='Regular sessions only. BLS named-news, CME holiday exceptions, broker-specific session and timestamp checks remain separate mandatory review. This supplement cannot clear those failures or sign inputs.'
 (dest/'regular-session-result.json').write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
 r=collect(Path(sys.argv[1]));print(json.dumps(r));sys.exit(0 if r['fetch_parse_ok'] else 1)
