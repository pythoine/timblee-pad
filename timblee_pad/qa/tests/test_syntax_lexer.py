"""Semantic regressions: positive, negative, state and actual Qt ranges."""
from __future__ import annotations

import os
import random
import unittest

from timblee_pad.syntax_lexer import (
    CSSState, JSState, MarkupState, TagEvent, complete_tags,
    lex_css, lex_js, lex_markup, matching_tags,
)


def markup(text, language="html"):
    state = MarkupState()
    spans, events, offset = [], [], 0
    for line in text.split("\n"):
        local, state, tags = lex_markup(line, language, state)
        spans.extend((offset+s.start, offset+s.end, s.role) for s in local)
        events.extend(TagEvent(offset+e.position, e.kind, e.name, e.closing) for e in tags)
        offset += len(line)+1
    return spans, complete_tags(events), state


def stylesheet(text):
    state = CSSState()
    spans, offset = [], 0
    for line in text.split("\n"):
        local, state = lex_css(line, state)
        spans.extend((offset+s.start, offset+s.end, s.role) for s in local)
        offset += len(line)+1
    return spans, state


class SemanticTests(unittest.TestCase):
    def roles(self, text, spans, fragment, role, start=0):
        pos = text.index(fragment, start)
        result = [None] * len(text)
        for a,b,r in spans:
            self.assertTrue(0 <= a < b <= len(text))
            for i in range(a,b):
                self.assertIsNone(result[i], f"overlap at {i}: {text!r}")
                result[i] = r
        self.assertEqual(result[pos:pos+len(fragment)], [role]*len(fragment), fragment)

    def test_html_quoted_and_boolean_attributes(self):
        text = '<div class="foo bar" title="hello > world" hidden data-x=yes>plain</div>'
        spans, tags, _ = markup(text)
        for fragment in ('"foo bar"', '"hello > world"', 'yes'):
            self.roles(text, spans, fragment, "value")
        for fragment in ('class', 'title', 'hidden', 'data-x'):
            self.roles(text, spans, fragment, "attribute")
        self.roles(text, spans, "plain", None)
        self.assertEqual(len(tags), 2)

    def test_fake_raw_and_comment_openers_in_attribute(self):
        text = '<div title="<script><!--"><p>normal</p></div>'
        spans, tags, state = markup(text)
        self.roles(text, spans, '"<script><!--"', "value")
        self.roles(text, spans, "normal", None)
        self.assertEqual([t.name for t in tags], ["div", "p", "p", "div"])
        self.assertEqual(state, MarkupState())

    def test_multiline_attribute_and_tag(self):
        text = '<div\n title="first >\nsecond <!--"\n hidden>text</div>'
        spans, tags, state = markup(text)
        self.roles(text, spans, "second <!--", "value")
        self.roles(text, spans, "hidden", "attribute")
        self.roles(text, spans, "text", None)
        self.assertEqual(text[tags[0].start:tags[0].end], text[:text.index(">text")+1])
        self.assertEqual(state, MarkupState())

    def test_comments_and_entities(self):
        text = '<!-- <style>\n<script> --> <b>&amp;</b>'
        spans, tags, _ = markup(text)
        self.roles(text, spans, "<style>", "comment")
        self.roles(text, spans, "<script>", "comment")
        self.roles(text, spans, "&amp;", "entity")
        self.assertEqual([t.name for t in tags], ["b", "b"])

    def test_xml_cdata_pi_doctype_and_case(self):
        text = '<?xml version="1.0"?>\n<!DOCTYPE root [\n<!ENTITY x "a>b">\n]>\n<root attr="a>b"><![CDATA[<fake>\n<!--]]><Item/></root>'
        spans, tags, _ = markup(text, "xml")
        self.roles(text, spans, '<?xml version="1.0"?>', "keyword")
        self.roles(text, spans, '<!ENTITY x "a>b">', "doctype")
        self.roles(text, spans, '"a>b"', "value", text.index("<root"))
        self.roles(text, spans, "<fake>", "value")
        self.roles(text, spans, "<!--", "value")
        self.assertEqual([t.name for t in tags], ["root", "root"])
        self.assertIsNone(matching_tags(markup("<A></a>", "xml")[1], 1))
        self.assertIsNotNone(matching_tags(markup("<A></a>")[1], 1))

    def test_xml_script_is_markup_not_javascript(self):
        text = "<script>const <thing/> return</script>"
        spans, _, _ = markup(text, "xml")
        self.roles(text, spans, "const", None)
        self.roles(text, spans, "<thing/>", "tag")

    def test_html_raw_title_textarea(self):
        text = '<textarea><div><!-- &amp;</textarea><title><b></title><p>real</p>'
        spans, tags, _ = markup(text)
        self.roles(text, spans, "<div><!--", None)
        self.roles(text, spans, "&amp;", "entity")
        self.roles(text, spans, "<b>", None)
        self.assertEqual([t.name for t in tags], ["textarea","textarea","title","title","p","p"])

    def test_css_selector_is_not_property_or_number(self):
        text = 'a:hover, #abc, .col-2 { color: #abc; margin: -2px; opacity: .5; }'
        spans, _ = stylesheet(text)
        for fragment in ("a:hover", "#abc", ".col-2"):
            self.roles(text, spans, fragment, "selector")
        self.roles(text, spans, "color", "property")
        for fragment in ("#abc", "-2px", ".5"):
            self.roles(text, spans, fragment, "number", text.index("{"))

    def test_css_strings_cannot_open_comments(self):
        text = 'a { content: "/* never comment";\n width: 10px; }'
        spans, state = stylesheet(text)
        self.roles(text, spans, '"/* never comment"', "value")
        self.roles(text, spans, "width", "property")
        self.roles(text, spans, "10px", "number")
        self.assertEqual(state, CSSState())

    def test_css_comments_cannot_open_rules(self):
        text = 'a { /* } #abc\ncolor: 7px; */ width: 5px; }'
        spans, _ = stylesheet(text)
        self.roles(text, spans, "color: 7px;", "comment")
        self.roles(text, spans, "width", "property")
        self.roles(text, spans, "5px", "number")

    def test_css_escaped_string_continuation(self):
        text = 'a { content: "first' + "\\" + '\n/* still string"; width: 10px; }'
        spans, _ = stylesheet(text)
        self.roles(text, spans, "/* still string", "value")
        self.roles(text, spans, "width", "property")

    def test_css_unquoted_url_is_protected(self):
        text = 'a { background: url(https://example.test/a/*b#abc); color: #123456; }'
        spans, _ = stylesheet(text)
        self.roles(text, spans, "https://example.test/a/*b#abc", "value")
        self.roles(text, spans, "color", "property")
        self.roles(text, spans, "#123456", "number")

    def test_css_nested_rules_and_comment_separated_colon(self):
        text = '@media (min-width: 700px) {\n a:hover { color /* c */: red; &:focus { opacity: 0.5; } }\n}'
        spans, state = stylesheet(text)
        self.roles(text, spans, "@media", "at_rule")
        self.roles(text, spans, "700px", "number")
        self.roles(text, spans, "a:hover", "selector")
        self.roles(text, spans, "color", "property")
        self.roles(text, spans, "/* c */", "comment")
        self.roles(text, spans, "&:focus", "selector")
        self.roles(text, spans, "opacity", "property")
        self.assertEqual(state, CSSState())

    def test_css_invalid_hex_and_identifier_not_numbers(self):
        text = 'a { color: #12345; foo: thing-2; --x: #abcd; }'
        spans, _ = stylesheet(text)
        self.roles(text, spans, "#12345", None)
        self.roles(text, spans, "thing-2", None)
        self.roles(text, spans, "--x", "property")
        self.roles(text, spans, "#abcd", "number")

    def test_embedded_css_matches_standalone(self):
        css = 'a:hover {\n/* comment\n width: 3px */ color: #abc; content: "/* text"; }'
        plain, _ = stylesheet(css)
        html = '<style>' + css + '</style><p>plain</p>'
        spans, _, state = markup(html)
        self.assertEqual([(a-7,b-7,r) for a,b,r in spans if 7 <= a < b <= 7+len(css)], plain)
        self.assertEqual(state, MarkupState())

    def test_embedded_javascript_url_and_comments(self):
        text = '<script>const url = "https://example.test"; /*\nreturn <p>\n*/ let x = true; // return\n</script><p>plain</p>'
        spans, tags, _ = markup(text)
        self.roles(text, spans, '"https://example.test"', "value")
        self.roles(text, spans, "return <p>", "comment")
        self.roles(text, spans, "let", "keyword")
        self.roles(text, spans, "true", "keyword")
        self.roles(text, spans, "// return", "comment")
        self.roles(text, spans, "plain", None)
        self.assertEqual([t.name for t in tags], ["script","script","p","p"])

    def test_js_multiline_nested_template(self):
        text = '<script>const x = `first\n${`nested ${1}`} /* text\nreturn`; let ok = true;</script>'
        spans, _, _ = markup(text)
        self.roles(text, spans, "${`nested ${1}`} /* text", "value")
        self.roles(text, spans, "return`", "value")
        self.roles(text, spans, "let", "keyword")

    def test_js_regex_and_property_access(self):
        line = r'if (ok) /https?:\/\//.test(url); obj.return; const x = 10 / 2;'
        spans, _ = lex_js(line)
        self.roles(line, spans, r'/https?:\/\//', "value")
        self.roles(line, spans, "return", None)
        self.roles(line, spans, "const", "keyword")
        self.roles(line, spans, "10 / 2", None)

    def test_non_javascript_script_type_is_plain(self):
        text = '<script type="text/plain">const let /* text</script><script type=module>const ok = true;</script>'
        spans, tags, _ = markup(text)
        self.roles(text, spans, "const let /* text", None)
        self.roles(text, spans, "const", "keyword", text.index("module"))
        self.assertEqual(len(tags), 4)

    def test_raw_end_tag_can_span_blocks(self):
        text = '<script>const x = 1;</script\n><p>outer</p>'
        spans, tags, state = markup(text)
        self.roles(text, spans, "outer", None)
        self.assertEqual([t.name for t in tags], ["script","script","p","p"])
        self.assertEqual(state, MarkupState())

    def test_xml_doctype_comment_cannot_close_subset(self):
        text = '<!DOCTYPE root [<!-- ]> <fake> -->\n<!ELEMENT root ANY>]><root/>'
        spans, tags, _ = markup(text, "xml")
        self.roles(text, spans, "<fake>", "doctype")
        self.roles(text, spans, "<!ELEMENT root ANY>", "doctype")
        self.assertEqual(tags, [])

    def test_html_raw_end_obeys_html_not_js_strings(self):
        text = '<script>const x = "</script><p>outer</p>'
        spans, tags, state = markup(text)
        self.roles(text, spans, "outer", None)
        self.assertEqual([t.name for t in tags], ["script","script","p","p"])
        self.assertEqual(state, MarkupState())

    def test_matching_excludes_fake_and_self_closing_tags(self):
        text = '<div a="<div>"><!-- </div> --><script>const s="<div>";</script><div/><div>inner</div></div>'
        spans, tags, _ = markup(text)
        pair = matching_tags(tags, 2)
        self.assertIsNotNone(pair)
        self.assertEqual(pair[1].start, text.rindex("</div>"))
        self.assertIsNone(matching_tags(tags, text.index("</div>")+3))
        self.assertIsNone(matching_tags(tags, text.index("<div/>")+2))
        inner = matching_tags(tags, text.index("<div>inner")+2)
        self.assertEqual(text[inner[1].start:inner[1].end], "</div>")
        self.assertNotEqual(inner[1], pair[1])

    def test_malformed_and_partial_input_does_not_overlap(self):
        rng = random.Random(321)
        alphabet = '<>/&;:=#\\\"\'`{}[]() abc-0*\n😀'
        for lexer, initial in ((lex_css, CSSState()), (lex_js, JSState()),
                               (lambda t,s: lex_markup(t, "html", s), MarkupState()),
                               (lambda t,s: lex_markup(t, "xml", s), MarkupState())):
            for _ in range(120):
                state = initial
                for _ in range(3):
                    line = "".join(rng.choices(alphabet.replace("\n",""), k=rng.randrange(0,100)))
                    spans, state, *_ = lexer(line, state)
                    last = 0
                    for a,b,_ in spans:
                        self.assertTrue(last <= a < b <= len(line), (line, spans))
                        last = b


# These tests validate Qt's actual format ranges, not just the lexical stream.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QTextCursor, QTextDocument
    from timblee_pad.code_editor import CodeEditor, HTMLHighlighter, CSSHighlighter, XMLHighlighter, EDITOR_COLOR_SCHEMES
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6 unavailable; Qt integration not executed")
class QtSemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def colour(self, block, offset):
        for f in block.layout().formats():
            if f.start <= offset < f.start+f.length:
                return f.format.foreground().color().name()
        return None

    def test_actual_formats_both_palettes_and_utf16(self):
        for scheme in ("dark", "light"):
            doc = QTextDocument('😀<div title="foo > bar">plain</div>')
            doc.documentLayout()
            doc.setModified(False)
            h = HTMLHighlighter(doc, scheme)
            h.rehighlight()
            b = doc.firstBlock()
            self.assertEqual(self.colour(b, 2), EDITOR_COLOR_SCHEMES[scheme]["tag"])
            self.assertEqual(self.colour(b, 7), EDITOR_COLOR_SCHEMES[scheme]["attribute"])
            self.assertEqual(self.colour(b, 17), EDITOR_COLOR_SCHEMES[scheme]["value"])
            self.assertIsNone(self.colour(b, 25))
            self.assertFalse(doc.isModified())

    def test_actual_css_and_xml_formats(self):
        for scheme in ("dark", "light"):
            css = QTextDocument('#abc:hover { color: #abc; content: "/* literal"; }')
            h = CSSHighlighter(css, scheme)
            h.rehighlight()
            block = css.firstBlock()
            colours = EDITOR_COLOR_SCHEMES[scheme]
            self.assertEqual(self.colour(block, 0), colours["selector"])
            self.assertEqual(self.colour(block, 13), colours["property"])
            self.assertEqual(self.colour(block, 20), colours["number"])
            self.assertEqual(self.colour(block, 36), colours["value"])
            xml = QTextDocument('<root title="a>b"><![CDATA[<fake>]]></root>')
            x = XMLHighlighter(xml, scheme)
            x.rehighlight()
            block = xml.firstBlock()
            self.assertEqual(self.colour(block, 6), colours["attribute"])
            self.assertEqual(self.colour(block, 14), colours["value"])
            self.assertEqual(self.colour(block, 29), colours["value"])

    def test_incremental_rehighlight_propagates_embedded_comment(self):
        doc = QTextDocument('<style>\na { /*\n width: 7px;\n }\n</style><p>hi</p>')
        doc.documentLayout()
        h = HTMLHighlighter(doc)
        h.rehighlight()
        b = doc.findBlockByNumber(2)
        self.assertEqual(self.colour(b, 1), EDITOR_COLOR_SCHEMES["dark"]["comment"])
        cursor = QTextCursor(doc.findBlockByNumber(1))
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
        cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, 2)
        cursor.removeSelectedText()
        self.app.processEvents()
        self.assertEqual(self.colour(b, 1), EDITOR_COLOR_SCHEMES["dark"]["property"])

    def test_actual_matching_tag_selections_with_utf16_and_comments(self):
        editor = CodeEditor()
        editor.load_text('😀<div title=">">\n<!-- </div> -->\n<div>inner</div>\n</div>')
        self.app.processEvents()
        c = editor.textCursor()
        c.setPosition(3)
        editor.setTextCursor(c)
        self.assertEqual([s.cursor.selectedText() for s in editor._matching_tag_selections()],
                         ['<div title=">">', '</div>'])
        c.setPosition(editor.document().findBlockByNumber(1).position()+7)
        editor.setTextCursor(c)
        self.assertEqual(editor._matching_tag_selections(), [])

    def test_switch_languages_does_not_reuse_markup_state(self):
        editor = CodeEditor()
        editor.load_text('<!--\na:hover { color: #abc; }')
        self.app.processEvents()
        editor.set_source_language("css")
        self.app.processEvents()
        b = editor.document().findBlockByNumber(1)
        # Fresh CSS document starts with a malformed head; the selector must
        # not inherit HTML comment state.
        self.assertNotEqual(self.colour(b, 0), EDITOR_COLOR_SCHEMES["dark"]["comment"])


if __name__ == "__main__":
    unittest.main()
