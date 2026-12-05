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
| `group` | flow, element | Expandable sidebar branches and overview sections. Group flows by product area and elements by kind. Ungrouped entries appear first. |
| `confidence` | step, element, flow | Badge. One of `verified`, `inferred`, `unknown`; anything else is rejected. |
| `examples` | step | Concrete scenarios displayed inside the step. The first is open and additional examples can be expanded. |
| `continues` | step | `[{"flow": "<flow id>", "step": "<step id>", "label": "<optional>"}]`. A link to a step in a distinct flow, shown in both the walkthrough and diagram. A target that does not exist is rejected. |
| `revision` | coverage | A revision string for one repo, or a map of repo directory names to revision strings, such as `{"web": "abc123", "api": "def456"}`. |

The renderer warns on stderr when two elements start at the same source location. Check their identities before merging them. `sources` entries contain a repo-relative POSIX `path`, a 1-based `line`, and an optional `end`. `details`, `sources`, `uses`, and `next` are optional where shown. Coverage lists are also optional. Replace the example paths and line numbers with locations in the repo you read.

If the UI and handler for Flow X are traced in different fragments, use the same `flow-x` ID and connect the Generate step to the handler with `next` after merging. A shared render callback can have its own flow with a `continues` link from each generation flow that reaches it. If the handler and callback both use the same table, point both steps to the same element, such as `table-media-public-promos`. A `promos` table in a different database can have a separate ID, such as `table-reporting-public-promos`.

Each example has a `title` and a `details` object with short labels and concrete values. Use plain text or structured JSON values for fields like `Input`, `Output`, `Stored`, and `Log`. Set `kind` to `fixture` for an example taken from a test or fixture and cite it in `sources`. Set it to `illustrative` for representative values, or omit `kind` to use the illustrative label. Carry the same record IDs through related steps when the code connects them.

```json
{
  "title": "Promo implementation handbook",
  "summary": "Generate promo scripts from selected CMS shows.",
  "flows": [
    {
      "id": "flow-x",
      "group": "Generate promo",
      "title": "Generate a promo using Flow X",
      "summary": "Use a CMS synopsis to draft and save a promo script.",
      "steps": [
        {
          "id": "generate-click",
          "title": "Generate click",
          "summary": "Send POST /promos, then call generateFromShow(body.showId).",
          "details": {"Payload": "mode = x, showId = selectedShow.id"},
          "sources": [{"path": "ui/GenerateButton.tsx", "line": 18}, {"path": "api/promos.ts", "line": 32}],
          "examples": [{
            "title": "Generate from the selected show",
            "kind": "illustrative",
            "details": {"Input": {"selectedShow": {"id": "show-42"}}, "POST /promos body": {"mode": "x", "showId": "show-42"}}
          }],
          "uses": [{"element": "show", "detail": "Send the selected show's ID as showId."}],
          "next": [{"to": "build-prompt", "label": "mode = x"}]
        },
        {
          "id": "build-prompt",
          "title": "Build the prompt",
          "summary": "Look up the CMS show by showId and pass its synopsis to buildPrompt.",
          "sources": [{"path": "services/generate.ts", "line": 17, "end": 20}],
          "examples": [{
            "title": "Build the prompt for show-42",
            "details": {"CMS lookup": {"showId": "show-42"}, "Synopsis passed to buildPrompt": "Two sisters reopen a seaside cinema."}
          }],
          "uses": [{"element": "show", "detail": "Read the CMS synopsis for the LLM prompt."}]
        }
      ]
    }
  ],
  "elements": [
    {
      "id": "show",
      "group": "Domain objects",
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
