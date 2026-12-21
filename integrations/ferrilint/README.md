# ferrilint for Zulip

Audit RPM spec files in-channel: permissions, scriptlets, hardening flags
and packaging hygiene. Outgoing-webhook bot, Python stdlib only, no
external services, no telemetry.

## Commands

- `@**ferrilint** audit <spec text>` — audit pasted RPM spec text and post
  findings in-channel. A code fence is optional.
- `@**ferrilint** help` — usage.

## What it checks

Missing identity fields (Name/Version/Summary/License), plain-HTTP sources,
network fetches during `%prep`, dangerous scriptlets (`curl | sh`, `rm -rf`,
`chmod 777`, `setenforce 0`, …), world-writable and setuid file modes in
`%files`, missing compiler-hardening flags, missing `%check`/`%changelog`,
and more. Each finding has a severity and line number; the report ends with
a 0–100 hygiene score.

## Honest scope

This bot audits **spec text** with a focused rule set. It is not the full
ferrilint product, which audits built RPM/CPIO/ELF artifacts.

## Install (self-hosted, no marketplace)

Zulip has no app marketplace for third-party bots: you run this code
yourself and register a bot in your own Zulip organisation.

1. Run the server: `python3 -m simoesctt_zulip.server` (stdlib only,
   `PORT` env, default 8080) behind HTTPS, or run `bots/ferrilint.py`
   under `zulip-botserver`.
2. In Zulip: **Personal settings → Bots → Add a new bot**, type
   **Outgoing webhook**, endpoint URL
   `https://your-host/outgoing/ferrilint`, Zulip format.
3. Set `OUTGOING_TOKEN_FERRILINT` in the server environment to the token
   from the bot's `zuliprc` file.
4. Mention the bot in a channel or DM it.

## Original package

[ferrilint](https://github.com/SimoesCTT/ferrilint) — the Rust
RPM/spec/CPIO/ELF security auditor. Ready-to-use Linux build:
[Buy on Payhip](https://payhip.com/b/UzBgk).

## Licence

Source-Available Licence 1.0 (see ../../LICENSE). Individual and
organisational use with a Zulip organisation is permitted; Linux
distributions may not package or redistribute it without prior written
permission.

Issues: https://github.com/SimoesCTT/zulip-integrations/issues · amexsimoes@gmail.com
