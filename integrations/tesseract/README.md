# Tesseract for Zulip

Offline SQL injection pattern analysis for pasted SQL and URL query strings.
Never fetches URLs. Outgoing-webhook bot, Python stdlib only.

## Commands

- `@**tesseract** analyze <SQL or URL query string>` — analyse offline,
  findings posted in-channel.
- `@**tesseract** help` — usage.

## What it checks

Tautologies (`OR 1=1`), `UNION SELECT`, `information_schema`, time-delay
functions (`SLEEP`, `BENCHMARK`, `WAITFOR DELAY`), stacked queries, comment
truncation, `xp_cmdshell`, `LOAD_FILE`, `INTO OUTFILE`, error-based
extraction (`EXTRACTVALUE`/`UPDATEXML`), boolean-blind `SUBSTRING` probes,
hex literals, double URL-encoding, and quote imbalance. Input is URL-decoded
repeatedly so encoded payloads cannot hide.

## Safety

The bot **never fetches a URL** and never connects to a database. Analysis
is pure pattern matching on the pasted text, so it cannot be used as an SSRF
or scanning tool. It is a triage aid, not proof of exploitability.
Parameterised queries remain the fix.

## Install (self-hosted, no marketplace)

Zulip has no app marketplace for third-party bots: you run this code
yourself and register a bot in your own Zulip organisation.

1. Run the server: `python3 -m simoesctt_zulip.server` (stdlib only,
   `PORT` env, default 8080) behind HTTPS, or run `bots/tesseract.py`
   under `zulip-botserver`.
2. In Zulip: **Personal settings → Bots → Add a new bot**, type
   **Outgoing webhook**, endpoint URL
   `https://your-host/outgoing/tesseract`, Zulip format.
3. Set `OUTGOING_TOKEN_TESSERACT` in the server environment to the token
   from the bot's `zuliprc` file.
4. Mention the bot in a channel or DM it.

## Original package

[Tesseract CTT](https://github.com/SimoesCTT/Tesseract-CTT-Rust) —
evidence-driven SQL-injection verification for authorised targets.
Ready-to-use Linux build: [Buy on Payhip](https://payhip.com/b/25RIu).

## Licence

Source-Available Licence 1.0 (see ../../LICENSE). Individual and
organisational use with a Zulip organisation is permitted; Linux
distributions may not package or redistribute it without prior written
permission.

Issues: https://github.com/SimoesCTT/zulip-integrations/issues · amexsimoes@gmail.com
