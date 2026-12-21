"""Tesseract offline SQL-injection pattern analysis.

Ported from the Mattermost plugin logic.go. Pure pattern matching on pasted
text: never fetches a URL, never connects to a database. Full product:
https://github.com/SimoesCTT/Tesseract-CTT-Rust
"""
import re
from dataclasses import dataclass
from urllib.parse import unquote_plus


@dataclass
class SqlFinding:
    severity: str
    code: str
    message: str


def _rule(sev, code, msg, pattern):
    return (sev, code, msg, re.compile(pattern, re.IGNORECASE))


SQL_RULES = [
    _rule("critical", "TS001", "UNION SELECT — classic data-extraction injection.", r"\bunion\s+(all\s+)?select\b"),
    _rule("critical", "TS002", "Stacked query with destructive statement.", r";\s*(drop|delete|update|insert|truncate|alter)\b"),
    _rule("critical", "TS003", "xp_cmdshell — OS command execution via SQL Server.", r"\bxp_cmdshell\b"),
    _rule("critical", "TS004", "INTO OUTFILE/DUMPFILE — file write via SQL.", r"\binto\s+(outfile|dumpfile)\b"),
    _rule("high", "TS010", "Tautology (OR 1=1 style) — authentication/logic bypass probe.", r"""\b(or|and)\s+['"]?\w+['"]?\s*=\s*['"]?\w+['"]?"""),
    _rule("high", "TS011", "information_schema access — schema enumeration.", r"\binformation_schema\b"),
    _rule("high", "TS012", "Time-delay function — blind injection probe.", r"\b(sleep|benchmark|pg_sleep)\s*\(|\bwaitfor\s+delay\b"),
    _rule("high", "TS013", "LOAD_FILE — file read via SQL.", r"\bload_file\s*\("),
    _rule("high", "TS014", "Error-based extraction function.", r"\b(extractvalue|updatexml)\s*\("),
    _rule("medium", "TS020", "Comment truncation after a quote (-- or #).", r"""['"]\s*(--|#)"""),
    _rule("medium", "TS021", "Boolean-blind probe shape (AND SUBSTRING/ASCII comparison).", r"\band\s+(substring|substr|ascii|ord|length)\s*\("),
    _rule("medium", "TS022", "Hex literal, often used to smuggle strings past filters.", r"\b0x[0-9a-f]{4,}\b"),
    _rule("medium", "TS023", "CHAR() string construction, often used to evade keyword filters.", r"\bchar\s*\(\s*\d+\s*(,\s*\d+\s*)+\)"),
    _rule("low", "TS030", "SQL comment sequence present.", r"(/\*|\*/|--\s)"),
    _rule("low", "TS031", "CAST/CONVERT present; benign alone, common in extraction payloads.", r"\b(cast|convert)\s*\("),
]


def decode_layers(s: str):
    """URL-decode repeatedly (max 3); report how many layers changed text."""
    layers = 0
    for _ in range(3):
        d = unquote_plus(s)
        if d == s:
            break
        s = d
        layers += 1
    return s, layers


def analyze_sql(text: str) -> list:
    decoded, layers = decode_layers(text)
    norm = re.sub(r"/\*.*?\*/", " ", decoded, flags=re.DOTALL)
    norm = " ".join(norm.split())
    out = []
    if layers >= 2:
        out.append(SqlFinding("medium", "TS040",
                              f"Input was URL-encoded {layers} times; double-encoding is a filter-evasion signal."))
    for sev, code, msg, regex in SQL_RULES:
        if regex.search(norm):
            out.append(SqlFinding(sev, code, msg))
    if norm.count("'") % 2 == 1:
        out.append(SqlFinding("low", "TS050",
                              "Odd number of single quotes; the fragment may break out of a string literal."))
    return out


def sql_verdict(findings) -> str:
    worst = ""
    for f in findings:
        if f.severity == "critical":
            return "looks like an injection payload"
        if f.severity == "high":
            worst = "suspicious — likely injection syntax"
        elif not worst:
            worst = "some injection-adjacent patterns"
    return worst or "no injection patterns found"


def format_sql_report(findings) -> str:
    icons = {"critical": "🟥", "high": "🟧", "medium": "🟨", "low": "⬜"}
    lines = [f"#### Tesseract analysis — {sql_verdict(findings)}"]
    if not findings:
        lines.append("No known injection patterns in the pasted text.")
    for f in findings:
        lines.append(f"- {icons[f.severity]} **{f.severity}** `{f.code}`: {f.message}")
    lines.append("\n_Offline pattern triage only; nothing was fetched or executed. Parameterised queries are the fix._")
    return "\n".join(lines)
