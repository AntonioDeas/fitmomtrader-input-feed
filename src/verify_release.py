"""Verify an already-reviewed signed wire package before cloud delivery; cannot sign."""
import sys,tempfile,subprocess,time,os
from pathlib import Path
from datetime import datetime,timedelta,timezone

def verify(raw,public,now=None):
 now=int(time.time()) if now is None else now
 assert 0<len(raw)<=32768 and b'\r' not in raw
 body,signature=raw.rsplit(b'SIGNATURE|',1)
 assert body.endswith(b'\n') and len(signature)==513 and signature.endswith(b'\n')
 sig=bytes.fromhex(signature[:-1].decode());assert len(sig)==256
 with tempfile.TemporaryDirectory() as d:
  b=Path(d)/'body';s=Path(d)/'sig';b.write_bytes(body);s.write_bytes(sig)
  subprocess.run(['openssl','dgst','-sha256','-verify',str(public),'-signature',str(s),str(b)],check=True,capture_output=True)
 lines=body.decode('ascii').splitlines();assert lines[0]=='FMT_REVIEWED_2'
 seq,issued,first,last=map(int,lines[1].split('|'))
 assert seq>0 and first<=issued<=now<last and now-issued<=86400 and last-issued<=259200
 assert lines[2] in {'AMPGlobalUSA-Demo|'+symbol+'|USD|DEMO|SOURCE_ALIGNED_R2_ORIGINAL_EXITS' for symbol in ('MNQZ26','MNQH27')},'Unreviewed contract or scope'
 assert lines[3]=='1.22|2|100|20' and len(bytes.fromhex(lines[4]))==32
 a,z,off=map(int,lines[5].split('|'));assert a<=first and z>=last and off==0
 days=[]
 for line in lines[6:]:
  ds,allow,close=line.split('|');day=datetime.strptime(ds,'%Y%m%d').replace(tzinfo=timezone.utc)
  assert allow in ['0','1'] and 0<=int(close)<=1440 and (allow=='0' or close=='1020')
  if days:assert day-days[-1]==timedelta(days=1)
  days.append(day)
 assert days[0].date()<=(datetime.fromtimestamp(first,timezone.utc)-timedelta(days=1)).date()
 assert days[-1].date()>=(datetime.fromtimestamp(last,timezone.utc)+timedelta(days=1)).date()
 return seq
def publish(candidate,public,latest,now=None):
 raw=Path(candidate).read_bytes();seq=verify(raw,public,now);latest=Path(latest)
 if latest.exists():
  previous=latest.read_bytes()
  if previous==raw:return False
  old=int(previous.decode('ascii').splitlines()[1].split('|')[0])
  assert seq>old,'Replay or rollback'
  prior_symbol=previous.decode('ascii').splitlines()[2].split('|')[1]
  symbol=raw.decode('ascii').splitlines()[2].split('|')[1]
  assert not (prior_symbol=='MNQH27' and symbol!='MNQH27'),'Contract rollback'
 with tempfile.NamedTemporaryFile(dir=latest.parent,delete=False) as f:
  tmp=Path(f.name);f.write(raw);f.flush();os.fsync(f.fileno())
 try:os.replace(tmp,latest)
 finally:
  if tmp.exists():tmp.unlink()
 return True
if __name__=='__main__':
 changed=publish(sys.argv[1],sys.argv[2],'latest.fmt')
 print('Signed package admitted for delivery; hosted loading remains unverified.' if changed else 'Identical verified package already published; no change.')
