"""ferrilint spec-text audit, ported from the Mattermost plugin logic.go.

Focused subset of ferrilint: audits RPM spec *text* only, never executes
anything from the spec. Built RPM/CPIO/ELF artifact auditing is the full
product: https://github.com/SimoesCTT/ferrilint
"""
import re
from dataclasses import dataclass

SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SEVERITY_COST = {"critical": 25, "high": 12, "medium": 5, "low": 2}

RE_FIELD = re.compile(r"^([A-Za-z][A-Za-z0-9_]*)\s*:\s*(.*)$")
RE_SECTION = re.compile(
    r"^%(prep|build|install|check|clean|files|changelog|description|pre|post|"
    r"preun|postun|pretrans|posttrans|verifyscript|triggerin|triggerun)\b")
RE_ATTR = re.compile(r"%attr\(\s*([0-7]{3,4}|-)\s*,")
RE_INSTALL_MODE = re.compile(r"install\s+[^|;&]*-m\s*([0-7]{3,4})")
RE_CHMOD_MODE = re.compile(r"chmod\s+(?:-R\s+)?([0-7]{3,4})\b")
RE_CURL_WGET = re.compile(r"\b(curl|wget)\b")
RE_PIPE_SHELL = re.compile(r"(curl|wget)[^|]*\|\s*(sh|bash)\b")
RE_RM_RF = re.compile(r"\brm\s+-rf\s+(/|\$\{?buildroot\}?/\s*$|/\*)")
RE_USERADD = re.compile(r"\buseradd\b")
RE_LICENSE_OK = re.compile(
    r"(mit|apache|gpl|lgpl|bsd|mpl|isc|zlib|cc0|unlicense|epl|artistic|"
    r"python|boost|openssl|public domain|source-available|proprietary)")

SCRIPTLET_SECTIONS = {"pre", "post", "preun", "postun", "pretrans", "posttrans",
                      "verifyscript", "install"}


@dataclass
class Finding:
    severity: str
    code: str
    line: int  # 1-based, 0 = whole file
    message: str


def audit_spec(spec: str) -> list:
    out = []

    def add(sev, code, line, msg):
        out.append(Finding(sev, code, line, msg))

    fields, sections, section, hardening = {}, {}, "", False
    for i, raw in enumerate(spec.split("\n")):
        ln = i + 1
        line = raw.strip()
        lower = line.lower()
        if line.startswith("#") or line == "":
            continue
        m = RE_SECTION.match(line)
        if m:
            section = m.group(1)
            sections[section] = ln
            continue
        if section == "":
            m = RE_FIELD.match(line)
            if m:
                fields[m.group(1).lower()] = m.group(2).strip()
                if m.group(1).lower().startswith("source"):
                    v = m.group(2).strip()
                    if v.startswith("http://"):
                        add("high", "FL001", ln, "Source fetched over plain HTTP; use HTTPS so the tarball cannot be swapped in transit.")
                    if "://" not in v and not v.startswith("%{"):
                        add("low", "FL002", ln, "Source has no URL; reviewers cannot verify provenance.")
                continue
        if any(s in lower for s in ("_hardened_build", "-fstack-protector",
                                    "_fortify_source", "-wl,-z,relro",
                                    "%set_build_flags", "%{build_cflags}")):
            hardening = True
        if section in ("prep", "build", "install"):
            if RE_CURL_WGET.search(lower) or "git clone" in lower:
                add("high", "FL010", ln, "Network fetch during build; builds must be hermetic and use declared Sources.")
        if RE_PIPE_SHELL.search(lower):
            add("critical", "FL020", ln, "Pipes downloaded code into a shell; never do this.")
        if section in SCRIPTLET_SECTIONS:
            if "setenforce 0" in lower:
                add("critical", "FL021", ln, "Disables SELinux enforcement from a package scriptlet.")
            elif RE_RM_RF.search(lower) and "%{buildroot}" not in lower:
                add("critical", "FL022", ln, "Recursive force-delete of an absolute path in a scriptlet.")
            elif "chmod 777" in lower or "chmod -r 777" in lower:
                add("high", "FL023", ln, "chmod 777 makes files world-writable; set exact modes instead.")
            elif "chmod +s" in lower or "chmod u+s" in lower:
                add("high", "FL024", ln, "Sets the setuid bit; justify it or drop it.")
            elif RE_USERADD.search(lower) and "-r" not in lower and "--system" not in lower:
                add("medium", "FL025", ln, "useradd without --system creates a regular login-capable account; use sysusers.d or useradd -r.")
            elif "systemctl enable" in lower and section != "post":
                add("low", "FL026", ln, "systemctl enable outside %post; prefer %systemd_post macros.")
            elif "eval " in lower:
                add("medium", "FL027", ln, "eval in a scriptlet makes behaviour hard to audit.")
        for regex in (RE_ATTR, RE_INSTALL_MODE, RE_CHMOD_MODE):
            if regex is RE_CHMOD_MODE and "chmod 777" in lower:
                continue  # already reported as FL023
            m = regex.search(line)
            if m and m.group(1) != "-":
                mode = int(m.group(1), 8)
                if mode & 0o002:
                    add("high", "FL030", ln, f"Mode {m.group(1)} is world-writable.")
                if mode & 0o4000 or mode & 0o2000:
                    add("high", "FL031", ln, f"Mode {m.group(1)} sets setuid/setgid.")
        if section == "files" and ("/etc/cron" in line or "cron.d/" in line):
            add("medium", "FL032", ln, "Installs a cron entry; confirm the schedule and user are intended.")
    for field, sev in (("name", "high"), ("version", "high"),
                       ("summary", "medium"), ("license", "high")):
        if not fields.get(field):
            add(sev, "FL040", 0, f"Missing {field} field.")
    if "%{" in fields.get("name", ""):
        add("low", "FL041", 0, f"Name is macro-valued ({fields['name']}); literal identity fields audit more cleanly.")
    if "%{" in fields.get("version", ""):
        add("low", "FL042", 0, f"Version is macro-valued ({fields['version']}); literal identity fields audit more cleanly.")
    lic = fields.get("license", "").lower()
    if lic and not RE_LICENSE_OK.search(lic):
        add("medium", "FL043", 0, f'License value "{fields["license"]}" is not a recognised SPDX-style identifier.')
    if "check" not in sections:
        add("low", "FL050", 0, "No %check section; upstream tests never run at build time.")
    if "changelog" not in sections:
        add("low", "FL051", 0, "No %changelog section.")
    if "description" not in sections:
        add("low", "FL052", 0, "No %description section.")
    if not hardening:
        add("medium", "FL060", 0, "No compiler-hardening signals found (_hardened_build, stack-protector, FORTIFY, RELRO, %set_build_flags).")
    out.sort(key=lambda f: (SEVERITY_RANK[f.severity], f.line))
    return out


def spec_score(findings) -> int:
    return max(0, 100 - sum(SEVERITY_COST[f.severity] for f in findings))


def format_spec_report(findings) -> str:
    icons = {"critical": "🟥", "high": "🟧", "medium": "🟨", "low": "⬜"}
    lines = [f"#### ferrilint spec audit — hygiene score {spec_score(findings)}/100"]
    if not findings:
        lines.append("No findings. Clean spec text by this rule set.")
    for f in findings:
        where = f"line {f.line}" if f.line > 0 else "file"
        lines.append(f"- {icons[f.severity]} **{f.severity}** `{f.code}` ({where}): {f.message}")
    lines.append("\n_Spec-text subset of ferrilint; built RPM/ELF artifact auditing is the full product._")
    return "\n".join(lines)
