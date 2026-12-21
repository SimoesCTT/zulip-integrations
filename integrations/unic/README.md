# UniC for Zulip

Check Uni language snippets in-channel via a configured UniC binary.
**Execution is disabled by default**; check-only unless an admin opts in.
Outgoing-webhook bot, Python stdlib only.

## Commands

- `@**unic** check <code>` — parse and type-check only (`unic check`).
- `@**unic** run <code>` — compile and run (`unic run`), ONLY if an admin
  set `UNIC_ENABLE_EXEC=1` and `UNIC_BINARY`. Refused otherwise.
- `@**unic** status` — whether execution is enabled and the binary present.
- `@**unic** help` — usage and a sample program.

## Security — read this

An admin must set `UNIC_BINARY` to the absolute path of the `unic` binary
for either mode, and additionally `UNIC_ENABLE_EXEC=1` for `run`. Snippets
run with no shell, in a fresh temporary directory, minimal environment, a
hard timeout (default 5s, max 30s, `UNIC_TIMEOUT_SECONDS`), a 16 KiB source
cap and an 8 KiB output cap.

That is containment, **not a sandbox**: the Uni language has file I/O, so a
snippet runs with the bot process user's filesystem permissions. Only enable
exec where every user who can mention the bot is trusted, ideally with the
bot in a container or under a dedicated unprivileged user.

## Install (self-hosted, no marketplace)

Zulip has no app marketplace for third-party bots: you run this code
yourself and register a bot in your own Zulip organisation.

1. Run the server: `python3 -m simoesctt_zulip.server` (stdlib only,
   `PORT` env, default 8080) behind HTTPS, or run `bots/unic.py`
   under `zulip-botserver`.
2. In Zulip: **Personal settings → Bots → Add a new bot**, type
   **Outgoing webhook**, endpoint URL
   `https://your-host/outgoing/unic`, Zulip format.
3. Set `OUTGOING_TOKEN_UNIC` in the server environment to the token
   from the bot's `zuliprc` file.
4. Mention the bot in a channel or DM it.

## Original package

[UniC](https://github.com/SimoesCTT/UniC) — the pure-Rust, std-only compiler
for the Uni language with VM, C, JS, Python, Rust, WASM and x86-64 back ends.
Ready-to-use Linux build: [Buy on Payhip](https://payhip.com/b/OZlFm).

## Licence

Source-Available Licence 1.0 (see ../../LICENSE). Individual and
organisational use with a Zulip organisation is permitted; Linux
distributions may not package or redistribute it without prior written
permission.

Issues: https://github.com/SimoesCTT/zulip-integrations/issues · amexsimoes@gmail.com
