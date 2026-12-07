import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("blog_visual_render", ROOT / "scripts" / "render.py")
renderer = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(renderer)

TEMPLATE = "<title>{{TITLE}}</title><script>/*__FIGURES__*/</script><script>const POST = /*__POST_JSON__*/null;</script>"


class RenderTests(unittest.TestCase):
    def test_render_inlines_payload_and_figures(self):
        post = {"post": {"title": "T"}, "hook": "</script>x"}
        html = renderer.render(post, TEMPLATE, "const FIGURES = {};")
        self.assertIn("const FIGURES = {};", html)
        self.assertIn("\\u003c/script>x", html)
        self.assertNotIn("</script>x", html)

    def payload(self, html):
        return html.split("const POST = ", 1)[1].rsplit(";</script>", 1)[0]

    def test_payload_escapes_every_lt_and_line_separators(self):
        post = {"post": {"title": "T"}, "hook": "old pages: <!--<script> \u2028 \u2029 <b>"}
        payload = self.payload(renderer.render(post, TEMPLATE, ""))
        self.assertNotIn("<", payload)
        self.assertNotIn("\u2028", payload)
        self.assertNotIn("\u2029", payload)
        self.assertEqual(json.loads(payload), post)

    def test_placeholders_are_substituted_in_one_pass(self):
        post = {"post": {"title": 'Reads"+(document.title=9999)+"/*__FIGURES__*/'},
                "hook": "{{TITLE}} and /*__POST_JSON__*/null and /*__FIGURES__*/"}
        html = renderer.render(post, TEMPLATE, "const FIGURES = {};")
        self.assertEqual(json.loads(self.payload(html)), post)
        self.assertIn("<script>const FIGURES = {};</script>", html)
        self.assertIn('<title>Reads"+(document.title=9999)+"/*__FIGURES__*/</title>', html)

    def test_render_title_is_escaped(self):
        html = renderer.render({"post": {"title": "A<B & C"}}, TEMPLATE, "")
        self.assertIn("A&lt;B &amp; C", html)

    def test_render_rejects_script_close_in_figures(self):
        with self.assertRaises(ValueError):
            renderer.render({"post": {"title": "T"}}, TEMPLATE, "x = '</script>'")

    def test_load_figures_js_puts_registry_first(self):
        js = renderer.load_figures_js()
        self.assertTrue(js.startswith("const FIGURES = {};"))

    def test_cli_rejects_v1(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.json"
            p.write_text(json.dumps({"schema_version": "1"}))
            self.assertEqual(renderer.main([str(p), "--check"]), 1)


if __name__ == "__main__":
    unittest.main()


# The page uses gofunc.xyz's palette and nothing else: white, neutral greys, one blue with its darker
# pressed shades, the pale blue tint and its border, and the lavender highlight. Shadows may use the navy tint.
BRAND = {"2563eb", "1d4ed8", "1e51c1", "eaf3ff", "bed5f7", "b3c8f8"}
SHADOW = {(23, 33, 58)}


class PaletteTests(unittest.TestCase):
    def test_only_the_reference_palette(self):
        import re
        stray = []
        for f in [ROOT / "assets/template.html", *sorted((ROOT / "assets/figures").glob("*.js"))]:
            text = f.read_text(encoding="utf-8")
            for h in re.findall(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", text):
                h = h.lower()
                full = "".join(c * 2 for c in h) if len(h) == 3 else h
                r, g, b = (int(full[i:i + 2], 16) for i in (0, 2, 4))
                if not (r == g == b or full in BRAND):
                    stray.append(f"{f.name}: #{h}")
            for r, g, b in re.findall(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", text):
                rgb = (int(r), int(g), int(b))
                if not (rgb[0] == rgb[1] == rgb[2] or rgb == (37, 99, 235) or rgb in SHADOW):
                    stray.append(f"{f.name}: rgb{rgb}")
        self.assertEqual(stray, [])
