"""Small, careful minifiers for the site's own CSS and JS (used by build.py). They drop comments and spare whitespace and
never touch strings, templates or regular expressions. JS keeps its line breaks, so nothing depends on guessed semicolons."""
import re

def css(text):
    keep = []
    def stash(m):
        keep.append(m[0])
        return f"\x00{len(keep) - 1}\x00"
    text = re.sub(r'/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', lambda m: " " if m[0].startswith("/*") else stash(m), text, flags=re.S)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r" ?([{};,]) ?", r"\1", text)
    text = re.sub(r": ", ":", text)              # a space before a colon can matter in a selector; one after it never does
    text = text.replace(";}", "}")
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m[1])], text).strip() + "\n"

_BEFORE_REGEX = re.compile(r"(?:^|[(,=:\[!&|?{};+\-*%~^<>]|=>|\b(?:return|typeof|case|in|of|delete|void|throw|new|else|do))$")

def js(text):
    i, n = 0, len(text)
    def template(i):
        """end of the template literal that starts at i"""
        i += 1
        while text[i] != "`":
            if text[i] == "\\":
                i += 2
            elif text.startswith("${", i):
                depth, i = 1, i + 2
                while depth:
                    c = text[i]
                    if c == "`":
                        i = template(i)
                        continue
                    if c in "\"'":
                        i = string(i)
                        continue
                    depth += (c == "{") - (c == "}")
                    i += 1
            else:
                i += 1
        return i + 1
    def string(i):
        q, i = text[i], i + 1
        while text[i] != q:
            i += 2 if text[i] == "\\" else 1
        return i + 1
    def regex(i):
        i, cls = i + 1, False
        while text[i] != "/" or cls:
            if text[i] == "\\":
                i += 1
            elif text[i] in "[]":
                cls = text[i] == "["
            i += 1
        return i + 1
    parts = []                                   # (is literal, text)
    def plain(c):
        if parts and not parts[-1][0]:
            parts[-1][1] += c
        else:
            parts.append([False, c])
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            i = text.find("\n", i) if "\n" in text[i:] else n
            continue
        if text.startswith("/*", i):
            i = text.index("*/", i) + 2
            plain(" ")
            continue
        if c in "\"'`" or (c == "/" and _BEFORE_REGEX.search("".join(p[1] for p in parts[-3:]).rstrip())):
            j = template(i) if c == "`" else regex(i) if c == "/" else string(i)
            parts.append([True, text[i:j]])
            i = j
            continue
        plain(c)
        i += 1
    for k, (lit, s) in enumerate(parts):
        if not lit:
            s = re.sub(r"[ \t]*\r?\n\s*", "\n", s)
            s = re.sub(r"[ \t]+", " ", s)
            s = re.sub(r" ?([{}()\[\];,:?<>=&|*!%]) ?", r"\1", s)
            s = re.sub(r"([{(\[,;=?:&|])\n", r"\1", s)     # a line can never end with a full statement after these
            parts[k][1] = s
    text = "".join(p[1] for p in parts)
    return text.strip() + "\n"
