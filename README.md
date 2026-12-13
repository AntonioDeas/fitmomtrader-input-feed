# FitMomTrader reviewed operating-input feed
Updated 2026-12-13 UTC. DEMO-only maintenance; this repository does not authorize live trading.

The `reviewed-feed` branch serves signed `latest.fmt`. Package 4 is currently published for MNQZ26, expiring 2026-12-14 06:00 UTC. This is not a statement of current VPS readiness. Its publication age exceeds fresh-network admission policy; the contract rollover guard also requires a verified migration. Existing cached expiry is never extended by retries.

## Implemented lifecycle
| Stage | Capability and boundary |
|---|---|
| Collection | Every six hours: official BLS ICS and monthly HTML, CME holiday/roll schedules, Fed and AMP evidence; bounded retries, hashes, retrieval timestamps and retained artifacts. No access-control bypass. |
| Calendar validation | Named BLS payroll/CPI/PPI events, duplicates/missing events, Eastern timezone/DST normalization, ICS/HTML agreement; year-specific CME holiday windows and quarterly roll dates. This is not exhaustive product-session authorization. A single BLS source requires review. |
| Broker validation | Requires fresh DEMO quotes, contract specifications, margin, sessions, liquidity and hosted risk-state evidence. GitHub cannot supply these. |
| Preparation | Successor MNQH27 code is staged outside this public repository. Input preparation requires source coverage; the 72-hour alert is not an automatic package generator. |
| Review/signing | Evidence review and private local signing remain required. Private keys are never uploaded. Maximum validity and fresh-admission policies remain enforced. |
| Publication | Reviewed signed candidates trigger tests, signature/scope/expiry/monotonic-sequence checks and atomic verified-byte publication. Identical bytes are idempotent. Failed publication creates an operational issue. |
| Consumer | The deployed EA polls, verifies and retains bounded last-known-good data. A feed update cannot migrate an old-symbol chart or install a new EA. |
| Hosted verification | Account/contract/version/preset/risk counters, accepted digest/expiry, fresh quotes and advancing evaluations must be verified separately for each VPS. Tests do not prove hosted operation. |
| Monitoring | Hourly public-feed checks, 72/48/24/6-hour and expiry bands, source failures and contract-roll alerts. GitHub issues are the delivery channel; email/push receipt has not been verified. Scheduled Actions are best-effort. |

## Current evidence
The repaired collector succeeded in [run 49059613774](https://github.com/AntonioDeas/fitmomtrader-input-feed/actions/runs/49059613774); source issue #1 closed after validation. The former parser did not recognize the official BLS `US-Eastern` alias. Earlier HTTP 403 responses were real; their network-side cause is not established, and future failures remain possible. The collector fails closed and preserves evidence.

Issue #4 remains open because rollover and fresh publication admission are unresolved. A red monitor run can deliberately indicate a real operational block, rather than a software exception.

## Consolidated successor review
1. Check official-source coverage, cross-check status, product holiday exceptions and broker news/margin notices.
2. Verify fresh successor DEMO quotes/specifications/session timezone/liquidity/margin; retain exposure and daily risk state for both profiles.
3. Validate the staged successor and unchanged risk/strategy/protective-order behavior. Preserve migration identity and prevent duplicate instances.
4. Generate a bounded successor, review evidence, sign locally, then publish verified bytes.
5. Migrate the correct chart/EA/preset to each VPS only after readiness passes; independently verify digest, expiry, risk counters and evaluations. Never force a test trade.

## Tests and security
Run `python3 -m unittest discover -s src -p 'test_*.py'`.
Synthetic tests are not market results. Do not publish account IDs, balances, journals, risk snapshots, broker databases, tokens or private keys. Missing or expired critical inputs block new entries; never change dates solely to make an expired package pass.
