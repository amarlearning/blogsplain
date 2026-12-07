import copy
import unittest

from scripts import validate as v

KINDS = ["context", "problem", "mechanism", "change", "result"]


def lesson_post():
    src = {"section": "S", "evidence": "e"}
    steps = []
    for i, k in enumerate(KINDS):
        steps.append({
            "id": f"s{i}", "kind": k, "takeaway": f"Takeaway {i}", "explain": "Short.",
            "link": None if i == 0 else "so",
            "figure": {"type": "table", "columns": ["A", "B"],
                       "rows": [{"cells": ["x", f"y{i}"], "source": src}]},
        })
    return {
        "schema_version": "2",
        "post": {"title": "A Title", "company": "Co", "url": "https://x.io"},
        "hook": "A hook.", "question": "Why?",
        "terms": [{"term": "t1", "plain": "p", "source": src}, {"term": "t2", "plain": "p", "source": src}],
        "steps": steps,
    }


SRC = {"section": "S", "evidence": "e"}


def issues(post, level=None):
    return [m for lv, m in v.validate(post) if level in (None, lv)]


class ValidateTests(unittest.TestCase):
    def setUp(self):
        self._saved = dict(v.FIGURE_CHECKS)

    def tearDown(self):
        v.FIGURE_CHECKS.clear()
        v.FIGURE_CHECKS.update(self._saved)

    def has(self, post, text, level=None):
        return any(text in m for m in issues(post, level))

    def test_minimal_lesson_is_valid(self):
        self.assertEqual(issues(lesson_post(), "error"), [])

    def test_v1_is_rejected(self):
        p = lesson_post(); p["schema_version"] = "1"
        self.assertIn("schema_version 1 is no longer supported; see references/schema.md for v2", issues(p, "error"))

    def test_step_count_limits(self):
        p = lesson_post(); p["steps"] = p["steps"][:4]
        self.assertTrue(self.has(p, "need 5–14 steps", "error"))
        p = lesson_post(); p["steps"] = [copy.deepcopy(p["steps"][i % 5]) for i in range(15)]
        self.assertTrue(self.has(p, "need 5–14 steps", "error"))

    def test_terms_limits(self):
        p = lesson_post(); p["terms"] = p["terms"][:1]
        self.assertTrue(self.has(p, "terms needs 2–6", "warn"))
        p = lesson_post(); p["terms"] = p["terms"] * 4
        self.assertTrue(self.has(p, "terms needs 2–6", "error"))

    def test_takeaway_and_explain_length_warn(self):
        p = lesson_post()
        p["steps"][0]["takeaway"] = "x" * 111
        p["steps"][1]["explain"] = " ".join(["w"] * 81)
        w = issues(p, "warn")
        self.assertTrue(any("takeaway" in m for m in w))
        self.assertTrue(any("explain" in m for m in w))

    def test_unknown_figure_type_errors(self):
        p = lesson_post(); p["steps"][2]["figure"] = {"type": "pie"}
        self.assertTrue(any("s2" in m and "pie" in m for m in issues(p, "error")))

    def test_missing_link_warns_after_first_step(self):
        p = lesson_post(); p["steps"][1]["link"] = None
        w = [m for m in issues(p, "warn") if "link" in m]
        self.assertTrue(any("s1" in m for m in w))
        self.assertFalse(any("s0" in m for m in w))

    def test_question_required(self):
        p = lesson_post(); del p["question"]
        self.assertTrue(self.has(p, "question is required", "error"))

    def test_repeated_identical_figure_warns(self):
        p = lesson_post(); p["steps"][1]["figure"] = copy.deepcopy(p["steps"][0]["figure"])
        self.assertTrue(self.has(p, "same figure", "warn"))

    def test_scoreboard_must_be_bars(self):
        p = lesson_post(); p["scoreboard"] = {"type": "table"}
        self.assertTrue(self.has(p, "scoreboard", "error"))

    def with_fig(self, fig, system=True):
        p = lesson_post(); p["steps"][2]["figure"] = fig
        if system:
            p["system"] = {"layers": ["edge", "core"], "components": [
                {"id": "api", "label": "API", "kind": "service", "layer": 1, "source": SRC},
                {"id": "db", "label": "DB", "kind": "database", "layer": 1, "source": SRC}]}
        return p

    def test_architecture_requires_system_ids(self):
        p = self.with_fig({"type": "architecture", "show": ["api", "ghost"]})
        self.assertTrue(self.has(p, "'ghost' is not in system.components", "error"))
        p = self.with_fig({"type": "architecture", "show": ["api"]}, system=False)
        self.assertTrue(self.has(p, "architecture figures need post.system", "error"))

    def test_busy_architecture_figure_warns(self):
        ids = [f"c{i}" for i in range(10)]
        system = {"layers": ["L"], "components": [{"id": i, "label": i, "layer": 0, "kind": "service"} for i in ids]}
        p = self.with_fig({"type": "architecture", "show": ids, "edges": [{"from": "c0", "to": "c1"}] * 13})
        p["system"] = system
        self.assertTrue(self.has(p, "shows 10 components (limit 9)", "warn"))
        self.assertTrue(self.has(p, "has 13 edges (limit 12)", "warn"))

    def test_architecture_edges_must_be_shown(self):
        p = self.with_fig({"type": "architecture", "show": ["api", "db"],
                           "edges": [{"from": "api", "to": "db", "source": SRC}]})
        self.assertEqual(issues(p, "error"), [])
        p["steps"][2]["figure"]["show"] = ["api"]
        self.assertTrue(self.has(p, "'db' is not in show", "error"))

    def test_unshown_component_is_error_and_null_items_do_not_crash(self):
        p = self.with_fig({"type": "architecture", "show": ["api"]})
        self.assertTrue(self.has(p, "'db' is never shown", "error"))
        p = self.with_fig({"type": "architecture", "show": ["api"], "edges": [None]})
        p["steps"].append(None); p["terms"].append(None)
        self.assertTrue(self.has(p, "must be an object", "error"))

    def test_sequence_actor_and_message_limits(self):
        def seq(n_actors, msgs):
            return self.with_fig({"type": "sequence", "source": SRC,
                                  "actors": [{"id": f"a{i}", "label": "A"} for i in range(n_actors)], "messages": msgs}, system=False)
        m = {"from": "a0", "to": "a1", "label": "hi", "kind": "call"}
        self.assertEqual(issues(seq(2, [m, m]), "error"), [])
        self.assertTrue(self.has(seq(1, [m, m]), "actors needs 2–5", "error"))
        self.assertTrue(self.has(seq(6, [m, m]), "actors needs 2–5", "error"))
        self.assertTrue(self.has(seq(2, [m] * 13), "messages needs 2–12", "error"))
        self.assertTrue(self.has(seq(2, [m, dict(m, to="zz")]), "'zz' is not a declared actor", "error"))
        self.assertTrue(self.has(seq(2, [m, dict(m, kind="shout")]), "kind 'shout'", "error"))
        self.assertEqual(issues(seq(2, [m, dict(m, to="a0", kind="note")]), "error"), [])

    def test_flow_pattern_enum_and_sources(self):
        n = [{"id": "x", "label": "X"}]
        f = {"type": "flow", "pattern": "spread", "sources": n, "targets": n}
        self.assertEqual(issues(self.with_fig(f, system=False), "error"), [])
        self.assertTrue(self.has(self.with_fig(dict(f, pattern="zigzag"), False), "pattern 'zigzag'", "error"))
        self.assertTrue(self.has(self.with_fig(dict(f, sources=[]), False), "sources needs 1–8", "error"))
        self.assertTrue(self.has(self.with_fig(dict(f, pattern="hot", hot="nope"), False), "hot 'nope'", "error"))

    def test_states_limits_and_current(self):
        def st(n, **kw):
            return self.with_fig({"type": "states", "source": SRC,
                                  "states": [{"id": f"s{i}", "label": "S"} for i in range(n)],
                                  "transitions": [{"from": "s0", "to": "s1", "label": "go"}], **kw}, False)
        self.assertEqual(issues(st(2), "error"), [])
        self.assertTrue(self.has(st(7), "states needs 2–6", "error"))
        self.assertTrue(self.has(st(3, current="zz"), "current 'zz'", "error"))
        p = st(3); p["steps"][2]["figure"]["transitions"][0]["to"] = "zz"
        self.assertTrue(self.has(p, "'zz' is not in states", "error"))

    def fig_errors(self, fig):
        return issues(self.with_fig(fig, False), "error")

    def test_layout_sizes_must_add_to_total(self):
        f = lambda *sz, **kw: {"type": "layout", "fields": [dict({"label": "f", "description": "d"}, **({"size": n} if n else {})) for n in sz], **kw}
        self.assertEqual(self.fig_errors(f(41, 13, 10, total=64)), [])
        self.assertTrue(any("sum" in m for m in self.fig_errors(f(41, 13, 9, total=64))))
        self.assertTrue(any("size" in m for m in self.fig_errors(f(41, None, total=64))))
        self.assertEqual(self.fig_errors(f(None, None)), [])

    def test_bars_requires_numbers(self):
        item = {"label": "L", "before": "1 ms", "after": "2 ms", "before_n": 1, "after_n": 2, "unit": "ms", "source": SRC}
        b = lambda **kw: {"type": "bars", "items": [dict(item, **kw)]}
        self.assertEqual(self.fig_errors(b()), [])
        it = dict(item); del it["after_n"]
        self.assertTrue(any("after_n" in m for m in self.fig_errors({"type": "bars", "items": [it]})))
        self.assertTrue(any("before_n" in m for m in self.fig_errors(b(before_n="fast"))))
        self.assertTrue(any("before_n" in m for m in self.fig_errors(b(before_n=True))))

    def test_bars_accepts_range_and_zero(self):
        item = {"label": "L", "before": "40-125 ms", "after": "0 ms", "before_n": [40, 125], "after_n": 0, "unit": "ms", "source": SRC}
        self.assertEqual(self.fig_errors({"type": "bars", "items": [item]}), [])
        self.assertTrue(any("before_n" in m for m in self.fig_errors({"type": "bars", "items": [dict(item, before_n=[125, 40])]})))

    def test_bars_rejects_mixed_units(self):
        item = {"label": "L", "before": "1", "after": "2", "before_n": 1, "after_n": 2, "unit": "ms", "source": SRC}
        errs = self.fig_errors({"type": "bars", "items": [item, dict(item, unit="s")]})
        self.assertTrue(any("one unit" in m for m in errs))

    def test_scoreboard_is_checked_as_bars(self):
        p = lesson_post(); p["scoreboard"] = {"type": "bars", "items": []}
        self.assertTrue(self.has(p, "items needs 1–6", "error"))

    def test_table_row_width_matches_columns(self):
        row = lambda n: {"cells": ["x"] * n, "source": SRC}
        t = lambda n: {"type": "table", "columns": ["A", "B", "C"], "rows": [row(n)]}
        self.assertEqual(self.fig_errors(t(3)), [])
        self.assertTrue(any("cells" in m for m in self.fig_errors(t(2))))

    def test_table_figure_source_makes_row_sources_optional(self):
        t = lambda **kw: {"type": "table", "columns": ["A", "B"], "rows": [{"cells": ["x", "y"]}], **kw}
        self.assertTrue(any("source" in m for m in self.fig_errors(t())))
        self.assertEqual(self.fig_errors(t(source=SRC)), [])

    def test_paraphrase_must_be_boolean(self):
        t = lambda src: {"type": "table", "columns": ["A", "B"], "rows": [{"cells": ["x", "y"], "source": src}]}
        self.assertEqual(self.fig_errors(t(dict(SRC, paraphrase=True))), [])
        self.assertTrue(any("paraphrase" in m for m in self.fig_errors(t(dict(SRC, paraphrase="yes")))))

    def test_timeline_limits(self):
        ev = {"when": "2024", "label": "L", "source": SRC}
        t = lambda n, e=ev: {"type": "timeline", "events": [e] * n}
        self.assertEqual(self.fig_errors(t(2)), [])
        self.assertTrue(any("events needs 2–8" in m for m in self.fig_errors(t(1))))
        self.assertTrue(any("events needs 2–8" in m for m in self.fig_errors(t(9))))
        self.assertTrue(any("when" in m for m in self.fig_errors(t(2, {"label": "L", "source": SRC}))))

    def test_label_length_limits_warn(self):
        long = lambda n: "x" * n
        flow = lambda **kw: {"type": "flow", "pattern": "spread", "sources": [{"id": "a", "label": "A"}],
                             "targets": [{"id": "b", "label": "B"}], **kw}
        bar = {"label": "L", "before": "1", "after": "2", "unit": "ms", "before_n": 1, "after_n": 2, "source": SRC}
        seq = {"type": "sequence", "actors": [{"id": "a0", "label": "A"}, {"id": "a1", "label": "B"}],
               "messages": [{"from": "a0", "to": "a1", "label": "hi", "kind": "call"}] * 2}
        st = {"type": "states", "states": [{"id": "s0", "label": "A"}, {"id": "s1", "label": "B"}], "transitions": []}
        fld = {"label": "F", "description": "d"}
        tl = {"when": "2024", "label": "L", "source": SRC}
        cases = [
            ("actor", lambda n: dict(seq, actors=[{"id": "a0", "label": long(n)}, seq["actors"][1]]), 18),
            ("state", lambda n: dict(st, states=[{"id": "s0", "label": long(n)}, st["states"][1]]), 28),
            ("unit", lambda n: {"type": "bars", "items": [dict(bar, unit=long(n))]}, 12),
            ("source", lambda n: flow(sources=[{"id": "a", "label": long(n)}]), 18),
            ("target", lambda n: flow(targets=[{"id": "b", "label": long(n)}]), 18),
            ("via", lambda n: flow(via={"id": "v", "label": long(n)}), 18),
            ("field", lambda n: {"type": "layout", "fields": [dict(fld, label=long(n))]}, 24),
            ("when", lambda n: {"type": "timeline", "events": [dict(tl, when=long(n))] * 2}, 20),
        ]
        for name, make, limit in cases:
            with self.subTest(name):
                self.assertFalse(self.has(self.with_fig(make(limit), system=False), f"(limit {limit})", "warn"))
                self.assertTrue(self.has(self.with_fig(make(limit + 1), system=False), f"(limit {limit})", "warn"))

    def test_custom_svg_rejects_active_content(self):
        c = lambda svg: self.with_fig({"type": "custom", "svg": svg}, False)
        for bad in ('<svg><SCRIPT>x</SCRIPT></svg>', '<svg><rect onload="x"/></svg>', '<svg><a href="javascript:x"/></svg>',
                    '<svg><image xlink:href="https://x"/></svg>', '<svg><foreignObject/></svg>',
                    '<svg/onload=alert(1)>', '<svg><rect x="1"onload=alert(1)/></svg>',
                    '<svg><a href="jav&#x61;script:x"/></svg>', '<svg><rect fill="jav&#97;script:x"/></svg>',
                    '<svg><set attributeName="href" to="javascript:x"/></svg>', '<svg><iframe src="data:text/html,x"/></svg>',
                    '<svg><a href="//evil.com/x"/></svg>', '<svg><style>@import "x";</style></svg>',
                    '<svg><rect fill="url(#a)"/></svg>', '<svg><rect fill="&#117;rl(x)"/></svg>',
                    '<svg><rect style="width:expression(x)"/></svg>', '<rect/>', '<svg><rect>', '<!DOCTYPE svg [<!ENTITY a "b">]><svg/>',
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><!--> <img/src="x"/onerror=document.title=7331> --><rect width="5" height="5"/></svg>',
                    '<svg><![CDATA[<img/src="x"/onerror=document.title=7331>]]><rect/></svg>',
                    '<?xml-stylesheet href="x"?><svg><rect/></svg>', '<svg><?x > <img/src="x"/onerror=document.title=7331> ?><rect/></svg>'):
            self.assertTrue(issues(c(bad), "error"), bad)
        ok = c('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50" role="img" aria-label="x"><title>t</title>'
               '<g transform="translate(1,2)" class="a"><rect x="1" y="1" width="9" height="9" rx="2" fill="#fff" stroke="#000" stroke-width="2"/>'
               '<circle cx="5" cy="5" r="3" opacity=".5"/><path d="M0 0L5 5" stroke-dasharray="2 2"/>'
               '<text x="1" y="2" font-size="9" text-anchor="middle">Hi <tspan font-weight="700">there</tspan></text></g></svg>')
        self.assertEqual(issues(ok, "error"), [])
        self.assertTrue(self.has(ok, "custom figure used", "warn"))

        self.assertTrue(self.has(c('<svg><!-- note --><rect/></svg>'), "comments", "error"))

    def test_figure_caption_note_and_illustrative(self):
        t = lambda **kw: self.with_fig({"type": "table", "columns": ["A", "B"], "rows": [{"cells": ["x", "y"], "source": SRC}], **kw}, False)
        self.assertEqual(issues(t(caption_note="x" * 80, illustrative=True)), [])
        self.assertTrue(self.has(t(caption_note="x" * 81), "caption_note is 81 chars", "warn"))
        self.assertTrue(self.has(t(caption_note=5), "caption_note must be a string", "error"))
        self.assertTrue(self.has(t(illustrative="false"), "illustrative must be true or false", "error"))
        p = lesson_post(); p["steps"][1].update(caption_note="x" * 81, illustrative="yes")
        self.assertTrue(self.has(p, "caption_note is 81 chars", "warn"))
        self.assertTrue(self.has(p, "illustrative must be true or false", "error"))

    def test_metrics_are_validated(self):
        def m(metrics):
            p = lesson_post(); p["steps"][1]["metrics"] = metrics
            return issues(p, "error")
        good = {"label": "p99", "value": "15ms", "previous": "40ms", "source": SRC}
        self.assertEqual(m([good, {k: good[k] for k in ("label", "value", "source")}]), [])
        for bad, text in (("abc", "metric must be a list"), ([None], "every metric entry must be an object"),
                          ([dict(good, label="")], "label must be a non-empty string"),
                          ([dict(good, value=15)], "value must be a non-empty string"),
                          ([dict(good, previous=40)], "previous must be a string"),
                          ([dict(good, source=None)], "missing source.section"),
                          ([dict(good, source=dict(SRC, url="ftp://x"))], "source.url must start with http")):
            with self.subTest(text):
                self.assertTrue(any(text in e for e in m(bad)), m(bad))



class EvidenceTests(unittest.TestCase):
    TEXT = "## Why\n\nWe\u2019re going from running **177** Cassandra nodes to just 72 ScyllaDB nodes.\nOther text."

    def post(self, evidence, **extra):
        return {"steps": [{"figure": {"rows": [{"source": {"section": "S", "evidence": evidence, **extra}}]}}]}

    def test_quote_found_despite_quote_marks_markdown_and_case(self):
        self.assertEqual(v.check_evidence(self.post("we're going from running 177 Cassandra nodes"), self.TEXT), [])

    def test_quote_with_a_cut_needs_each_piece_in_order(self):
        self.assertEqual(v.check_evidence(self.post("going from running \u2026 72 ScyllaDB nodes"), self.TEXT), [])
        self.assertTrue(v.check_evidence(self.post("72 ScyllaDB nodes ... going from running"), self.TEXT))

    def test_missing_quote_is_an_error_with_its_path(self):
        issues = v.check_evidence(self.post("going from 180 Cassandra nodes"), self.TEXT)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0][0], "error")
        self.assertIn("steps[0].figure.rows[0].source", issues[0][1])

    def test_paraphrase_is_skipped_and_partial_words_do_not_match(self):
        self.assertEqual(v.check_evidence(self.post("they cut nodes", paraphrase=True), self.TEXT), [])
        self.assertTrue(v.check_evidence(self.post("ing from running"), self.TEXT))


if __name__ == "__main__":
    unittest.main()
