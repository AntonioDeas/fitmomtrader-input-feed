"""Read-only public-feed monitoring. Never signs, publishes or authorizes entries."""
import hashlib, json, subprocess, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen

URL = 'https://raw.githubusercontent.com/AntonioDeas/fitmomtrader-input-feed/reviewed-feed/latest.fmt'

# Cached broker specification reviewed December 12, 2026. Advisory only:
# deployment must reverify the actual broker expiration and successor contract.
ROLL_CUTOFFS = {'MNQZ26':1797033540,'MNQH27':1804895940}
ROLL_CUTOFF_UTC = 1797033540  # 2026-12-11 23:59 UTC, expiration minus 7 days

def expiry_band(remaining):
    for hours in (0,6,24,48,72):
        if remaining <= hours*3600:return 'expired' if hours==0 else str(hours)+'h'
    return 'beyond_72h'

def operational_alerts(now, issued, cutoff=ROLL_CUTOFF_UTC):
    alerts = []
    if now >= cutoff:
        alerts.append('CONTRACT_ROLL_BLACKOUT_REQUIRES_VERIFIED_MIGRATION')
    elif cutoff-now <= 7*86400:
        alerts.append('CONTRACT_ROLL_APPROACHING_PREPARE_SUCCESSOR')
    if now-issued > 86400:
        alerts.append('PUBLICATION_TOO_OLD_FOR_FRESH_NETWORK_ADMISSION')
    return alerts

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
    scopes={'AMPGlobalUSA-Demo|'+s+'|USD|DEMO|SOURCE_ALIGNED_R2_ORIGINAL_EXITS':s for s in ROLL_CUTOFFS}
    if lines[0] != 'FMT_REVIEWED_2' or lines[2] not in scopes:
        raise ValueError('Unexpected scope/schema')
    sequence, issued, start, expiry = map(int, lines[1].split('|'))
    if not sequence > 0 or not start <= issued <= now or not 0 < expiry-issued <= 259200:
        raise ValueError('Invalid signed coverage window')
    remaining = expiry-now
    level = 'expired' if remaining <= 0 else 'urgent' if remaining <= 21600 else 'approaching' if remaining <= 86400 else 'healthy'
    coverage_level = level
    symbol=scopes[lines[2]];cutoff=ROLL_CUTOFFS[symbol]
    alerts = operational_alerts(now, issued, cutoff)
    if level != 'expired' and 'CONTRACT_ROLL_BLACKOUT_REQUIRES_VERIFIED_MIGRATION' in alerts:
        level = 'urgent'
    elif level == 'healthy' and alerts:
        level = 'approaching'
    return dict(sequence=sequence, expiry_utc=expiry, hours_remaining=round(remaining/3600, 2),
                level=level, body_sha256=hashlib.sha256(body).hexdigest(),
                coverage_level=coverage_level, alerts=alerts, error='; '.join(alerts),
                notification_band=expiry_band(remaining),
                thresholds_reached=[h for h in (72,48,24,6,0) if remaining<=h*3600],
                successor_preparation_due=remaining<=72*3600,
                symbol=symbol, rollover_cutoff_utc=cutoff,
                rollover_basis='Cached broker '+symbol+' expiry minus existing 7-day guard; reverify before migration',
                fresh_network_admission=now-issued <= 86400,
                hosted_acceptance='UNKNOWN: public-feed monitoring cannot read VPS journals',
                market_data='UNKNOWN: no hosted telemetry available to this public monitor',
                evaluations='UNKNOWN: no hosted telemetry available to this public monitor',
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

