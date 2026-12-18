"""Reads Vintage Story's relaxed JSON (what Newtonsoft accepts and vanilla's asset files use): // and /* */ comments,
unquoted keys, single-quoted strings, trailing commas.

    from vsjson import loads, load
    obj = load("realworldassets/assets/realworldassets/blocktypes/tree/douglasfir/log.json")

loads raises ValueError with a line and column on a real syntax error.
"""
import json
import re

_IDENT = re.compile(r"[A-Za-z_$@][\w$@\-]*")
_NUM = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")


def to_strict(text):
    """Rewrites relaxed JSON as strict JSON (comments dropped, keys quoted, trailing commas removed)."""
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in "\"'":
            q = c; j = i + 1; buf = []
            while j < n and text[j] != q:
                if text[j] == "\\" and j + 1 < n:
                    if q == "'" and text[j + 1] == "'":
                        buf.append("'"); j += 2; continue
                    buf.append(text[j:j + 2]); j += 2; continue
                if q == "'" and text[j] == '"':
                    buf.append('\\"'); j += 1; continue
                if text[j] == "\n":
                    raise ValueError(f"unterminated string at {_where(text, i)}")
                if ord(text[j]) < 32:  # a raw tab in a string (vanilla's recipe patterns): escape it
                    buf.append("\\u%04x" % ord(text[j])); j += 1; continue
                buf.append(text[j]); j += 1
            if j >= n:
                raise ValueError(f"unterminated string at {_where(text, i)}")
            out.append('"' + "".join(buf) + '"')
            i = j + 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j < 0:
                raise ValueError(f"unterminated comment at {_where(text, i)}")
            i = j + 2
        elif c == ",":
            # drop a comma followed (after blanks and comments) by } or ]
            j = i + 1
            while j < n:
                if text[j].isspace():
                    j += 1
                elif text.startswith("//", j):
                    k = text.find("\n", j); j = n if k < 0 else k
                elif text.startswith("/*", j):
                    k = text.find("*/", j + 2); j = n if k < 0 else k + 2
                else:
                    break
            if j < n and text[j] in "}]":
                i += 1
            else:
                out.append(","); i += 1
        elif c.isdigit() or (c in ".+-" and _NUM.match(text, i)):
            m = _NUM.match(text, i)
            num = m.group(0)
            sign = "-" if num[0] == "-" else ""
            body = num.lstrip("+-")
            mant, _, exp = body.partition("e") if "e" in body else body.partition("E")
            if mant.startswith("."):
                mant = "0" + mant
            if mant.endswith("."):
                mant = mant + "0"
            out.append(sign + mant + (("e" + exp) if exp else ""))
            i = m.end()
        elif c.isalpha() or c in "_$@":
            m = _IDENT.match(text, i)
            word = m.group(0)
            # a bare word followed by ':' is a key; true/false/null stay as they are
            j = m.end()
            while j < n and text[j] in " \t\r\n":
                j += 1
            if j < n and text[j] == ":" and word not in ("true", "false", "null"):
                out.append(json.dumps(word))
            elif word in ("true", "false", "null"):
                out.append(word)
            elif word in ("Infinity", "NaN"):
                out.append(word)
            else:
                raise ValueError(f"unexpected word {word!r} at {_where(text, i)}")
            i = m.end()
        else:
            out.append(c); i += 1
    return "".join(out)


def _where(text, i):
    line = text.count("\n", 0, i) + 1
    col = i - (text.rfind("\n", 0, i) + 1) + 1
    return f"line {line}, column {col}"


def loads(text):
    if text.startswith("﻿"):
        text = text[1:]
    try:
        return json.loads(text)  # most files are strict JSON already, and the rewrite below is some 50 times slower
    except json.JSONDecodeError:
        pass
    strict = to_strict(text)
    try:
        return json.loads(strict)
    except json.JSONDecodeError as e:
        raise ValueError(f"{e.msg} near line {e.lineno} (of the comment-free text)") from None


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return loads(f.read())
