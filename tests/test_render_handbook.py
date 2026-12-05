import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RENDERER = Path(__file__).resolve().parents[1] / "scripts" / "render_handbook.py"


def step(step_id, **extra):
    return {"id": step_id, "title": step_id.title(), "summary": "s", "sources": [{"path": "app.py", "line": 1}], **extra}


def book(**overrides):
    data = {
        "title": "T",
        "summary": "S",
        "flows": [
            {"id": "f1", "title": "Flow one", "summary": "s", "group": "Entry points", "steps": [step("a"), step("b")]},
            {"id": "f2", "title": "Flow two", "summary": "s", "steps": [step("c")]},
        ],
        "elements": [{"id": "e1", "title": "E1", "summary": "s", "sources": [{"path": "app.py", "line": 1}]}],
        "coverage": {"summary": "c"},
    }
    data.update(overrides)
    return data


class RenderHandbook(unittest.TestCase):
    def render(self, data):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / "app.py").write_text("x\ny\n")
            (root / "book.json").write_text(json.dumps(data))
            result = subprocess.run(
                [sys.executable, "-I", str(RENDERER), str(root / "book.json"), "--repo-root", str(root)],
                capture_output=True, text=True,
            )
            out = root / "codebase-handbook" / "index.html"
            return result, out.read_text() if out.exists() else ""

    def test_existing_format_still_renders(self):
        data = book()
        del data["flows"][0]["group"]
        data["coverage"]["revision"] = "example-commit"
        result, html = self.render(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("class=\"confidence", html)
        self.assertNotIn("Continues in", html)
        self.assertNotIn("<h3>Examples</h3>", html)
        self.assertIn("<p>Source revision <code>example-commit</code></p>", html)

    def test_step_examples_render_values_and_provenance(self):
        data = book()
        data["flows"][0]["steps"][0]["examples"] = [
            {
                "title": "Accept a fixture payload",
                "kind": "fixture",
                "details": {"Input": {"showId": "show-42"}, "Output": {"status": 202}},
                "sources": [{"path": "app.py", "line": 2}],
            },
            {"title": "Reject <empty>", "details": {"Output": "400"}},
        ]
        result, html = self.render(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('<h3>Examples</h3><details class="step-example" open>', html)
        self.assertIn('From a test or fixture', html)
        self.assertIn('&quot;showId&quot;: &quot;show-42&quot;', html)
        self.assertIn('&quot;status&quot;: 202', html)
        self.assertIn('href="../app.py#L2"', html)
        self.assertIn('<details class="step-example"><summary>Reject &lt;empty&gt;', html)
        self.assertIn('Illustrative', html)

    def test_step_examples_reject_unsupported_provenance(self):
        for kind, message in (("fixture", "must cite"), ("live", "Example kind")):
            with self.subTest(kind=kind):
                data = book()
                data["flows"][0]["steps"][0]["examples"] = [
                    {"title": "Start", "kind": kind, "details": {"Input": "show-42"}},
                ]
                result, _ = self.render(data)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)

    def test_group_becomes_sidebar_and_overview_heading(self):
        result, html = self.render(book())
        self.assertEqual(result.returncode, 0, result.stderr)
        sidebar, overview = html.split('<article id="overview"', 1)
        self.assertIn('<details class="nav-group" open><summary>Entry points</summary>', sidebar)
        self.assertLess(sidebar.index('href="#flow-f2"'), sidebar.index("<summary>Entry points</summary>"))
        self.assertLess(overview.index('href="#flow-f2"'), overview.index("<h3>Entry points</h3>"))

    def test_sidebar_switches_between_flows_and_elements_with_step_links(self):
        data = book()
        data["flows"][0]["steps"][1]["uses"] = [{"element": "e1", "detail": "Read it."}]
        result, html = self.render(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        sidebar = html.split('</aside>', 1)[0]
        self.assertIn('data-mode="flow" aria-controls="navigation-flow" aria-pressed="true"', sidebar)
        self.assertIn('data-mode="element" aria-controls="navigation-element" aria-pressed="false"', sidebar)
        self.assertIn('data-sidebar-page="flow-f1" hidden><details open><summary>Elements in this flow</summary>', sidebar)
        self.assertIn('data-sidebar-page="element-e1" hidden><details open><summary>Used in product flows</summary>', sidebar)
        self.assertIn('href="#flow-f1.b">Flow one · B</a>', sidebar)

    def test_diagram_keeps_sequence_branches_and_cross_flow_handoffs(self):
        data = book()
        data["flows"][0]["steps"][0]["next"] = [{"to": "b", "label": "Show found"}]
        data["flows"][0]["steps"][1]["next"] = [{"to": "a", "label": "Try again"}]
        data["flows"][0]["steps"][1]["continues"] = [{"flow": "f2", "step": "c", "label": "Callback"}]
        result, html = self.render(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        diagram = html.split('<aside class="flow-diagram">', 1)[1].split('</aside>', 1)[0]
        self.assertIn('<details open><summary>Flow diagram</summary>', diagram)
        self.assertIn('class="map-edge">Show found', diagram)
        self.assertIn('class="branch" href="#flow-f1.a">Try again → A', diagram)
        self.assertIn('class="branch" href="#flow-f2.c">Callback → Flow two · C', diagram)

    def test_multiple_source_revisions(self):
        data = book(coverage={"summary": "c", "revision": {"web": "abc123", "api": "def456"}})
        result, html = self.render(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("<dt>web</dt><dd><code>abc123</code></dd>", html)
        self.assertIn("<dt>api</dt><dd><code>def456</code></dd>", html)

    def test_invalid_source_revision_map_is_rejected(self):
        data = book(coverage={"summary": "c", "revision": {"web": ["abc123"]}})
        result, _ = self.render(data)
        self.assertEqual(result.returncode, 1)
        self.assertIn("coverage.revision", result.stderr)

    def test_confidence_badge(self):
        data = book()
        data["flows"][0]["steps"][0]["confidence"] = "inferred"
        _, html = self.render(data)
        self.assertIn('<span class="confidence inferred">inferred</span>', html)

    def test_invalid_confidence_is_rejected(self):
        data = book()
        data["flows"][0]["steps"][0]["confidence"] = "sure"
        result, _ = self.render(data)
        self.assertEqual(result.returncode, 1)
        self.assertIn("confidence", result.stderr)

    def test_continues_links_to_step_in_other_flow(self):
        data = book()
        data["flows"][0]["steps"][1]["continues"] = [{"flow": "f2", "step": "c", "label": "worker webhook"}]
        _, html = self.render(data)
        self.assertIn('href="#flow-f2.c"', html)
        self.assertIn("worker webhook", html)

    def test_continues_to_missing_step_is_rejected(self):
        data = book()
        data["flows"][0]["steps"][1]["continues"] = [{"flow": "f2", "step": "nope"}]
        result, _ = self.render(data)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not found", result.stderr)

    def test_elements_sharing_a_source_location_warn(self):
        data = book()
        data["elements"].append({"id": "e2", "title": "E2", "summary": "s", "sources": [{"path": "app.py", "line": 1}]})
        result, _ = self.render(data)
        self.assertEqual(result.returncode, 0)
        self.assertIn("'e1' and 'e2'", result.stderr)


if __name__ == "__main__":
    unittest.main()
