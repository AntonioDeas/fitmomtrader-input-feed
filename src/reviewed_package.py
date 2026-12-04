"""Offline reviewed-package compiler. Never collects evidence or extends dates itself.
Private key stays on the reviewer's machine. Upload only the resulting signed wire file.
"""
import argparse, hashlib, json, subprocess, tempfile
from datetime import datetime, timezone
from pathlib import Path
from validate_feed import admit, stamp, require

def compile_package(p, now, previous, key, public, evidence_dir, review):
    # Explicit review binds all semantics, including evidence interpretation, to exact JSON.
    canonical=json.dumps(p,sort_keys=True,separators=(',',':')).encode()
    digest=hashlib.sha256(canonical).hexdigest()
    require(review==digest,'REVIEW_DIGEST_MISMATCH')
    for e in p['evidence']:
        f=Path(evidence_dir)/(e['sha256']+'.evidence')
        require(f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==e['sha256'],'EVIDENCE_BYTES_MISSING_OR_CHANGED')
    # Admission is performed before signing; signature_verified is subsequently proven below.
    admit(p,now,previous,signature_verified=True)
    require(len(p['offsets'])==1 and p['offsets'][0]['minutes']==0,'NATIVE_OFFSET_UNSUPPORTED')
    t=lambda s:str(int(stamp(s).timestamp()))
    o=p['offsets'][0]
    rows=['FMT_REVIEWED_2','|'.join([str(p['sequence']),t(p['issued']),t(p['valid_from']),t(p['valid_until'])]),
          'AMPGlobalUSA-Demo|MNQZ26|USD|DEMO|SOURCE_ALIGNED_R2_ORIGINAL_EXITS','1.22|2|100|20',digest,
          '|'.join([t(o['from']),t(o['until']),'0'])]
    rows += [f"{d['date']}|{int(d['allow'])}|{d['close_minute']}" for d in p['days']]
    body=('\n'.join(rows)+'\n').encode()
    with tempfile.TemporaryDirectory() as tmp:
        data=Path(tmp)/'body';sig=Path(tmp)/'signature';data.write_bytes(body)
        subprocess.run(['openssl','dgst','-sha256','-sign',str(key),'-out',str(sig),str(data)],check=True,capture_output=True)
        subprocess.run(['openssl','dgst','-sha256','-verify',str(public),'-signature',str(sig),str(data)],check=True,capture_output=True)
        signed=body+b'SIGNATURE|'+sig.read_bytes().hex().encode()+b'\n'
    require(len(signed)<=32768,'PACKAGE_TOO_LARGE')
    return signed

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('manifest');a.add_argument('--previous-sequence',required=True,type=int);a.add_argument('--key',required=True);a.add_argument('--public',required=True);a.add_argument('--evidence-dir',required=True);a.add_argument('--reviewed-sha256',required=True);a.add_argument('--output',required=True);v=a.parse_args()
    wire=compile_package(json.loads(Path(v.manifest).read_text()),datetime.now(timezone.utc),v.previous_sequence,v.key,v.public,v.evidence_dir,v.reviewed_sha256)
    with open(v.output,'xb') as f:f.write(wire)
    print('Prepared signed package; NOT deployed or remotely verified.')
