"""Read-only public-feed monitoring. Never signs, publishes or authorizes entries."""
import hashlib, json, subprocess, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen

URL = 'https://raw.githubusercontent.com/AntonioDeas/fitmomtrader-input-feed/reviewed-feed/latest.fmt'

def inspect(raw, public_key, now):
    if not 0 < len(raw) <= 32768 or b'\r' in raw:
        raise ValueError('Invalid package size/encoding')
    body, encoded = raw.rsplit(b'SIGNATURE|', 1)
    if len(encoded) != 513 or not encoded.endswith(b'\n'):
        raise ValueError('Invalid signature encoding')
    signature = bytes.fromhex(encoded[:-1].decode('ascii'))
    with tempfile.TemporaryDirectory() as directory:
        p = Path(directory); (p/'body').write_bytes(body); (p/'sig').write_bytes(signature)
        subprocess.run(['openssl', 'dgst', '-sha256', '-verify', str(public_key),
                        '-signature', str(p/'sig'), str(p/'body')], check=True, capture_output=True)
    lines = body.decode('ascii').splitlines()
    if lines[0] != 'FMT_REVIEWED_2' or lines[2] != 'AMPGlobalUSA-Demo|MNQZ26|USD|DEMO|SOURCE_ALIGNED_R2_ORIGINAL_EXITS':
        raise ValueError('Unexpected scope/schema')
    sequence, issued, start, expiry = map(int, lines[1].split('|'))
    if not sequence > 0 or not start <= issued <= now or not 0 < expiry-issued <= 259200:
        raise ValueError('Invalid signed coverage window')
    remaining = expiry-now
    level = 'expired' if remaining <= 0 else 'urgent' if remaining <= 21600 else 'approaching' if remaining <= 86400 else 'healthy'
    return dict(sequence=sequence, expiry_utc=expiry, hours_remaining=round(remaining/3600, 2),
                level=level, body_sha256=hashlib.sha256(body).hexdigest(),
                fresh_network_admission=now-issued <= 86400,
                hosted_acceptance='UNKNOWN: public-feed monitoring cannot read VPS journals',
                authorizes_trading=False)

def main(public_key):
    try:
        with urlopen(Request(URL, headers={'User-Agent':'FitMomTraderReadOnlyMonitor/1.0'}), timeout=20) as response:
            if response.geturl() != URL: raise ValueError('Unexpected feed redirect')
            raw=response.read(32769)
        result=inspect(raw, public_key, int(time.time()))
    except Exception as error:
        result=dict(level='failure', error=type(error).__name__+': '+str(error), authorizes_trading=False)
    Path('monitor-result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))

if __name__ == '__main__':
    import sys
    main(sys.argv[1])
