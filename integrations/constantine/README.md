# Constantine for Zulip

Read-only robot fleet status and fault alerts in Zulip, by SimoesCTT.
Python stdlib only.

> **SAFETY: This integration NEVER controls a robot.** It only receives and
> displays status. There are no motion, start, stop, or e-stop-reset
> commands, and there never will be in this integration. Safety interlocks,
> e-stop handling and all motion control stay on the robot itself, where
> they belong. A chat command must never move a machine near a human.

## How it works

```
POST /incoming/constantine
X-SimoesCTT-Secret: <your secret>
Content-Type: application/json

{"robot_id":"arm-01","state":"running","battery_percent":73,
 "fault_codes":[],"estop":false}
```

States: `idle`, `running`, `paused`, `charging`, `fault`, `estop`,
`offline`, `maintenance`. An alert posts to the configured Zulip
channel/topic on: e-stop active, fault state, offline, any fault code, or
low battery (`CONSTANTINE_BATTERY_LOW`, default 20%, unless charging).
Nominal reports stay silent. See `../../examples/constantine-agent.sh`.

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
4. Point your agent at `POST /incoming/constantine` with header
   `X-SimoesCTT-Secret: <your secret>`.

## Original package

- Constantine robotics platform: https://github.com/SimoesCTT/Constantine-Rust-Platform
- Buy Linux Constantine: https://payhip.com/b/A96nj (US$29.99)

## Licence

Source-Available Licence 1.0 (see ../../LICENSE). Individual and
organisational use with a Zulip organisation is permitted; Linux
distributions may not package or redistribute it without prior written
permission.

Issues: https://github.com/SimoesCTT/zulip-integrations/issues · amexsimoes@gmail.com
