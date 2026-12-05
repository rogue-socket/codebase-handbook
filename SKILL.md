---
name: codebase-handbook
description: Generate a browsable implementation handbook for an existing codebase. Trace product flows top down and index the domain objects, functions, APIs, tables, and integrations they use bottom up. Use when someone wants to read how a repo or feature works across UI, backend, storage, and external systems.
---

# Codebase Handbook

Generate a handbook that people can browse on their own. Use product actions and implementation elements as page titles. Give the reader a short overview before showing exact inputs, outputs, and source.

## Set the scope

Use the requested repo and scope. Default to the current repo's first-party application code and write to `codebase-handbook/` under its root. Reuse an existing handbook when updating or resuming. Keep edits in the handbook. Record the source revision and whether the source includes local changes. When the scope spans sibling repos (for example a frontend and a backend), run from their common parent with `--repo-root` set to it, prefix every source path with the repo directory (`api/routes.py`, `web/src/form.tsx`), and record one revision per repo in `coverage.revision`. The renderer rejects a source whose real path leaves the root, so do not symlink repos into it. Read the [data format and trace example](references/trace-example.md) from this skill's directory before recording findings.

## Extract in both directions

1. **Inventory the repo.** Start with app boundaries, routes and screens, domain models, schemas and migrations, jobs, and integration clients. Name product flows using the UI or repo's terminology. Find the actual bindings from UI actions, routes, schedules, events, and callbacks to the code that runs.
2. **Trace each product flow top down.** Start at its entry point and follow the source in execution order. At each call site, map actual argument expressions into parameters and follow returned values and errors. Follow branches that change what runs, what gets stored, or what the caller receives. A queued job, callback, or later read can continue a flow across a request boundary. Verify the connection using the job type, event name, persisted key, or other binding in the code.
3. **Trace elements bottom up.** Find definitions and uses of domain objects, APIs, tables, integrations, and functions. Follow imports, aliases, receiver types, and registration when resolving a use. For domain objects, link the representations used at the UI, API, storage, and provider boundaries wherever the code connects them. Check references beyond the flows already traced, including other writers of the same field. Keep distinct call sites when they bind different values or run under different conditions.
4. **Connect the findings.** Use the same source-backed step in both directions. A flow step links to the elements it uses, and each element links back to that step with the nature of the use, such as read, update, or send. Record contracts for in-scope functions and methods. Group short contracts by module and give frequently used or complex elements their own pages where it helps navigation.

## Split large scopes

When the scope is more than one agent can trace and check, such as several flows spanning thousands of lines, split it by flow group. Each part writes `codebase-handbook/fragments/<area>.json` in the data format, and one merge pass writes `.handbook.json`, because the renderer reads a single file.

- **One element per entity.** Parts that run in parallel will otherwise name the same table or endpoint differently and each get a partial page, which breaks the backlinks. Fix the ID scheme before starting, for example `table-<name>`, `api-<method>-<path-slug>`, `ext-<system>`, and prefix everything else with the part's short name. Before creating an element, check whether the ID or the same source location already exists.
- **Merge by ID.** Union elements with the same ID, concatenating details and sources. Flow IDs must stay unique. The renderer prints a warning when two elements start at the same source location. Treat each warning as a likely duplicate and merge or distinguish the two.
- **Stop at part boundaries.** Where a flow runs into another part's area, record the call site and the argument bindings on the step, then link it to the other part's step with `continues` (see the data format). If the other part is not written yet, leave the link out and list it in `coverage.pending`.
- **One renderer run.** Parts do not render. The merging agent renders once and fixes whatever the renderer rejects.

## Explain what happens at each step

Include details that apply to the step. Put fine detail in the linked element or contract so the flow is easy to read.

- **UI, API, and code.** Give the action, HTTP method and route or entry symbol, payload fields and their origins, actual call arguments, and outputs and their destinations. A function contract describes its purpose, explicit inputs, instance state or injected dependencies it uses, assumptions and guards, outputs, guarantees, side effects, and failure behavior. Show where a caller supplies or validates a requirement when that affects the path.
- **Persistence and read APIs.** Identify reads, writes, table and column names, row keys, relationships, and conditions. Show values derived or copied between rows, state transitions, and which writes share a transaction. For a read API, trace filters, joins, ordering or pagination when relevant, and response fields back to their stored or computed sources. Verify against the query and response mapping as well as the schema.
- **External systems.** Identify who calls whom, the protocol, and the fields sent and received. Follow what is validated, transformed, persisted, forwarded, or discarded. For LLM calls, include the prompt inputs and how the response is parsed and used. For webhooks, trace the work awaited before the actual ACK and any independent continuation. For polling, queues, or streams, show the trigger, cadence or backoff if configured, retry owner, stopping or acknowledgement condition, and how paths converge on shared state.
- **Logs written in code.** Show the exact level, message or template, and field expressions from the implemented log statement. Place it on the branch and at the point where it runs relative to calls, writes, commits, and responses. Resolve a logging wrapper when its implementation adds fields or changes the message.

## Generate the HTML handbook

Record findings in `codebase-handbook/.handbook.json`. Add every in-scope flow and its ordered steps. For each step, record the verified transitions, evidence, and uses of implementation elements. Keep flow summaries short and use step details for the implementation. Give flows and elements a `group` (for example a user-facing area or layer) so the sidebar has sections, and write the flows a reader enters through, such as a page route or a public API, before the internal or background ones. Keep a step's details to roughly a screen of text and move anything shared by several steps to the element. The renderer derives element backlinks from each step's `uses`. Put contracts and recurring detail on element pages. For a use outside a traced flow, record it on the element with a source location.

Keep the revision, reviewed areas, pending work, and unresolved paths in `coverage`. On a long scan, save the data and render after each coherent batch so the handbook can be opened or resumed as work progresses. When starting on a new revision, recheck findings against the changed source before reusing them.

Run the bundled renderer with Python 3.9 or later. Resolve the script path from this skill's directory and run from the analyzed repo's root.

```sh
python3 '<skill-directory>/scripts/render_handbook.py' codebase-handbook/.handbook.json --repo-root .
```

The renderer writes `codebase-handbook/index.html` with navigation, clickable flow steps, element backlinks, and repo-relative source links. The HTML opens directly in a browser. Link evidence for each substantive claim or group of claims. Describe field names and code expressions without exposing secret values. Set `confidence` on a step or element to `verified` when the cited lines show it, `inferred` when it follows from the code but is not shown directly, and `unknown` when it depends on something outside the repo or at runtime. Search the repo before listing something as unresolved. A settings value, constraint, or caller may already be defined elsewhere in it. Mark inferred behavior and unresolved wiring beside the affected step. Derive guarantees, runtime values, log emissions, transaction boundaries, and field discards only as far as the source or supplied evidence supports.

## Check before handing off

Sample at least one claim per flow, and every claimed bug or hazard, against the code at the cited lines. Check that the identifiers a step names appear in the lines it cites. Read at least one full flow through its async or storage boundary, then start from a shared element and follow its links into the flows that use it. Check each sampled path against the code, including payload bindings, row identity, ordering around writes and ACKs, and code-authored log statements. Fix broken links and any divergence between the two views. Hand the user a single link to `codebase-handbook/index.html` and briefly state its coverage.
