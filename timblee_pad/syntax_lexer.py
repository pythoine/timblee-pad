# Timblee Pad — Copyright (C) 2026 Bruno Machado
# SPDX-License-Identifier: GPL-3.0-or-later
"""Conservative, block-incremental lexical highlighting (not syntax validation).

Offsets are Python character offsets, converted to UTF-16 by the Qt adapter.
Each character receives at most one token role. Unknown syntax remains plain.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import NamedTuple


class Span(NamedTuple):
    start: int
    end: int
    role: str


class TagEvent(NamedTuple):
    position: int
    kind: str  # start, end, self, discard
    name: str
    closing: bool


class Tag(NamedTuple):
    start: int
    end: int
    name: str
    closing: bool


VOID_HTML = frozenset("area base br col embed hr img input link meta param source track wbr".split())
# HTML raw text and RCDATA are not nested markup.
RAW_HTML = frozenset("script style textarea title xmp iframe noembed noframes plaintext".split())
RAW_END = {name: re.compile(r"</" + name + r"(?=[\s/>]|$)", re.I)
           for name in RAW_HTML if name != "plaintext"}
JS_TYPES = frozenset(("", "module", "text/javascript", "application/javascript",
                      "text/ecmascript", "application/ecmascript",
                      "application/json", "application/ld+json", "importmap", "speculationrules"))
DOCTYPE = re.compile(r"<!DOCTYPE(?=\s|>|$)")
HTML_DOCTYPE = re.compile(DOCTYPE.pattern, re.I)
NAME = re.compile(r"[A-Za-z_\u0080-\U0010ffff][\w:.-]*")
ATTR = re.compile(r"[A-Za-z_:\u0080-\U0010ffff][\w:.-]*")
ENTITY = re.compile(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z_][\w:.-]*);")
CSS_IDENT = re.compile(r"(?:--[\w-]+|-?(?:[A-Za-z_\u0080-\U0010ffff]|\\.)(?:[\w-]|\\.)*)")
CSS_NUMBER = re.compile(r"[+-]?(?:\d*\.\d+|\d+)(?:[eE][+-]?\d+)?(?:%|[A-Za-z]+)?")
CSS_TAIL = re.compile(r"[\w-]+")
HEX = re.compile(r"#[\da-fA-F]+")
JS_WORD = re.compile(r"[$\w\u0080-\U0010ffff]+")
JS_KEYWORDS = frozenset("const let var function return if else for while class new true false null undefined async await import export from switch case break continue throw try catch finally do of in typeof void delete yield default extends super this".split())
JS_REGEX_AFTER = frozenset("return throw case yield typeof void delete in of new".split())
DECL_AT = frozenset("font-face page counter-style property font-palette-values viewport".split())
RULE_AT = frozenset("media supports layer container document scope starting-style keyframes -webkit-keyframes".split())


@dataclass(frozen=True, slots=True)
class CSSState:
    # Each brace establishes a rule list or declaration list.
    stack: tuple[str, ...] = ()
    phase: str = "head"
    at: str = ""
    parens: int = 0
    brackets: int = 0
    mode: str = ""
    quote: str = ""


@dataclass(frozen=True, slots=True)
class JSState:
    mode: str = ""
    quote: str = ""
    regex_allowed: bool = True
    after_dot: bool = False
    template: tuple[str, ...] = ()
    control: bool = False
    parens: tuple[bool, ...] = ()


@dataclass(frozen=True, slots=True)
class MarkupState:
    mode: str = "text"
    name: str = ""
    closing: bool = False
    phase: str = "attribute"
    quote: str = ""
    subset: int = 0
    attr: str = ""
    raw_type: str = ""
    css: CSSState = CSSState()
    js: JSState = JSState()


def _add(spans, start, end, role):
    if end > start:
        if spans and spans[-1].end == start and spans[-1].role == role:
            spans[-1] = Span(spans[-1].start, end, role)
        else:
            spans.append(Span(start, end, role))


def _quoted(text: str, i: int, quote: str, *, escaped: bool) -> tuple[int, bool]:
    """Scan after the opening quote. Return end and whether it closed."""
    while i < len(text):
        if escaped and text[i] == "\\":
            i += 2
        elif text[i] == quote:
            return i + 1, True
        else:
            i += 1
    return len(text), False


def _statement_boundary(text: str, i: int) -> str:
    """Find a same-line structural boundary, ignoring protected regions."""
    parens = brackets = 0
    while i < len(text):
        c = text[i]
        if text[i:i+4].lower() == "url(":
            i += 4
            while i < len(text) and text[i] != ")":
                if text[i] in "\"'":
                    i, _ = _quoted(text, i+1, text[i], escaped=True)
                else:
                    i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                return ""
            i = end + 2
            continue
        if c in "\"'":
            i, _ = _quoted(text, i + 1, c, escaped=True)
            continue
        if c == "\\":
            i += 2
            continue
        if c == "(":
            parens += 1
        elif c == ")":
            parens = max(0, parens - 1)
        elif c == "[":
            brackets += 1
        elif c == "]":
            brackets = max(0, brackets - 1)
        elif not parens and not brackets and c in "{};":
            return c
        i += 1
    return ""


def lex_css(text: str, state: CSSState = CSSState()) -> tuple[list[Span], CSSState]:
    spans: list[Span] = []
    stack, phase, at = state.stack, state.phase, state.at
    parens, brackets, mode, quote = state.parens, state.brackets, state.mode, state.quote
    i, n = 0, len(text)
    if mode == "overflow":
        return spans, state
    while i < n:
        c = text[i]
        if mode == "url":
            # Unquoted URL tokens are not CSS comments or numeric values.
            j = i
            while j < n and text[j] != ")":
                j += 2 if text[j] == "\\" else 1
            _add(spans, i, min(j, n), "value")
            i = min(j, n)
            if i < n:
                mode = ""
            else:
                break
            continue
        if mode == "comment" or (not mode and text.startswith("/*", i)):
            end = text.find("*/", i if mode else i + 2)
            j = n if end < 0 else end + 2
            _add(spans, i, j, "comment")
            mode = "comment" if end < 0 else ""
            i = j
            continue
        if mode == "string" or c in "\"'":
            q = quote if mode else c
            j, closed = _quoted(text, i if mode else i + 1, q, escaped=True)
            _add(spans, i, j, "value")
            # CSS ordinary strings may continue only with an escaped newline.
            mode, quote = ("string", q) if not closed and _line_continues(text) else ("", "")
            i = j
            continue
        if c.isspace():
            i += 1
            continue
        context = stack[-1] if stack else "rules"
        top = not parens and not brackets
        if top and c == "{":
            if len(stack) >= 256:
                return spans, CSSState(mode="overflow")
            if phase == "value" and at == "custom":
                stack += ("custom",)
            elif context == "custom":
                stack += ("custom",)
            elif phase == "at":
                stack += ("decls" if at in DECL_AT else "rules" if at in RULE_AT else "unknown",)
            else:
                stack += ("decls",)
            phase, at = "head", ""
            i += 1
            continue
        if top and c == "}":
            stack = stack[:-1]
            phase, at = ("value", "custom") if stack and context == "custom" else ("head", "")
            i += 1
            continue
        if top and c == ";":
            phase, at = "head", ""
            i += 1
            continue
        if top and phase == "before_value" and c == ":":
            phase = "value"
            i += 1
            continue
        if top and phase == "head":
            if c == "@":
                m = CSS_IDENT.match(text, i + 1)
                if m:
                    at = m.group().lower()
                    _add(spans, i, m.end(), "at_rule")
                    i, phase = m.end(), "at"
                    continue
            if context == "decls":
                m = CSS_IDENT.match(text, i)
                colon = m.end() if m else i
                while colon < n:
                    if text[colon].isspace():
                        colon += 1
                    elif text.startswith("/*", colon):
                        comment_end = text.find("*/", colon+2)
                        if comment_end < 0:
                            break
                        colon = comment_end + 2
                    else:
                        break
                if m and colon < n and text[colon] == ":":
                    boundary = _statement_boundary(text, colon + 1)
                    custom = m.group().startswith("--")
                    # An identifier:pseudo preceding a brace is a nested selector.
                    # Across lines, ambiguous compact heads stay plain.
                    separated = colon + 1 == n or text[colon + 1].isspace()
                    if custom or boundary in (";", "}") or (not boundary and separated):
                        _add(spans, i, m.end(), "property")
                        phase, at, i = "before_value", "custom" if custom else "", m.end()
                        continue
                    phase = "selector" if boundary == "{" else "unknown"
                else:
                    phase = "selector" if _statement_boundary(text, i) == "{" else "unknown"
            elif context == "rules":
                phase = "selector"
            else:
                phase = "unknown"
        if c == "(":
            parens += 1
        elif c == ")":
            parens = max(0, parens - 1)
        elif c == "[":
            brackets += 1
        elif c == "]":
            brackets = max(0, brackets - 1)
        if c == "#":
            ident = CSS_TAIL.match(text, i+1)
            if ident:
                j = ident.end()
                if phase == "value" and len(ident.group()) in (3, 4, 6, 8) and HEX.fullmatch(text[i:j]):
                    _add(spans, i, j, "number")
                elif phase == "selector":
                    _add(spans, i, j, "selector")
                i = j
                continue
        m = CSS_IDENT.match(text, i)
        if m:
            j = m.end()
            if phase == "selector":
                _add(spans, i, j, "selector")
            if m.group().lower() == "url" and j < n and text[j] == "(" and phase in ("value", "at"):
                parens += 1
                i = j + 1
                while i < n and text[i].isspace():
                    i += 1
                if i == n or text[i] not in "\"'":
                    mode = "url"
                continue
            i = j
            continue
        m = CSS_NUMBER.match(text, i)
        if m:
            j = m.end()
            # Consume an entire dimension/identifier rather than its digits.
            tail = CSS_TAIL.match(text, j)
            if tail:
                j = tail.end()
            elif phase in ("value", "at"):
                _add(spans, i, j, "number")
            elif phase == "selector":
                _add(spans, i, j, "selector")
            i = j
            continue
        if phase == "selector":
            _add(spans, i, i+1, "selector")
        i += 1
    if mode == "string" and not _line_continues(text):
        mode, quote = "", ""
    return spans, CSSState(stack, phase, at, parens, brackets, mode, quote)


def _line_continues(text: str) -> bool:
    return (len(text) - len(text.rstrip("\\"))) % 2 == 1


def _regex_end(text: str, i: int) -> int:
    in_class = False
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "[":
            in_class = True
        elif c == "]":
            in_class = False
        elif c == "/" and not in_class:
            i += 1
            while i < len(text) and text[i].isalpha():
                i += 1
            return i
        i += 1
    return len(text)


def _template_end(text: str, i: int, contexts: tuple[str, ...]) -> tuple[int, tuple[str, ...]]:
    stack = list(contexts)
    while i < len(text) and stack:
        if len(stack) > 256:
            return len(text), ("opaque",)
        top = stack[-1]
        c = text[i]
        if top == "opaque":
            return len(text), tuple(stack)
        if top == "comment":
            end = text.find("*/", i)
            if end < 0:
                return len(text), tuple(stack)
            i = end+2
            stack.pop()
            continue
        if top in ("\"", "'"):
            i, closed = _quoted(text, i, top, escaped=True)
            if closed or not _line_continues(text):
                stack.pop()
            continue
        if top == "template":
            if c == "\\":
                i += 2
                continue
            if c == "`":
                stack.pop()
            elif text.startswith("${", i):
                stack.append("expression")
                i += 2
                continue
        else:
            if text.startswith("//", i):
                return len(text), tuple(stack)
            if text.startswith("/*", i):
                stack.append("comment")
                i += 2
                continue
            if c in ("\"", "'"):
                stack.append(c)
            elif c == "`":
                stack.append("template")
            elif c == "{":
                stack.append("expression")
            elif c == "}":
                stack.pop()
        i += 1
    return min(i, len(text)), tuple(stack)


def lex_js(text: str, state: JSState = JSState()) -> tuple[list[Span], JSState]:
    spans: list[Span] = []
    mode, quote, allowed, dot = state.mode, state.quote, state.regex_allowed, state.after_dot
    template, control, parens = state.template, state.control, state.parens
    if template == ("opaque",):
        return spans, state
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if template or (not mode and c == "`"):
            j, template = _template_end(text, i if template else i+1, template or ("template",))
            _add(spans, i, j, "value")
            i, allowed, dot, control = j, False, False, False
            continue
        if mode == "comment" or (not mode and text.startswith("/*", i)):
            end = text.find("*/", i if mode else i + 2)
            j = n if end < 0 else end + 2
            _add(spans, i, j, "comment")
            mode = "comment" if end < 0 else ""
            i = j
            continue
        if mode == "string" or c in "\"'":
            q = quote if mode else c
            j, closed = _quoted(text, i if mode else i + 1, q, escaped=True)
            _add(spans, i, j, "value")
            mode, quote = ("string", q) if not closed and (q == "`" or _line_continues(text)) else ("", "")
            i, allowed, dot = j, False, False
            continue
        if c.isspace():
            i += 1
            continue
        if text.startswith("//", i):
            _add(spans, i, n, "comment")
            break
        if c == "/" and allowed:
            j = _regex_end(text, i + 1)
            _add(spans, i, j, "value")
            i, allowed, dot = j, False, False
            continue
        m = JS_WORD.match(text, i)
        if m:
            word = m.group()
            after = m.end()
            while after < n and text[after].isspace():
                after += 1
            if not dot and word in JS_KEYWORDS and text[after:after+1] != ":":
                _add(spans, i, m.end(), "keyword")
            control = not dot and word in {"if", "while", "for", "with", "switch", "catch"}
            allowed, dot, i = word in JS_REGEX_AFTER and not dot, False, m.end()
            continue
        if text.startswith(("++", "--"), i):
            i += 2
            dot = False
            continue
        # A slash after a control condition can begin a regex, but a slash
        # after an ordinary call/expression is division.
        if c == "(":
            parens += (control,)
            if len(parens) > 256:
                return spans, JSState(template=("opaque",))
            allowed = True
        elif c == ")":
            allowed = parens[-1] if parens else False
            parens = parens[:-1]
        else:
            allowed = c in "[{=,:;!?&|+-*%~^<>/"
        control = False
        dot = c == "."
        i += 1
    if mode == "string" and quote != "`" and not _line_continues(text):
        mode, quote = "", ""
    return spans, JSState(mode, quote, allowed, dot, template, control, parens)


def lex_markup(text: str, language: str, state: MarkupState = MarkupState()
               ) -> tuple[list[Span], MarkupState, list[TagEvent]]:
    spans: list[Span] = []
    events: list[TagEvent] = []
    html = language == "html"
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        mode = state.mode
        if mode in ("comment", "cdata", "pi"):
            delimiter, role = {"comment": ("-->", "comment"), "cdata": ("]]>", "value"), "pi": ("?>", "keyword")}[mode]
            end = text.find(delimiter, i)
            j = n if end < 0 else end + len(delimiter)
            _add(spans, i, j, role)
            i = j
            if end >= 0:
                state = MarkupState()
            continue
        if mode == "doctype":
            j, quote, subset = i, state.quote, state.subset
            while j < n:
                if quote == "comment" or (not quote and text.startswith("<!--", j)):
                    end = text.find("-->", j if quote else j+4)
                    j = n if end < 0 else end+3
                    quote = "comment" if end < 0 else ""
                    continue
                ch = text[j]
                j += 1
                if quote:
                    if ch == quote:
                        quote = ""
                elif ch in "\"'":
                    quote = ch
                elif ch == "[" and not html:
                    subset += 1
                elif ch == "]" and subset:
                    subset -= 1
                elif ch == ">" and not subset:
                    break
            _add(spans, i, j, "doctype")
            state = MarkupState() if j > i and text[j-1] == ">" and not quote and not subset else replace(state, quote=quote, subset=subset)
            i = j
            continue
        if mode == "raw":
            name = state.name
            closing = None if name == "plaintext" else RAW_END[name].search(text, i)
            j = closing.start() if closing else n
            if name == "style" and state.raw_type.strip().lower() in ("", "text/css"):
                embedded, css = lex_css(text[i:j], state.css)
                state = replace(state, css=css)
            elif name == "script" and state.raw_type.strip().lower().split(";",1)[0].strip() in JS_TYPES:
                embedded, js = lex_js(text[i:j], state.js)
                state = replace(state, js=js)
            elif name in ("textarea", "title"):
                embedded = [Span(m.start(), m.end(), "entity") for m in ENTITY.finditer(text[i:j])]
            else:
                embedded = []
            spans.extend(Span(i+s.start, i+s.end, s.role) for s in embedded)
            i = j
            if closing:
                state = MarkupState()
            continue
        if mode == "tag":
            if state.quote:
                j, closed = _quoted(text, i, state.quote, escaped=False)
                _add(spans, i, j, "value")
                if html and state.name in ("script", "style") and state.attr == "type":
                    state = replace(state, raw_type=(state.raw_type + "\n" + text[i:j-1 if closed else j])[:128])
                i = j
                if closed:
                    state = replace(state, quote="", phase="attribute", attr="")
                continue
            if c.isspace():
                i += 1
                continue
            if c == ">" or text.startswith("/>", i):
                self_close = c == "/"
                j = i + (2 if self_close else 1)
                _add(spans, i, j, "tag")
                name, closing = state.name, state.closing
                events.append(TagEvent(j, "self" if (self_close and not (html and name in RAW_HTML)) or (html and name in VOID_HTML) else "end", name, closing))
                # HTML non-void raw elements still open even with a slash.
                state = MarkupState(mode="raw", name=name, raw_type=state.raw_type) if html and not closing and name in RAW_HTML else MarkupState()
                i = j
                continue
            if c == "<":
                events.append(TagEvent(i, "discard", state.name, state.closing))
                state = MarkupState()
                continue
            if state.phase == "value":
                if c in "\"'":
                    j, closed = _quoted(text, i+1, c, escaped=False)
                    _add(spans, i, j, "value")
                    if html and state.name in ("script", "style") and state.attr == "type":
                        state = replace(state, raw_type=text[i+1:j-1 if closed else j][:128])
                    state = replace(state, quote="" if closed else c, phase="attribute" if closed else "value", attr="" if closed else state.attr)
                    i = j
                    continue
                if html:
                    j = i
                    while j < n and not text[j].isspace() and text[j] not in "<>":
                        j += 1
                    _add(spans, i, j, "value")
                    if state.name in ("script", "style") and state.attr == "type":
                        state = replace(state, raw_type=text[i:j][:128])
                    i, state = j, replace(state, phase="attribute", attr="")
                    continue
                state = replace(state, phase="attribute")
            if state.phase == "equals":
                if c == "=":
                    _add(spans, i, i+1, "tag")
                    state = replace(state, phase="value")
                    i += 1
                    continue
                state = replace(state, phase="attribute")
            m = ATTR.match(text, i)
            if m and not state.closing:
                _add(spans, i, m.end(), "attribute")
                i, state = m.end(), replace(state, phase="equals", attr=m.group().lower() if html else m.group())
                continue
            i += 1
            continue
        # Text mode: only actual syntactic delimiters may enter another mode.
        if text.startswith("<!--", i):
            _add(spans, i, i+4, "comment")
            i, state = i+4, MarkupState(mode="comment")
            continue
        if not html and text.startswith("<![CDATA[", i):
            _add(spans, i, i+9, "value")
            i, state = i+9, MarkupState(mode="cdata")
            continue
        if not html and text.startswith("<?", i):
            _add(spans, i, i+2, "keyword")
            i, state = i+2, MarkupState(mode="pi")
            continue
        m = (HTML_DOCTYPE if html else DOCTYPE).match(text, i) if c == "<" else None
        if m:
            _add(spans, i, m.end(), "doctype")
            i, state = m.end(), MarkupState(mode="doctype")
            continue
        if c == "<":
            closing = text.startswith("</", i)
            m = NAME.match(text, i + (2 if closing else 1))
            if m:
                name = m.group().lower() if html else m.group()
                events.append(TagEvent(i, "start", name, closing))
                _add(spans, i, m.end(), "tag")
                i, state = m.end(), MarkupState(mode="tag", name=name, closing=closing)
                continue
        if c == "&":
            m = ENTITY.match(text, i)
            if m:
                _add(spans, i, m.end(), "entity")
                i = m.end()
                continue
        # Plain text does not receive a syntax format.
        i += 1
    return spans, state, events


def complete_tags(events) -> list[Tag]:
    """Assemble complete tags, including those crossing line boundaries."""
    tags = []
    opening = None
    for event in events:
        if event.kind == "start":
            opening = event
        else:
            if event.kind == "end" and opening and (opening.name, opening.closing) == (event.name, event.closing):
                tags.append(Tag(opening.position, event.position, event.name, event.closing))
            opening = None
    return tags


def matching_tags(tags: list[Tag], position: int) -> tuple[Tag, Tag] | None:
    index = next((i for i, t in enumerate(tags) if t.start <= position <= t.end), None)
    if index is None:
        return None
    current = tags[index]
    candidates = reversed(tags[:index]) if current.closing else iter(tags[index+1:])
    depth = 1
    for tag in candidates:
        if tag.name == current.name:
            depth += 1 if tag.closing == current.closing else -1
            if not depth:
                return current, tag
    return None
