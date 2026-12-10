#!/usr/bin/env python3
"""Pure-Python .po -> .mo compiler (no GNU gettext required).

Usage: python tools/msgfmt.py locale/ar/LC_MESSAGES/django.po
"""

import struct
import sys
from pathlib import Path

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "'": "'", "\n": ""}


def _unquote(s):
    s = s.strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        s = s[1:-1]
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            out.append(_ESCAPES.get(s[i + 1], s[i + 1]))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _read_block(lines, i, first):
    """first = text after keyword on this line; consume following "..." lines."""
    value = first
    i += 1
    while i < len(lines) and lines[i].strip().startswith('"'):
        value += _unquote(lines[i])
        i += 1
    return value, i


def parse_po(text):
    entries = []
    lines = text.splitlines()
    i = 0
    n = len(lines)
    msgctxt = None
    msgid = None
    msgid_plural = None
    msgstr = {}
    fuzzy = False

    def flush():
        nonlocal msgctxt, msgid, msgid_plural, msgstr, fuzzy
        if msgid is not None:
            entries.append((msgctxt, msgid, msgid_plural, dict(msgstr), fuzzy))
        msgctxt = None
        msgid = None
        msgid_plural = None
        msgstr = {}
        fuzzy = False

    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("#"):
            if s.startswith("#,") and "fuzzy" in s:
                fuzzy = True
            i += 1
            continue
        if s.startswith("msgctxt"):
            if msgid is not None:
                flush()
            msgctxt, i = _read_block(lines, i, _unquote(s[len("msgctxt") :]))
            continue
        if s.startswith("msgid_plural"):
            msgid_plural, i = _read_block(lines, i, _unquote(s[len("msgid_plural") :]))
            continue
        if s.startswith("msgid"):
            if msgid is not None:
                flush()
            msgid, i = _read_block(lines, i, _unquote(s[len("msgid") :]))
            continue
        if s.startswith("msgstr"):
            rest = s[len("msgstr") :].strip()
            if rest.startswith("["):
                idx = int(rest[1 : rest.index("]")])
                first = _unquote(rest[rest.index("]") + 1 :])
            else:
                idx = 0
                first = _unquote(rest)
            val, i = _read_block(lines, i, first)
            msgstr[idx] = msgstr.get(idx, "") + val
            continue
        i += 1
    flush()
    return entries


def compile_mo(entries):
    catalog = {}
    for msgctxt, msgid, msgid_plural, msgstr, fuzzy in entries:
        if fuzzy:
            continue
        key = msgid if msgctxt is None else msgctxt + "\x04" + msgid
        if msgid == "":
            value = msgstr.get(0, "")
        elif msgid_plural is not None:
            key = key + "\x00" + msgid_plural
            value = "\x00".join(msgstr.get(i, "") for i in sorted(msgstr))
        else:
            value = msgstr.get(0, "")
        catalog[key] = value

    keys = sorted(catalog.keys())
    offsets = []
    ids = strs = b""
    for k in keys:
        id_bytes = k.encode("utf-8")
        s_bytes = catalog[k].encode("utf-8")
        offsets.append((len(ids), len(id_bytes), len(strs), len(s_bytes)))
        ids += id_bytes + b"\x00"
        strs += s_bytes + b"\x00"

    n = len(keys)
    keystart = 7 * 4 + 16 * n
    valuestart = keystart + len(ids)
    koffsets = []
    voffsets = []
    for o1, l1, o2, l2 in offsets:
        koffsets += [l1, o1 + keystart]
        voffsets += [l2, o2 + valuestart]

    output = struct.pack("Iiiiiii", 0x950412DE, 0, n, 7 * 4, 7 * 4 + n * 8, 0, 0)
    output += struct.pack("i" * len(koffsets), *koffsets)
    output += struct.pack("i" * len(voffsets), *voffsets)
    output += ids + strs
    return output


def main():
    src = Path(sys.argv[1])
    entries = parse_po(src.read_text(encoding="utf-8"))
    dst = src.with_suffix(".mo")
    dst.write_bytes(compile_mo(entries))
    print(f"Compiled {len(entries)} entries -> {dst}")


if __name__ == "__main__":
    main()
