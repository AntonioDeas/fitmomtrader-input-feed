"""Verify an already-reviewed signed wire package before cloud delivery; cannot sign."""
import sys,tempfile,subprocess,time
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
 assert lines[2]=='AMPGlobalUSA-Demo|MNQZ26|USD|DEMO|SOURCE_ALIGNED_R2_ORIGINAL_EXITS'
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
if __name__=='__main__':
 candidate=Path(sys.argv[1]);seq=verify(candidate.read_bytes(),sys.argv[2]);latest=Path('latest.fmt')
 if latest.exists():
  old=int(latest.read_text().splitlines()[1].split('|')[0]);assert seq>old,'Replay or rollback'
 latest.write_bytes(candidate.read_bytes());print('Signed package admitted for delivery; hosted loading remains unverified.')
