#!/usr/bin/env python3
"""Pure-Python i18n message extraction + `.po` merge (no GNU `xgettext`/`msguniq`).

Scans Django templates for `{% trans "..." %}` / `{% trans '...' %}` / `{% trans var %}`
(only literal strings extracted) and `{% blocktrans %}...{% endblocktrans %}` blocks
(with `{% blocktrans with x=y %}`), scans Python for `_("...")`, `gettext(...)`,
`ngettext`, `ugettext`, `pgettext`. Merges with existing `.po`, preserving
msgid + msgstr; adds new ids with empty msgstr. Output written to the same `.po`
(or `--out`).

Usage:
  python tools/i18n_extract.py locale/fr/LC_MESSAGES/django.po
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TRANS_RE = re.compile(r"""{%\s*trans\s+(["'])(.*?)\1\s*(?:with\s+[^%]*?)?\s*%}""", re.DOTALL)
BLOCKTRANS_RE = re.compile(r"""{%\s*blocktrans(?:\s+[^%]*?)?\s*%}(.*?){%\s*endblocktrans\s*%}""", re.DOTALL)
# inside blocktrans, `{{ var }}` placeholders become `%(var)s`
PLACEHOLDER_RE = re.compile(r"{{(.*?)}}")
TAG_IN_BLOCK_RE = re.compile(r"{%.*?%}")

PY_PATTERNS = [
    re.compile(r"""(?<!\w)_\(\s*(["'])(.*?)\1\s*\)""", re.DOTALL),
    re.compile(r"""(?<!\w)gettext(?:_lazy)?\(\s*(["'])(.*?)\1\s*\)""", re.DOTALL),
    re.compile(r"""(?<!\w)ugettext(?:_lazy)?\(\s*(["'])(.*?)\1\s*\)""", re.DOTALL),
    re.compile(r"""(?<!\w)pgettext(?:_lazy)?\(\s*(["']).*?\1\s*,\s*(["'])(.*?)\2\s*\)""", re.DOTALL),
    re.compile(r"""(?<!\w)ngettext(?:_lazy)?\(\s*(["'])(.*?)\1\s*,\s*(["']).*?\3\s*,""", re.DOTALL),
]


def _clean_block(body):
    body = TAG_IN_BLOCK_RE.sub("", body)
    body = PLACEHOLDER_RE.sub(lambda m: "%(" + m.group(1).strip().split(".")[-1].split("|")[0].strip() + ")s", body)
    body = re.sub(r"\s+", " ", body).strip()
    return body


def extract_template(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    ids = set()
    for m in TRANS_RE.finditer(text):
        ids.add(m.group(2))
    for m in BLOCKTRANS_RE.finditer(text):
        msg = _clean_block(m.group(1))
        if msg:
            ids.add(msg)
    return ids


def extract_python(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    ids = set()
    for pattern in PY_PATTERNS:
        for m in pattern.finditer(text):
            ids.add(m.group(2) if pattern.pattern.startswith("(?<!") else m.group(m.lastindex or 1))
    return ids


def extract_project(root=ROOT):
    ids = set()
    templates = root / "templates"
    if templates.exists():
        for tpl in templates.rglob("*.html"):
            ids |= extract_template(tpl)
    apps = root / "apps"
    if apps.exists():
        for py in apps.rglob("*.py"):
            if any(part in py.parts for part in ("__pycache__", "migrations", "tests")):
                continue
            ids |= extract_python(py)
    return sorted(ids)


# ---------- `.po` read/merge/write ----------
def _unescape(s):
    return s.replace('\\"', '"').replace("\\n", "\n").replace("\\t", "\t").replace("\\\\", "\\")


def _escape(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def read_po(path):
    """Return list of (msgid, msgstr) entries + header msgstr for msgid "". Simple parser."""
    entries = {}
    header = ""
    if not path.exists():
        return entries, header
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    n = len(lines)
    while i < n:
        s = lines[i].strip()
        if s.startswith("msgid"):
            id_val = _unescape(s[len("msgid") :].strip().strip('"'))
            i += 1
            while i < n and lines[i].strip().startswith('"'):
                id_val += _unescape(lines[i].strip().strip('"'))
                i += 1
            str_val = ""
            if i < n and lines[i].strip().startswith("msgstr"):
                first = lines[i].strip()[len("msgstr") :].strip()
                if first.startswith('"'):
                    str_val = _unescape(first.strip('"'))
                i += 1
                while i < n and lines[i].strip().startswith('"'):
                    str_val += _unescape(lines[i].strip().strip('"'))
                    i += 1
            if id_val == "":
                header = str_val
            else:
                entries[id_val] = str_val
            continue
        i += 1
    return entries, header


def render_po(msgids, existing, header):
    out = ['msgid ""', 'msgstr ""']
    hdr = header or "Content-Type: text/plain; charset=UTF-8\n"
    for line in hdr.splitlines():
        out.append(f'"{_escape(line)}\\n"')
    out.append("")
    for msgid in msgids:
        out.append(f'msgid "{_escape(msgid)}"')
        out.append(f'msgstr "{_escape(existing.get(msgid, ""))}"')
        out.append("")
    return "\n".join(out)


def merge(po_path, msgids):
    existing, header = read_po(po_path)
    rendered = render_po(msgids, existing, header)
    return rendered


def main():
    po_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "locale" / "en" / "LC_MESSAGES" / "django.po"
    msgids = extract_project()
    rendered = merge(po_path, msgids)
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else po_path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    print(f"Extracted {len(msgids)} messages -> {out}")


if __name__ == "__main__":
    main()
