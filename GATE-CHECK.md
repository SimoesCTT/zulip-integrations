# Zulip gate-check (2026-12-22)

Checked against Zulip's official documentation before building.

## Integration/bot model

Zulip bots are users in an organisation with a bot type: **Generic**,
**Incoming webhook** (send-only, for notifications), or **Outgoing
webhook** (Zulip POSTs @-mentions/DMs to your endpoint; you reply
in-band with `{"content": ...}` or `{"response_not_required": true}`;
default 10s timeout). Bots are created by an organisation member under
Personal settings → Bots; each bot has an email + API key (`zuliprc`)
and outgoing bots a webhook token.
- https://zulip.com:443/help/outgoing-webhooks
- https://r.zulip.com/api/outgoing-webhook-payload

Interactive bots can also be written in `zulip_bots` style
(`usage()` / `handle_message(message, bot_handler)`) and run under
Zulip Botserver, which sits on the outgoing-webhook API. That code
lives in the `zulip/python-zulip-api` repository
(`zulip_bots/zulip_bots/bots/<name>/`).

Incoming notifications can be sent with the REST send-message endpoint
as an incoming-webhook bot — the route these alert formatters use.

## How integrations get listed

There is no third-party marketplace or submission portal. The official
integrations directory is generated from integrations merged into the
Zulip server itself: an incoming-webhook integration is code in
`zerver/webhooks/<name>/` (`view.py`, `tests.py`, `doc.md`, fixtures)
registered in `zerver/lib/integrations.py`, landed by pull request to
`zulip/zulip` after maintainer review. Interactive bots are listed by
merging into `zulip/python-zulip-api` the same way.
- https://zulip.readthedocs.io/en/13.5/_sources/webhooks/incoming-webhooks-overview.md.txt
- https://github.com/zulip/zulip
- http://github.com:443/zulip/python-zulip-api

## Account, fees, review

- Listing = a reviewed PR to `zulip/zulip` or `zulip/python-zulip-api`
  from a GitHub account; no listing fee.
- Running bots needs a Zulip organisation (Zulip Cloud Free exists;
  self-hosting the Apache-2.0 server is free) and a bot user created
  inside it. No account was created for this port and none is needed
  to publish the standalone repository.
- Review is normal open-source maintainer review: tests, docs
  (`doc.md` is required for webhook integrations), commit discipline.

## Licence constraint — the blocker

Zulip is Apache-2.0 and its licensing guide states: "all contributions
to Zulip — code, images, sounds, etc. — must be compatible with this
license", and work not under an Apache-compatible open-source licence
"cannot be contributed to Zulip, with or without modification."
`zulip/python-zulip-api` is likewise Apache-2.0. Contributing these
integrations upstream would therefore license the contributed code
under Apache-2.0 (GitHub Terms: content added to a licensed repo is
licensed under the same terms).
- https://zulip.readthedocs.io/en/8.1/contributing/licensing.html

That conflicts with the Source-Available Licence 1.0 used for these
tools (its Linux-distribution restriction is an extra restriction
Apache-2.0 does not permit). **Decision: do not submit upstream.**
Ship standalone self-hosted bots under Source-Available 1.0 instead —
Zulip's bot APIs place no licence requirement on external bots.

## What was built instead

Standalone repository `SimoesCTT/zulip-integrations`: outgoing-webhook
bots for ferrilint/Tesseract/UniC-check (also zulip_bots-style handlers
for zulip_botserver) and incoming-webhook alert formatters for
Riemann/Watchtower/Constantine (read-only), stdlib-only Python with
tests. `SUBMISSION.md` records the exact upstream step if Americo ever
chooses to relicense a copy under Apache-2.0.
