# Watchtower for Zulip

Linux server health alerts in Zulip: disk, memory, load and failed services
via a secret-authenticated incoming webhook. Python stdlib only.

## How it works

```
POST /incoming/watchtower
X-SimoesCTT-Secret: <your secret>
Content-Type: application/json

{"host":"web-1","disk_used_percent":93.2,"memory_used_percent":61.0,
 "load1":3.4,"cpu_count":4,"failed_services":["nginx.service"]}
```

Thresholds default to disk/memory 90% and load1-per-CPU 8
(`WATCHTOWER_DISK_THRESHOLD`, `WATCHTOWER_MEMORY_THRESHOLD`,
`WATCHTOWER_LOAD_THRESHOLD`). An alert posts to the configured Zulip
channel/topic only when something breaches; healthy reports stay silent.
See `../../examples/watchtower-agent.sh` for a POSIX sh agent reading
`/proc`, `df` and `systemctl --failed` (run from cron/systemd timer with
`WATCHTOWER_URL` and `INCOMING_SECRET` in the environment).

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
4. Point your agent at `POST /incoming/watchtower` with header
   `X-SimoesCTT-Secret: <your secret>`.

## Original service

Watchtower is the managed Linux monitoring service from Simoes CTT Systems:
[Watchtower — S$299/month per server](https://buy.stripe.com/cNi3co6aze4p7ZL1rlbbG06),
starting with a fixed-price
[Server Audit — S$499](https://buy.stripe.com/aFa3co0Qf3pL1BnfibbbG05).
This integration is the free in-chat alerting piece.

## Licence

Source-Available Licence 1.0 (see ../../LICENSE). Individual and
organisational use with a Zulip organisation is permitted; Linux
distributions may not package or redistribute it without prior written
permission.

Issues: https://github.com/SimoesCTT/zulip-integrations/issues · amexsimoes@gmail.com
