"""Turn a handbook's evidence and cross-references into one browsable HTML file."""

import argparse
from collections import defaultdict
from functools import cache
from html import escape
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from string import Template
from tempfile import TemporaryDirectory
from urllib.parse import quote


def anchor(target, text, css=""):
    return f'<a class="{css}" href="{escape(target)}">{escape(text)}</a>'


def index(items, context):
    by_id = {}
    for item in items:
        key = item["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) or key in by_id:
            raise ValueError(f"Invalid or duplicate ID {key!r} in {context}")
        by_id[key] = item
    return by_id


def step_id(flow, step):
    return f"flow-{flow}.{step}"


@cache
def line_count(path):
    with path.open("rb") as source:
        return sum(1 for _ in source)


def source_links(entry, root, destination):
    links = []
    for source in entry.get("sources", []):
        path = PurePosixPath(source["path"])
        if path.is_absolute() or any(part == ".." for part in path.parts):
            raise ValueError(f"Use a repo-relative source path: {path}")
        local = root.joinpath(*path.parts)
        if not local.is_file() or not local.resolve().is_relative_to(root):
            raise ValueError(f"Source file is missing or outside the repo: {path}")
        line, end = source["line"], source.get("end", source["line"])
        if type(line) is not int or type(end) is not int or not 1 <= line <= end <= line_count(local):
            raise ValueError(f"Invalid source line range: {path}:{line}–{end}")
        fragment = f"L{line}" if line == end else f"L{line}-L{end}"
        label = f"{path}:{line}" if line == end else f"{path}:{line}–{end}"
        relative = Path(os.path.relpath(local, destination.parent)).as_posix()
        links.append(anchor(f"{quote(relative)}#{fragment}", label, "source"))
    return f'<div class="sources">{"".join(links)}</div>' if links else ""


CONFIDENCE = ("verified", "inferred", "unknown")


def badge(entry):
    level = entry.get("confidence")
    if level is None:
        return ""
    if level not in CONFIDENCE:
        raise ValueError(f"confidence must be one of {CONFIDENCE}: {level!r} in {entry['id']}")
    return f'<span class="confidence {level}">{level}</span>'


def grouped(entries):
    """Put ungrouped entries first, then groups in first-seen order."""
    buckets = {None: []}
    for key, entry in entries.items():
        buckets.setdefault(entry.get("group") or None, []).append((key, entry))
    return {group: members for group, members in buckets.items() if members}


def render_revision(revision):
    if not revision:
        return ""
    if isinstance(revision, str):
        return f'<p>Source revision <code>{escape(revision)}</code></p>'
    if not isinstance(revision, dict) or any(not isinstance(value, str) for value in revision.values()):
        raise ValueError("coverage.revision must be a string or a map of repo names to revision strings")
    rows = "".join(f'<dt>{escape(repo)}</dt><dd><code>{escape(value)}</code></dd>' for repo, value in revision.items())
    return f'<h2>Source revisions</h2><dl>{rows}</dl>'


def warn_shared_locations(elements):
    """Warn when different elements cite the same first source location: usually one entity recorded twice."""
    seen = {}
    for key, element in elements.items():
        sources = element.get("sources", [])
        if not sources:
            continue
        where = (sources[0]["path"], sources[0]["line"])
        if where in seen:
            print(f"warning: elements {seen[where]!r} and {key!r} both start at {where[0]}:{where[1]}; "
                  "merge them if they are the same entity", file=sys.stderr)
        else:
            seen[where] = key


def render_details(details):
    rows = []
    for label, value in details.items():
        if isinstance(value, str):
            rendered = escape(value)
        else:
            rendered = f'<code>{escape(json.dumps(value, ensure_ascii=False, indent=2))}</code>'
        rows.append(f'<dt>{escape(label)}</dt><dd>{rendered}</dd>')
    return f'<dl>{"".join(rows)}</dl>' if rows else ""


def body(entry, root, destination):
    return (
        f'<p class="summary">{badge(entry)}{escape(entry["summary"])}</p>'
        + render_details(entry.get("details", {}))
        + source_links(entry, root, destination)
    )


def render_examples(step, root, destination):
    cards = []
    for example in step.get("examples", []):
        kind = example.get("kind", "illustrative")
        if kind not in ("fixture", "illustrative"):
            raise ValueError(f"Example kind must be fixture or illustrative in step {step['id']}")
        if kind == "fixture" and not example.get("sources"):
            raise ValueError(f"Fixture example must cite a test or fixture in step {step['id']}")
        details = render_details(example["details"])
        if not details:
            raise ValueError(f"Example must have details in step {step['id']}")
        label = "From a test or fixture" if kind == "fixture" else "Illustrative"
        open_state = "" if cards else " open"
        cards.append(
            f'<details class="step-example"{open_state}><summary>{escape(example["title"])} '
            f'<span class="example-kind">{label}</span></summary>'
            f'{details}{source_links(example, root, destination)}</details>'
        )
    return f'<h3>Examples</h3>{"".join(cards)}' if cards else ""


def continuations(step, flows):
    for edge in step.get("continues", []):
        flow = flows.get(edge["flow"])
        if flow is None or edge["step"] not in {s["id"] for s in flow["steps"]}:
            raise ValueError(f"continues target {edge['flow']}.{edge['step']} not found (from step {step['id']})")
        text = f'{flow["title"]} · {next(s["title"] for s in flow["steps"] if s["id"] == edge["step"])}'
        yield "#" + step_id(edge["flow"], edge["step"]), text, edge.get("label", "")


def render_continues(step, flows):
    links = [f'<li>{anchor(href, text)} <span>{escape(label)}</span></li>' for href, text, label in continuations(step, flows)]
    return f'<h3>Continues in</h3><ul class="uses">{"".join(links)}</ul>' if links else ""


def render_step(flow_id, step, elements, root, destination, flows):
    target = step_id(flow_id, step["id"])
    related = []
    for use in step.get("uses", []):
        element = elements[use["element"]]
        link = anchor(f'#element-{element["id"]}', element["title"])
        related.append(f'<li>{link} <span>{escape(use["detail"])}</span></li>')
    uses = f'<h3>Uses</h3><ul class="uses">{"".join(related)}</ul>' if related else ""
    return (
        f'<section id="{target}" class="step" tabindex="-1">'
        f'<h2>{escape(step["title"])}</h2>{body(step, root, destination)}'
        f'{render_examples(step, root, destination)}{uses}{render_continues(step, flows)}</section>'
    )


def render_map(flow_id, steps, flows):
    if not steps:
        return ""
    nodes = []
    ordered = list(steps)
    for position, (key, step) in enumerate(steps.items()):
        following = ordered[position + 1] if position + 1 < len(ordered) else None
        forward = ""
        branches = []
        for edge in step.get("next", []):
            target = steps[edge["to"]]
            label = edge.get("label", "")
            if target["id"] == following and not forward:
                forward = f'<div class="map-edge">{escape(label)}</div>'
            else:
                text = f'{label} → {target["title"]}' if label else f'→ {target["title"]}'
                branches.append(anchor(f'#{step_id(flow_id, target["id"])}', text, "branch"))
        for href, title, label in continuations(step, flows):
            text = f'{label} → {title}' if label else f'→ {title}'
            branches.append(anchor(href, text, "branch"))
        node = anchor(f"#{step_id(flow_id, key)}", step["title"], "map-node")
        nodes.append(f'<li>{node}{"".join(branches)}{forward}</li>')
    return (
        '<aside class="flow-diagram"><details open><summary>Flow diagram</summary>'
        f'<nav class="flow-map" aria-label="Flow diagram"><ol>{"".join(nodes)}</ol></nav>'
        '</details></aside>'
    )


def render_context(page_id, title, links):
    if not links:
        return ""
    items = "".join(f'<li>{link}</li>' for link in links)
    return (
        f'<section data-sidebar-page="{page_id}" hidden><details open>'
        f'<summary>{title}</summary><ul>{items}</ul></details></section>'
    )


def page(key, heading, content, hidden=True):
    state = " hidden" if hidden else ""
    return f'<article id="{key}" data-page{state}><h1 tabindex="-1">{escape(heading)}</h1>{content}</article>'


def render_handbook(book, root, destination):
    flows = index(book["flows"], "flows")
    elements = index(book["elements"], "elements")
    warn_shared_locations(elements)
    backlinks = defaultdict(list)
    flow_pages = []
    contexts = []
    for flow_id, flow in flows.items():
        steps = index(flow["steps"], f"flow {flow_id}")
        related = {}
        for key, step in steps.items():
            for use in step.get("uses", []):
                element_key = use["element"]
                backlinks[element_key].append((flow, step, key, use["detail"]))
                related.setdefault(element_key, elements[element_key]["title"])
        diagram = render_map(flow_id, steps, flows)
        walkthrough = "".join(render_step(flow_id, step, elements, root, destination, flows) for step in steps.values())
        content = body(flow, root, destination) + f'<div class="flow-layout">{diagram}<div class="flow-steps">{walkthrough}</div></div>'
        flow_pages.append(page(f"flow-{flow_id}", flow["title"], content))
        links = [anchor(f"#element-{key}", title) for key, title in related.items()]
        contexts.append(render_context(f"flow-{flow_id}", "Elements in this flow", links))

    element_pages = []
    for key, element in elements.items():
        uses = []
        links = []
        for flow, step, step_key, detail in backlinks[key]:
            link = anchor(f'#{step_id(flow["id"], step_key)}', f'{flow["title"]} · {step["title"]}')
            uses.append(f'<li>{link}<span>{escape(detail)}</span></li>')
            links.append(link)
        content = body(element, root, destination)
        if uses:
            content += f'<h2>Uses in product flows</h2><ul class="uses">{"".join(uses)}</ul>'
        element_pages.append(page(f"element-{key}", element["title"], content))
        contexts.append(render_context(f"element-{key}", "Used in product flows", links))

    overview = f'<p class="summary">{escape(book["summary"])}</p>'
    navigation = []
    modes = []
    for label, prefix, entries in (("Product flows", "flow", flows), ("Implementation elements", "element", elements)):
        if not entries:
            continue
        panel = f"navigation-{prefix}"
        pressed, hidden = ("false", " hidden") if modes else ("true", "")
        modes.append(f'<button type="button" data-mode="{prefix}" aria-controls="{panel}" aria-pressed="{pressed}">{label}</button>')
        tree = []
        open_group = " open"
        overview += f"<h2>{label}</h2>"
        for group, members in grouped(entries).items():
            heading = f"<h3>{escape(group)}</h3>" if group else ""
            links = "".join(f'<li>{anchor(f"#{prefix}-{key}", entry["title"])}</li>' for key, entry in members)
            listing = f"<ul>{links}</ul>"
            if group:
                listing = f'<details class="nav-group"{open_group}><summary>{escape(group)}</summary>{listing}</details>'
                open_group = ""
            tree.append(listing)
            cards = ""
            for key, entry in members:
                link = anchor(f"#{prefix}-{key}", entry["title"])
                cards += f'<li>{link}<p>{escape(entry["summary"])}</p></li>'
            overview += f'{heading}<ul class="overview-list">{cards}</ul>'
        navigation.append(f'<div id="{panel}" data-mode-panel{hidden}>{"".join(tree)}</div>')

    coverage = book["coverage"]
    status = f'<p class="summary">{escape(coverage["summary"])}</p>'
    status += render_revision(coverage.get("revision"))
    for key, label in (("reviewed", "Reviewed"), ("pending", "Pending"), ("unresolved", "Unresolved")):
        items = "".join(f"<li>{escape(text)}</li>" for text in coverage.get(key, []))
        if items:
            status += f'<h2>{label}</h2><ul class="coverage-list">{items}</ul>'
    pages = page("overview", book["title"], overview, hidden=False)
    pages += "".join(flow_pages + element_pages) + page("coverage", "Coverage", status)
    template = Template((Path(__file__).resolve().parents[1] / "assets" / "handbook.html").read_text(encoding="utf-8"))
    return template.substitute(
        title=escape(book["title"]), modes="".join(modes), navigation="".join(navigation),
        contexts="".join(contexts), pages=pages,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="handbook JSON")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, help="defaults to codebase-handbook/index.html under the repo root")
    args = parser.parse_args()
    root = args.repo_root.resolve()
    destination = (args.output or root / "codebase-handbook" / "index.html").resolve()
    try:
        book = json.loads(args.data.read_text(encoding="utf-8"))
        html = render_handbook(book, root, destination)
    except (KeyError, TypeError, ValueError, AttributeError, OSError) as error:
        parser.exit(1, f"Cannot render handbook: {error}\n")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as scratch:
        temporary = Path(scratch) / destination.name
        temporary.write_text(html, encoding="utf-8")
        temporary.replace(destination)
    print(destination)


if __name__ == "__main__":
    main()
