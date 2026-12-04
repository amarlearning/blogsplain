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
        v.FIGURE_CHECKS["table"] = lambda where, fig, post: []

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


if __name__ == "__main__":
    unittest.main()
