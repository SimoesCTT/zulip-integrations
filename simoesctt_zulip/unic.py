"""UniC snippet check/run, ported from the Mattermost plugin logic.go.

Execution is DISABLED BY DEFAULT. Check-only is the default mode. Running a
snippet requires BOTH admin opt-ins in the environment of the bot process:
UNIC_ENABLE_EXEC=1 and UNIC_BINARY=<absolute path to the unic binary>.
No shell is ever involved; snippets run in a fresh temp dir with a minimal
environment, hard timeout, 16 KiB source cap and 8 KiB output cap. That is
containment, not a sandbox: Uni has file I/O, so only enable exec where
every user who can mention the bot is trusted.

Full product: https://github.com/SimoesCTT/UniC
"""
import os
import subprocess
import tempfile

MAX_SOURCE_BYTES = 16 * 1024
MAX_OUTPUT_BYTES = 8 * 1024


def exec_enabled(env=None) -> bool:
    env = os.environ if env is None else env
    return env.get("UNIC_ENABLE_EXEC") == "1" and bool(env.get("UNIC_BINARY"))


def validate_binary(path: str) -> str:
    """Return an error string, or '' if the admin-configured path is usable."""
    if not path:
        return "unic binary path is not configured by an admin"
    if not os.path.isabs(path):
        return "unic binary path must be absolute"
    if not os.path.isfile(path) or not os.access(path, os.X_OK):
        return "configured path is not an executable file"
    return ""


def run_unic(binary: str, mode: str, source: str, timeout: float = 5.0):
    """Run `unic <mode> main.uni`. Returns (output, error_string)."""
    if mode not in ("run", "check"):
        return "", f"unsupported mode {mode!r}"
    if len(source.encode()) > MAX_SOURCE_BYTES:
        return "", "source too large (16 KiB cap)"
    err = validate_binary(binary)
    if err:
        return "", err
    timeout = min(max(timeout or 5.0, 0.1), 30.0)
    with tempfile.TemporaryDirectory(prefix="unic-zulip-") as tmp:
        path = os.path.join(tmp, "main.uni")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(source)
        os.chmod(path, 0o600)
        try:
            proc = subprocess.run(
                [binary, mode, path], cwd=tmp, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                timeout=timeout, env={"PATH": "/usr/bin:/bin", "HOME": tmp})
            out = proc.stdout.decode("utf-8", "replace")
            if len(out.encode()) > MAX_OUTPUT_BYTES:
                out = out.encode()[:MAX_OUTPUT_BYTES].decode("utf-8", "ignore")
                out += "\n… (output truncated)"
            if proc.returncode != 0:
                return out, f"unic exited with error: exit status {proc.returncode}"
            return out, ""
        except subprocess.TimeoutExpired as exc:
            out = (exc.stdout or b"").decode("utf-8", "replace")
            return out[:MAX_OUTPUT_BYTES], f"timed out after {timeout:g}s"
