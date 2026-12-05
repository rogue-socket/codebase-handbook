# Handbook data and trace example

Record the source facts in `codebase-handbook/.handbook.json`. Use repo terminology and write plain text. The renderer formats and links the resulting HTML.

## Read the implementation

| Evidence in this fictional promo app | Finding |
|---|---|
| The generate button sends `{ mode: "x", showId: selectedShow.id }` | The selected Show ID becomes the API's `showId`. |
| On `mode === "x"`, the route calls `generateFromShow(body.showId)` | The request value is bound to the method's `showId`. |
| `cms.getShow(showId)` supplies `show.synopsis` to `buildPrompt` | The Show contributes a field to the prompt. Record the use on this step to create a backlink on Show. |
| The route awaits an insert into `promos(show_id, script)` before logging `promo generated` | The write binds the request ID and parsed output to columns. The log fires after the awaited insert with field `promoId: promo.id`. |
| The list route filters by `show_id` and maps `script` to `items[].script` | The query and response mapper connect a saved value to a later API response. |

Check the caller and callee for each binding. Look at the query and response mapping to connect writes and reads. Keep separate IDs or representations distinct until the implementation shows how they map. If an adapter, worker, or dynamic target is unavailable, mark the missing connection on the affected step and in coverage.

## Record the findings

The renderer expects this shape. All IDs use lowercase letters, digits, and single hyphens. Flow and element IDs are unique within their lists. Step IDs are unique within a flow. Every `uses.element` resolves to an element ID. Every `next.to` resolves to a step ID in that flow. List steps in reading order and use `next` for the actual handoffs, including guarded branches, loops, and asynchronous paths. Omit a transition if the connection is unresolved.

`details` maps short labels to text.

Optional fields the renderer understands:

| Field | On | Effect |
|---|---|---|
| `group` | flow, element | Sidebar and overview sections. Entries without a group are listed first under the section heading. |
| `confidence` | step, element, flow | Badge. One of `verified`, `inferred`, `unknown`; anything else is rejected. |
| `continues` | step | `[{"flow": "<flow id>", "step": "<step id>", "label": "<optional>"}]`. A "Continues in" link to a step in a distinct flow. A target that does not exist is rejected. |
| `revision` | coverage | A revision string for one repo, or a map of repo directory names to revision strings, such as `{"web": "abc123", "api": "def456"}`. |

The renderer warns on stderr when two elements start at the same source location. Check their identities before merging them. `sources` entries contain a repo-relative POSIX `path`, a 1-based `line`, and an optional `end`. `details`, `sources`, `uses`, and `next` are optional where shown. Coverage lists are also optional. Replace the example paths and line numbers with locations in the repo you read.

If the UI and handler for Flow X are traced in different fragments, use the same `flow-x` ID and connect the Generate step to the handler with `next` after merging. A shared render callback can have its own flow with a `continues` link from each generation flow that reaches it. If the handler and callback both use the same table, point both steps to the same element, such as `table-media-public-promos`. A `promos` table in a different database can have a separate ID, such as `table-reporting-public-promos`.

```json
{
  "title": "Promo implementation handbook",
  "summary": "Generate promo scripts from selected CMS shows.",
  "flows": [
    {
      "id": "flow-x",
      "title": "Generate a promo using Flow X",
      "summary": "Use a CMS synopsis to draft and save a promo script.",
      "steps": [
        {
          "id": "generate-click",
          "title": "Generate click",
          "summary": "Send POST /promos, then call generateFromShow(body.showId).",
          "details": {"Payload": "mode = x, showId = selectedShow.id"},
          "sources": [{"path": "ui/GenerateButton.tsx", "line": 18}, {"path": "api/promos.ts", "line": 32}],
          "uses": [{"element": "show", "detail": "Send the selected show's ID as showId."}],
          "next": [{"to": "build-prompt", "label": "mode = x"}]
        },
        {
          "id": "build-prompt",
          "title": "Build the prompt",
          "summary": "Look up the CMS show by showId and pass its synopsis to buildPrompt.",
          "sources": [{"path": "services/generate.ts", "line": 17, "end": 20}],
          "uses": [{"element": "show", "detail": "Read the CMS synopsis for the LLM prompt."}]
        }
      ]
    }
  ],
  "elements": [
    {
      "id": "show",
      "title": "Show",
      "summary": "The CMS show supplies the synopsis for Flow X.",
      "details": {"Lookup": "The CMS receives the selected show's ID from the route."},
      "sources": [{"path": "services/generate.ts", "line": 17}]
    }
  ],
  "coverage": {
    "summary": "Traced the Generate click and prompt wiring in Flow X.",
    "revision": "example-commit",
    "reviewed": ["Generate button, promo route, and prompt builder"],
    "pending": ["Trace the output parser, insert, and later read."],
    "unresolved": ["CMS transport is defined outside this repo."]
  }
}
```
