---
name: codebase-handbook
description: Generate a browsable implementation handbook for an existing codebase. Trace product flows top down and index the domain objects, functions, APIs, tables, and integrations they use bottom up. Use when someone wants to read how a repo or feature works across UI, backend, storage, and external systems.
---

# Codebase Handbook

Generate a handbook that people can browse on their own. Use product actions and implementation elements as page titles. Give the reader a short overview before showing exact inputs, outputs, and source.

## Set the scope

Use the requested repo and scope. Default to the current repo's first-party application code and write to `codebase-handbook/` under its root. Reuse an existing handbook when updating or resuming. Keep edits in the handbook. Record the source revision and whether the source includes local changes. For sibling repos, use their common parent as `--repo-root` and keep the analysis scoped to the requested repos. Prefix source paths with the repo directory (`api/routes.py`, `web/src/form.tsx`) and set `coverage.revision` to a map such as `{"web": "abc123", "api": "def456"}`. Use a root that contains the real source paths. Read the [data format and trace example](references/trace-example.md) from this skill's directory before recording findings.

## Extract in both directions

1. **Inventory the repo.** Start with app boundaries, routes and screens, domain models, schemas and migrations, jobs, and integration clients. Name product flows using the UI or repo's terminology. Find the actual bindings from UI actions, routes, schedules, events, and callbacks to the code that runs.
2. **Trace each product flow top down.** Start at its entry point and follow the source in execution order. At each call site, map actual argument expressions into parameters and follow returned values and errors. Follow branches that change what runs, what gets stored, or what the caller receives. A queued job, callback, or later read can continue a flow across a request boundary. Verify the connection using the job type, event name, persisted key, or other binding in the code.
3. **Trace elements bottom up.** Find definitions and uses of domain objects, APIs, tables, integrations, and functions. Follow imports, aliases, receiver types, and registration when resolving a use. For domain objects, link the representations used at the UI, API, storage, and provider boundaries wherever the code connects them. Check references beyond the flows already traced, including other writers of the same field. Keep distinct call sites when they bind different values or run under different conditions.
4. **Connect the findings.** Use the same source-backed step in both directions. A flow step links to the elements it uses, and each element links back to that step with the nature of the use, such as read, update, or send. Record contracts for in-scope functions and methods. Group short contracts by module and give frequently used or complex elements their own pages where it helps navigation.

## Split large scopes

For a large scope, divide the tracing into flow groups or implementation areas. Each part records work in `codebase-handbook/fragments/<area>.json`. The merge pass assembles `.handbook.json` for the renderer.

- **Give shared elements stable IDs.** Agree on IDs for shared elements before tracing. Use the owner and the element's identity, such as `table-<database>-<schema>-<name>` or `api-<service>-<method>-<path-slug>`. For code symbols, use the declaring repo, module, and symbol. Reuse an ID across parts when the code points to the same entity. Keep same-named entities separate when they have different owners.
- **Merge findings against source.** Combine evidence and related details for each verified shared element. Reconcile disagreements against the source and update every `uses.element` link to the chosen ID. A shared source line is a clue to check, since two elements can legitimately cite the same line.
- **Reassemble product flows.** Use the same flow ID in fragments of one product action. At a part boundary, capture the call site and argument bindings. Merge the ordered steps under one flow ID and connect them with `next`. Use `continues` for a verified handoff into a distinct flow, such as a callback shared by several generation methods. Record unfinished handoffs in `coverage.pending` and add their links after tracing the target.
- **Render merged checkpoints.** The agent merging the fragments renders after each coherent batch and checks the backlinks and flow transitions.

## Explain what happens at each step

Include details that apply to the step. Put fine detail in the linked element or contract so the flow is easy to read.

- **UI, API, and code.** Give the action, HTTP method and route or entry symbol, payload fields and their origins, actual call arguments, and outputs and their destinations. A function contract describes its purpose, explicit inputs, instance state or injected dependencies it uses, assumptions and guards, outputs, guarantees, side effects, and failure behavior. Show where a caller supplies or validates a requirement when that affects the path.
- **Persistence and read APIs.** Identify reads, writes, table and column names, row keys, relationships, and conditions. Show values derived or copied between rows, state transitions, and which writes share a transaction. For a read API, trace filters, joins, ordering or pagination when relevant, and response fields back to their stored or computed sources. Verify against the query and response mapping as well as the schema.
- **External systems.** Identify who calls whom, the protocol, and the fields sent and received. Follow what is validated, transformed, persisted, forwarded, or discarded. For LLM calls, include the prompt inputs and how the response is parsed and used. For webhooks, trace the work awaited before the actual ACK and any independent continuation. For polling, queues, or streams, show the trigger, cadence or backoff if configured, retry owner, stopping or acknowledgement condition, and how paths converge on shared state.
- **Logs written in code.** Show the exact level, message or template, and field expressions from the implemented log statement. Place it on the branch and at the point where it runs relative to calls, writes, commits, and responses. Resolve a logging wrapper when its implementation adds fields or changes the message.

Give each substantive flow step a concrete example. Run a representative record through the walkthrough and carry its values forward when the code does. Show the shape and values that matter at that step, such as the request body, return value, table update, webhook response, or log fields. Include an alternative example when a branch materially changes the outcome, such as a rejected payload or a duplicate callback. Use safe values from checked-in tests or fixtures when they demonstrate the behavior and cite their source. Label invented values as illustrative and derive the behavior from the code. Leave unknown fields or outcomes explicit. Add examples when refreshing an existing handbook too.

## Generate the HTML handbook

Record findings in `codebase-handbook/.handbook.json`. Add every in-scope flow and its ordered steps. Record the verified `next` transitions and `continues` handoffs so the diagram reflects the code's sequence, branches, and async paths. Keep flow summaries short and put evidence and examples at the relevant step.

Give flows a `group` named for the product area or action, such as **Generate promo**. Give elements a `group` that makes them easy to find by kind, such as **Domain objects**, **Integrations**, **APIs**, or **Tables**. Put user entry flows ahead of background flows. The sidebar uses these groups as expandable branches. Link each step to the elements it uses so readers can switch views and jump back to the exact use. For a use outside a traced flow, record it on the element with a source location.

Keep the revision, reviewed areas, pending work, and unresolved paths in `coverage`. On a long scan, save the data and render after each coherent batch so the handbook can be opened or resumed as work progresses. When starting on a new revision, recheck findings against the changed source before reusing them.

Run the bundled renderer with Python 3.9 or later. Resolve the script path from this skill's directory and run from the analyzed repo's root.

```sh
python3 '<skill-directory>/scripts/render_handbook.py' codebase-handbook/.handbook.json --repo-root .
```

The renderer writes `codebase-handbook/index.html` with product and element navigation on the left and a collapsible flow diagram on the right. The diagram follows the step in view and its nodes link to their steps. The HTML opens directly in a browser. Link evidence for each substantive claim or group of claims. Describe field names and code expressions without exposing secret values.

Use `confidence` when the label applies to the entry's substantive claims. Use `verified` for behavior shown by the evidence, `inferred` for a conclusion drawn from it, and `unknown` for behavior that the available evidence leaves unresolved. For mixed evidence, mark uncertainty beside the affected detail. Search the relevant bindings, configuration, schema, and callers before marking a connection unresolved. Derive guarantees, runtime values, log emissions, transaction boundaries, and field discards only as far as the evidence supports.

## Check before handing off

Sample at least one claim per flow, and every claimed bug or hazard, against the code at the cited lines. Check that the identifiers a step names appear in the lines it cites. Read at least one full flow through its async or storage boundary, then start from a shared element and follow its links into the flows that use it. Check each sampled path against the code, including payload bindings, row identity, ordering around writes and ACKs, and code-authored log statements. Fix broken links and any divergence between the two views. Hand the user a single link to `codebase-handbook/index.html` and briefly state its coverage.
