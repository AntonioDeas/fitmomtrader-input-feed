"""Bounded public-source collection. No keys, signing, package publication or orders."""
import json,hashlib,time,urllib.request,urllib.error
from urllib.parse import urlparse
from pathlib import Path
from datetime import datetime,timezone,timedelta
from calendar_sources import parse_ics,parse_month,crosscheck,parse_holidays,parse_rolls
from source_adapters import mnq_margin,fomc_dates
from official_regular_sessions import extract as parse_regular
# All endpoints are published official pages. No alternate identities/proxies/cookies.
URLS={'bls_ics':['https://www.bls.gov/schedule/news_release/bls.ics'], 'sessions':['https://www.cmegroup.com/trading-hours','https://www.cmegroup.com/trading-hours.html'],'rolls':['https://www.cmegroup.com/trading/equity-index/rolldates.html'],'fomc':['https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm'],'margin':['https://www.ampfutures.com/trading-info/margins'],'regular_sessions':['https://www.ampfutures.com/trading-info/trading-hours'],'news_margin':['https://www.ampfutures.com/news/margin-changes-economic-news-releases']}
ALLOWED={'www.bls.gov','www.cmegroup.com','www.federalreserve.gov','www.ampfutures.com'}
class OfficialRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if urlparse(newurl).scheme!='https' or urlparse(newurl).hostname not in ALLOWED:raise ValueError('Unapproved redirect')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,dest):
 attempts=[]
 for n in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'FitMomTraderOfficialCalendarReview/1.0','Accept':'text/html,text/calendar'})
   with urllib.request.build_opener(OfficialRedirect).open(req,timeout=15) as r:
    raw=r.read(2000001)
    if not raw or len(raw)>2000000:raise ValueError('Empty/oversized response')
    digest=hashlib.sha256(raw).hexdigest();(dest/(digest+'.evidence')).write_bytes(raw)
    return raw,{'url':url,'final_url':r.geturl(),'http_status':r.status,'retrieved_utc':datetime.now(timezone.utc).isoformat(),'sha256':digest,'bytes':len(raw),'last_modified':r.headers.get('Last-Modified'),'date_header':r.headers.get('Date'),'attempts':attempts+[{'status':r.status}]}
  except urllib.error.HTTPError as e:
   attempts.append({'status':e.code});retry=e.code in (429,500,502,503,504)
   if not retry or n==2:raise ValueError(f'HTTP {e.code}; attempts={attempts}') from e
  except (TimeoutError,urllib.error.URLError) as e:
   attempts.append({'transport_error':type(e).__name__})
   if n==2:raise ValueError(f'Transport failure; attempts={attempts}') from e
  time.sleep(2**n)
def collect(dest,now=None):
 now=now or datetime.now(timezone.utc);dest.mkdir(parents=True,exist_ok=True);sources={};provenance={}
 def source(name,urls,parser):
  errors=[]
  for u in urls:
   try:
    raw,meta=fetch(u,dest);value=parser(raw);sources[name]={'fetch_ok':True,'semantic_parse_ok':True,'parsed':value,'selected_source':meta,'prior_failures':errors};provenance[name]=meta;return value
   except Exception as e:errors.append({'url':u,'error':str(e)})
  sources[name]={'fetch_ok':False,'semantic_parse_ok':False,'failures':errors};return None
 months=sorted({(now.year,now.month),((now+timedelta(hours=72)).year,(now+timedelta(hours=72)).month)})
 named=[]
 for y,m in months:
  name=f'bls_{y}_{m:02}'
  a=source(name+'_ics',URLS['bls_ics'],lambda raw:parse_ics(raw,y,m))
  b=source(name+'_html',[f'https://www.bls.gov/schedule/{y}/{m:02}_sched_list.htm'],lambda raw:parse_month(raw,y,m))
  # Each official representation can serve as fallback; two successful sources must agree.
  try:
   if a is not None and b is not None:value=crosscheck(a,b);mode='CROSSCHECKED'
   elif a is not None or b is not None:value=a if a is not None else b;mode='SINGLE_OFFICIAL_SOURCE_REVIEW_REQUIRED'
   else:raise ValueError('No valid BLS representation')
   named+=value;sources[name]={'fetch_ok':True,'semantic_parse_ok':True,'mode':mode,'parsed':value}
  except Exception as e:sources[name]={'fetch_ok':False,'semantic_parse_ok':False,'error':str(e)}
 source('sessions',URLS['sessions'],lambda raw:parse_holidays(raw,now.year))
 source('rolls',URLS['rolls'],parse_rolls)
 source('fomc',URLS['fomc'],lambda raw:fomc_dates(raw,now.year))
 source('margin',URLS['margin'],mnq_margin)
 source('regular_sessions',URLS['regular_sessions'],parse_regular)
 source('news_margin',URLS['news_margin'],lambda raw:{'review_required':True,'recognized':bool(b'margin' in raw.lower())} if b'margin' in raw.lower() else (_ for _ in ()).throw(ValueError('Unrecognized margin notice')))
 required=['sessions','rolls','fomc','margin','regular_sessions','news_margin']+[f'bls_{y}_{m:02}' for y,m in months]
 failures=[n for n in required if not sources[n]['semantic_parse_ok']]
 result={'retrieved_utc':now.isoformat(),'sources':sources,'required_sources':required,'failures':failures,'collection_valid':not failures,'automatic_authorization':False,'named_bls_events':named,'manual_requirements':['Verify broker sessions/time offset against fresh market data','Review product-specific holiday exceptions; all intersecting holiday windows remain blocked','Review applicable fees, account margin and economic-news margin rules','Review source discrepancies or single-source fallback','Current flat exposure, hosted risk preservation and exact deployment identity','Exact evidence-bound manifest review and local signing; no automatic approval']}
 (dest/'collection.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
 import sys
 r=collect(Path(sys.argv[1]));print(json.dumps({'collection_valid':r['collection_valid'],'failures':r['failures'],'automatic_authorization':False}));sys.exit(0 if r['collection_valid'] else 1)
