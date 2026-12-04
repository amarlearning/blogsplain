import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("blog_visual_render", ROOT / "scripts" / "render.py")
renderer = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(renderer)


def source(section="Results", evidence="The result is directly stated", **extra):
    return {"section": section, "evidence": evidence, **extra}


def minimal_post():
    return {
        "schema_version": "1",
        "post": {"title": "Example", "company": "Example Co", "url": "https://example.test/post"},
        "hook": "A short explanation.",
        "tldr": ["A concise point."],
        "layers": ["Service"],
        "components": [{
            "id": "service", "label": "Service", "kind": "service", "layer": 0,
            "detail": "The only component.", "source": source(),
        }],
        "stages": [{
            "id": "context", "kind": "context", "title": "Context", "narrative": "The story begins here.",
            "show": ["service"], "focus": ["service"], "edges": [], "source": source(),
        }, {
            "id": "breaking", "kind": "breaking_point", "title": "Problem", "narrative": "A problem appears.",
            "show": ["service"], "focus": ["service"], "edges": [], "source": source(),
        }, {
            "id": "after", "kind": "after", "title": "Outcome", "narrative": "The result arrives.",
            "show": ["service"], "focus": ["service"], "edges": [], "source": source(),
        }],
    }


def comparison_post():
    return {
        "schema_version": "1",
        "visual_type": "comparison",
        "post": {"title": "Limiter choices", "company": "Example Co", "url": "https://example.test/post"},
        "hook": "Different limiters solve different problems.",
        "tldr": ["Choose the limiter that matches the failure mode."],
        "visual": {
            "title": "Four complementary strategies",
            "summary": "Each strategy protects a different kind of capacity.",
            "items": [{
                "label": "Request rate", "description": "Caps requests per second.",
                "best_for": "Misbehaving clients", "source": source(),
            }, {
                "label": "Concurrency", "description": "Caps work in progress.",
                "best_for": "Expensive endpoints", "source": source(),
            }],
        },
    }


def bitfield_post(total_bits=64):
    return {
        "schema_version": "1",
        "visual_type": "bitfield",
        "post": {"title": "Sortable ID", "company": "Example Co", "url": "https://example.test/post"},
        "hook": "One integer carries time, placement, and sequence.",
        "tldr": ["The high bits preserve time ordering."],
        "visual": {
            "title": "A packed identifier", "summary": "Each bit range has one job.", "total_bits": total_bits,
            "segments": [{"label": "Time", "bits": 41, "description": "Milliseconds since epoch.", "source": source()},
                         {"label": "Shard", "bits": 13, "description": "Logical placement.", "source": source()},
                         {"label": "Sequence", "bits": 10, "description": "Per-millisecond counter.", "source": source()}],
        },
    }


def error_messages(post):
    return "\n".join(message for level, message in renderer.validate(post) if level == "error")


class RenderTests(unittest.TestCase):
    def test_comparison_visual_does_not_require_architecture_stages(self):
        self.assertEqual(error_messages(comparison_post()), "")

    def test_bitfield_segments_must_fill_declared_width(self):
        self.assertIn("total_bits", error_messages(bitfield_post(total_bits=63)))

    def test_render_routes_comparison_visual_to_sourced_cards(self):
        html = renderer.render(comparison_post(), renderer.TEMPLATE.read_text(encoding="utf-8"))

        self.assertIn('class="comparison-grid"', html)
        self.assertIn("comparisonHtml", html)
        self.assertIn("esc(item.best_for)", html)

    def test_render_routes_bitfield_visual_to_proportional_segments(self):
        html = renderer.render(bitfield_post(), renderer.TEMPLATE.read_text(encoding="utf-8"))

        self.assertIn('class="bitfield-track"', html)
        self.assertIn("bitfieldHtml", html)
        self.assertIn("--bits:${Number(segment.bits)}", html)

    def test_source_anchor_must_start_with_hash(self):
        post = minimal_post()
        post["stages"][0]["source"]["anchor"] = "results"

        self.assertIn("source.anchor", error_messages(post))

    def test_render_uses_source_anchor_and_renders_outcome_scorecard(self):
        post = minimal_post()
        post["stages"][0]["source"]["anchor"] = "#results"
        post["outcomes"] = {
            "title": "Impact at a glance",
            "summary": "The change reduced the work.",
            "items": [{
                "label": "Latency", "before": "100ms", "after": "10ms", "trend": "improved",
                "source": source(anchor="#results"),
            }],
        }

        html = renderer.render(post, renderer.TEMPLATE.read_text(encoding="utf-8"))

        self.assertIn('"anchor": "#results"', html)
        self.assertIn('const sourceHref = (s, post) => `${s.url || post.post.url}${s.anchor || ""}`;', html)
        self.assertIn('class="outcome-card ${esc(item.trend || "neutral")}', html)
        self.assertIn("Impact at a glance", html)

    def test_highlight_must_appear_in_title(self):
        post = minimal_post()
        post["post"]["highlight"] = "Missing"
        self.assertIn("post.highlight", error_messages(post))

    def test_comparison_metric_needs_value_and_label(self):
        post = comparison_post()
        post["visual"]["items"][0]["metric"] = {"value": "12,000"}
        self.assertIn("metric.label", error_messages(post))

    def test_fan_in_requires_three_labels_and_a_source(self):
        post = minimal_post()
        post["stages"][0]["mechanism"] = {"type": "fan_in", "title": "Coalesce"}

        self.assertIn("mechanism.input", error_messages(post))

    def test_render_includes_escaped_fan_in_card(self):
        post = minimal_post()
        post["stages"][0]["mechanism"] = {
            "type": "fan_in",
            "title": "Many reads become one query",
            "input": "<same row>",
            "process": "One worker task",
            "output": "One query; shared result",
            "source": source(anchor="#coalescing"),
        }

        html = renderer.render(post, renderer.TEMPLATE.read_text(encoding="utf-8"))

        self.assertIn('class="mechanism fan-in"', html)
        self.assertIn("esc(m.input)", html)

    def test_template_has_non_hover_detail_controls_and_reduced_motion(self):
        html = renderer.render(minimal_post(), renderer.TEMPLATE.read_text(encoding="utf-8"))

        self.assertIn('class="stage-nav"', html)
        self.assertIn('tabindex="0"', html)
        self.assertIn("keydown", html)
        self.assertIn("prefers-reduced-motion: reduce", html)
        self.assertIn('button.setAttribute("aria-current", "step")', html)
        self.assertIn('prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"', html)


if __name__ == "__main__":
    unittest.main()
