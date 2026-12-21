"""Interactive bot handlers in zulip_bots style.

Each handler class implements usage() and handle_message(message,
bot_handler) as documented for Zulip interactive bots, so the files in
bots/ can run under zulip_botserver. The same dispatch functions power
the stdlib outgoing-webhook server in server.py, so behaviour is
identical either way. Mention the bot (or DM it) with e.g.:

    @**ferrilint** audit <spec text>
    @**tesseract** analyze <SQL or URL query string>
    @**unic** check <Uni code>        (run is disabled by default)
"""
import os
import re

from . import ferrilint, tesseract, unic

MAX_INPUT_BYTES = 64 * 1024


def strip_mention(text: str) -> str:
    """Remove a leading Zulip @-mention (@**Bot Name**) and code fences."""
    text = (text or "").strip()
    text = re.sub(r"^@\*\*[^*]+\*\*\s*", "", text)
    return text.strip()


def strip_fence(text: str) -> str:
    text = text.strip()
    m = re.match(r"^```[^\n]*\n(.*)\n?```$", text, re.DOTALL)
    return m.group(1) if m else text


def _split_command(text: str):
    parts = strip_mention(text).split(None, 1)
    if not parts:
        return "", ""
    return parts[0].lower(), (parts[1] if len(parts) > 1 else "")


FERRILINT_HELP = ("Usage: `audit <spec text>` — audit pasted RPM spec text "
                  "(code fence optional). `help` — this message. Spec-text "
                  "subset of ferrilint; the full RPM/ELF auditor is "
                  "https://github.com/SimoesCTT/ferrilint")
TESSERACT_HELP = ("Usage: `analyze <SQL or URL query string>` — offline "
                  "SQL-injection pattern analysis. Nothing is fetched or "
                  "executed. `help` — this message.")
UNIC_HELP = ("Usage: `check <Uni code>` — parse/type-check only. "
             "`run <Uni code>` — compile and run, ONLY if an admin enabled "
             "exec (disabled by default). `status`, `help`. Example:\n"
             "```\ncheck\nfn main() -> int { return 0; }\n```")


def ferrilint_reply(text: str) -> str:
    if len(text.encode()) > MAX_INPUT_BYTES:
        return "Input too large (64 KiB cap)."
    cmd, rest = _split_command(text)
    if cmd in ("", "help"):
        return FERRILINT_HELP
    if cmd == "audit":
        spec = strip_fence(rest)
        if not spec.strip():
            return FERRILINT_HELP
        return ferrilint.format_spec_report(ferrilint.audit_spec(spec))
    return FERRILINT_HELP


def tesseract_reply(text: str) -> str:
    if len(text.encode()) > MAX_INPUT_BYTES:
        return "Input too large (64 KiB cap)."
    cmd, rest = _split_command(text)
    if cmd in ("", "help"):
        return TESSERACT_HELP
    if cmd in ("analyze", "analyse"):
        payload = strip_fence(rest)
        if not payload.strip():
            return TESSERACT_HELP
        return tesseract.format_sql_report(tesseract.analyze_sql(payload))
    # Convenience: bare payload with no command word is analysed as-is.
    return tesseract.format_sql_report(
        tesseract.analyze_sql(strip_fence(strip_mention(text))))


def unic_reply(text: str, env=None) -> str:
    env = os.environ if env is None else env
    if len(text.encode()) > MAX_INPUT_BYTES:
        return "Input too large (64 KiB cap)."
    cmd, rest = _split_command(text)
    if cmd in ("", "help"):
        return UNIC_HELP
    if cmd == "status":
        if unic.exec_enabled(env):
            err = unic.validate_binary(env.get("UNIC_BINARY", ""))
            return ("UniC exec: enabled by admin; binary "
                    + ("present and executable." if not err else f"unusable ({err})."))
        return ("UniC exec: disabled (default). Check-only mode; an admin "
                "must set UNIC_ENABLE_EXEC=1 and UNIC_BINARY to enable run.")
    if cmd in ("check", "run"):
        source = strip_fence(rest)
        if not source.strip():
            return UNIC_HELP
        if cmd == "run" and not unic.exec_enabled(env):
            return ("`run` is disabled by default and no admin has enabled "
                    "exec on this bot. Use `check` for parse/type-check only.")
        binary = env.get("UNIC_BINARY", "")
        if not binary:
            return ("No unic binary is configured by an admin, so nothing "
                    "was executed. Set UNIC_BINARY to the absolute path of "
                    "the unic binary (check) and UNIC_ENABLE_EXEC=1 (run).")
        try:
            timeout = float(env.get("UNIC_TIMEOUT_SECONDS", "5"))
        except ValueError:
            timeout = 5.0
        out, err = unic.run_unic(binary, cmd, source, timeout)
        body = out.strip() or "(no output)"
        result = f"#### UniC {cmd}\n```\n{body}\n```"
        if err:
            result += f"\n⚠️ {err}"
        return result
    return UNIC_HELP


REPLIES = {"ferrilint": ferrilint_reply, "tesseract": tesseract_reply,
           "unic": unic_reply}


class _BaseHandler:
    reply_fn = staticmethod(lambda text: "")
    help_text = ""

    def usage(self):
        return self.help_text

    def handle_message(self, message, bot_handler):
        content = self.reply_fn(message.get("content", ""))
        bot_handler.send_reply(message, content)


class FerrilintHandler(_BaseHandler):
    """Audit RPM spec text in-channel with ferrilint rules."""
    reply_fn = staticmethod(ferrilint_reply)
    help_text = FERRILINT_HELP


class TesseractHandler(_BaseHandler):
    """Offline SQL-injection pattern analysis; never fetches URLs."""
    reply_fn = staticmethod(tesseract_reply)
    help_text = TESSERACT_HELP


class UnicHandler(_BaseHandler):
    """UniC check (default) / run (admin opt-in only, disabled by default)."""
    reply_fn = staticmethod(unic_reply)
    help_text = UNIC_HELP
