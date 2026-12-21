# SimoesCTT integrations for Zulip

Six SimoesCTT tools as self-hosted Zulip bots/integrations, by
[SimoesCTT](https://github.com/SimoesCTT). Python 3 stdlib only — no
dependencies, no telemetry, no external services.

Zulip has no third-party app marketplace: official integrations live in
the Zulip server codebase, and everything else is a bot you run yourself
and register in your own organisation (see `GATE-CHECK.md`). These are
standalone bots, so they keep the Source-Available Licence 1.0.

## The six integrations

Interactive outgoing-webhook bots (mention the bot or DM it):

| Integration | Use | Original package |
|---|---|---|
| [ferrilint](integrations/ferrilint/) | `@**ferrilint** audit <spec>` — RPM spec audit, 0–100 hygiene score | [ferrilint](https://github.com/SimoesCTT/ferrilint) · [Payhip](https://payhip.com/b/UzBgk) |
| [Tesseract](integrations/tesseract/) | `@**tesseract** analyze <sql>` — offline SQLi pattern analysis, never fetches URLs | [Tesseract CTT](https://github.com/SimoesCTT/Tesseract-CTT-Rust) · [Payhip](https://payhip.com/b/25RIu) |
| [UniC](integrations/unic/) | `@**unic** check <code>` — check-only by default; `run` only with admin opt-in (`UNIC_ENABLE_EXEC=1` + `UNIC_BINARY`) | [UniC](https://github.com/SimoesCTT/UniC) · [Payhip](https://payhip.com/b/OZlFm) |

Incoming-webhook alert formatters (agents POST JSON, alerts post to a
channel/topic; healthy/nominal reports stay silent):

| Integration | Endpoint | Original package/service |
|---|---|---|
| [Riemann](integrations/riemann/) | `POST /incoming/riemann` — EWMA anomaly alerts | [Riemann-CTT Reservoir](https://github.com/SimoesCTT/Riemann-CTT-Reservoir) · [Payhip](https://payhip.com/b/6zHrs) |
| [Watchtower](integrations/watchtower/) | `POST /incoming/watchtower` — disk/memory/load/failed-service alerts | [Watchtower S$299/mo](https://buy.stripe.com/cNi3co6aze4p7ZL1rlbbG06) · [Server Audit S$499](https://buy.stripe.com/aFa3co0Qf3pL1BnfibbbG05) |
| [Constantine](integrations/constantine/) | `POST /incoming/constantine` — **read-only** robot fleet status/fault alerts, never control | [Constantine](https://github.com/SimoesCTT/Constantine-Rust-Platform) · [Payhip](https://payhip.com/b/A96nj) |

## Run it

```
python3 -m simoesctt_zulip.server        # PORT env, default 8080
python3 -m unittest discover -s tests -v # 20 tests
```

Then register bots in your Zulip organisation (**Personal settings →
Bots**): outgoing-webhook bots pointing at
`https://your-host/outgoing/<name>` (set `OUTGOING_TOKEN_<NAME>` from
each bot's `zuliprc`), and an incoming-webhook bot for alerts (set
`INCOMING_SECRET`, `ZULIP_SITE`, `ZULIP_BOT_EMAIL`, `ZULIP_BOT_API_KEY`,
`ZULIP_CHANNEL`, `ZULIP_TOPIC`). Full per-integration instructions are in
each `integrations/<name>/README.md`. The interactive handlers also run
under `zulip_botserver` via `bots/ferrilint.py`, `bots/tesseract.py`,
`bots/unic.py` (zulip_bots style: `usage()` / `handle_message()`).

Security defaults: incoming endpoints are disabled until
`INCOMING_SECRET` is set (constant-time compare, 16 KiB body cap);
outgoing tokens verified when configured; UniC exec disabled by default;
Constantine has no command path at all.

## Licence

Source-Available Licence 1.0 (see LICENSE). Individual and organisational
use with a Zulip organisation is permitted; Linux distributions may not
package or redistribute it without prior written permission. This code is
deliberately **not** contributed upstream to Zulip: Zulip contributions
must be Apache-2.0-compatible, which this licence is not — see
`GATE-CHECK.md` and `SUBMISSION.md`.

Issues: https://github.com/SimoesCTT/zulip-integrations/issues ·
amexsimoes@gmail.com
