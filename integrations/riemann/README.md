# Riemann for Zulip

Metric anomaly alerts for ops channels: EWMA residual detection over a
secret-authenticated incoming webhook. Python stdlib only.

## How it works

```
POST /incoming/riemann
X-SimoesCTT-Secret: <your secret>
Content-Type: application/json

{"metric": "api.latency_ms", "value": 812.5}
```

Optional field: `threshold` (absolute alert level). The detector keeps an
exponentially-weighted mean and variance per metric (alpha 0.2). After an
8-sample warmup it alerts when the residual `value - expected` exceeds the
z-score threshold (`RIEMANN_Z_THRESHOLD`, default 4; optional
`RIEMANN_MIN_RESIDUAL`). Set `RIEMANN_STATE_FILE` to persist baselines
across restarts; otherwise they live in memory. Alerts post to the
configured Zulip channel/topic; non-alerts stay silent.

## Honest scope

This is a compact EWMA residual detector for chat alerting. It is **not**
the full Riemann-CTT Reservoir model; that research/commercial product is
separate.

## Install (self-hosted, no marketplace)

Zulip has no app marketplace for third-party integrations: you run this
code yourself and register a bot in your own Zulip organisation.

1. Run the server: `python3 -m simoesctt_zulip.server` (stdlib only,
   `PORT` env, default 8080) behind HTTPS.
2. In Zulip: **Personal settings → Bots → Add a new bot**, type
   **Incoming webhook** (or Generic), subscribed to your alert channel.
3. Set in the server environment: `INCOMING_SECRET` (your own shared
   secret; endpoints stay disabled until set), `ZULIP_SITE`,
   `ZULIP_BOT_EMAIL`, `ZULIP_BOT_API_KEY`, `ZULIP_CHANNEL`,
   `ZULIP_TOPIC`. Without the `ZULIP_*` values the server dry-runs:
   it returns the formatted message and posts nothing.
4. Point your agent at `POST /incoming/riemann` with header
   `X-SimoesCTT-Secret: <your secret>`.

## Original package

[Riemann-CTT Reservoir](https://github.com/SimoesCTT/Riemann-CTT-Reservoir)
— research/commercial licence: [Buy on Payhip](https://payhip.com/b/6zHrs).

## Licence

Source-Available Licence 1.0 (see ../../LICENSE). Individual and
organisational use with a Zulip organisation is permitted; Linux
distributions may not package or redistribute it without prior written
permission.

Issues: https://github.com/SimoesCTT/zulip-integrations/issues · amexsimoes@gmail.com
