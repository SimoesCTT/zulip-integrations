# Submission status: NOT submitted upstream — licence-blocked

No PR was opened to `zulip/zulip` or `zulip/python-zulip-api`, no Zulip
account was created, and nothing was paid. Reason: both upstream repos
are Apache-2.0 and Zulip requires all contributions to be
Apache-2.0-compatible (https://zulip.readthedocs.io/en/8.1/contributing/licensing.html).
These integrations are Source-Available Licence 1.0, which is not
Apache-compatible. Submitting would relicense the contributed code
under Apache-2.0 and drop the Linux-distribution restriction.

## Exact step, only if Americo approves an Apache-2.0 copy

1. Americo explicitly approves relicensing a copy of the chosen
   integration(s) under Apache-2.0 (the standalone repo stays
   Source-Available 1.0; upstream copy would be dual-licensed by him
   as copyright holder).
2. Fork `zulip/python-zulip-api` from the SimoesCTT GitHub account.
3. Add each interactive bot as
   `zulip_bots/zulip_bots/bots/<name>/<name>.py` (+ `doc.md`, tests in
   the repo's bot test style), adapting `bots/<name>.py` and
   `simoesctt_zulip/handlers.py` from this repository; run the repo's
   provision/test tooling.
4. For alert integrations, fork `zulip/zulip` and add
   `zerver/webhooks/<name>/` (`__init__.py`, `view.py`, `tests.py`,
   `doc.md`, fixtures) plus an entry in `zerver/lib/integrations.py`,
   following the incoming-webhooks overview checklist; set up the
   Zulip dev environment to run its tests.
5. Open PRs and go through maintainer review. No fee at any step;
   a Zulip Cloud/dev organisation is only needed for live testing,
   which is Americo's call to create.

Until that approval, distribution is this standalone repository:
https://github.com/SimoesCTT/zulip-integrations
