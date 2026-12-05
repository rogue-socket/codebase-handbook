# From source to handbook pages

This is a synthetic promo app. Apply the method to the target repo's names, file paths, and behavior.

## Find the evidence

| Source | What it establishes |
|---|---|
| `ui/GenerateButton.tsx:18` | Flow X sends `POST /promos` with `{ mode: "x", showId: selectedShow.id }`. |
| `api/promos.ts:32` | On `mode === "x"`, calls `generateFromShow(body.showId)`. |
| `services/generate.ts:17` | Fetches `cms.getShow(showId)` and passes its `synopsis` to `buildPrompt`. The LLM result is parsed into `script`. |
| `services/generate.ts:24` | Inserts `promos(show_id, script)` using `showId` and the parsed script. The awaited insert precedes `logger.info({ promoId: promo.id }, "promo generated")`. |
| `api/list-promos.ts:13` | Filters `promos` by `show_id` and maps each row's `script` to `items[].script`. |
| `api/shows.ts:41` | Save a show writes `shows.title` for the row matched by `show.id`. |

Check each binding by opening the caller and the callee. Inspect the insert and the response mapping to link the write and subsequent read. Keep separate IDs or representations separate until the implementation shows how they map. For example, check the meaning of `shows.id` and the CMS lookup key before claiming they're interchangeable.

## Write the flow page

```markdown
# Generate promo using Flow X

Takes the selected show's CMS synopsis, uses it in an LLM prompt, and saves the generated script for that show.

## Generate click

`selectedShow.id` becomes `showId` in `POST /promos` alongside `mode: "x"`. The API selects Flow X and passes `body.showId` to [generateFromShow](../elements/generate.md#generatefromshow). [Button](../../ui/GenerateButton.tsx#L18) · [Route](../../api/promos.ts#L32)

## Build the prompt

`cms.getShow(showId)` returns the [Show](../elements/show.md) data. Its `synopsis` becomes an argument to `buildPrompt`. The LLM result is parsed into `script`. [Prompt and generation](../../services/generate.ts#L17)

## Save the promo

Create a `promos` row with `show_id = showId` and `script = script`. After the insert resolves, the code logs `info` with message `promo generated` and field `promoId: promo.id`. [Insert and log](../../services/generate.ts#L24)

## Read the promo later

The list endpoint filters by `promos.show_id` and exposes `promos.script` as `items[].script`. [Read API](../../api/list-promos.ts#L13)
```

## Write the element page

```markdown
# Show

The selected show provides the ID for generation. Its CMS synopsis supplies the prompt content for Flow X.

| Use | Data involved |
|---|---|
| [Flow X · Generate click](../flows/flow-x.md#generate-click) | Passes `selectedShow.id` as the request's `showId`. |
| [Flow X · Build the prompt](../flows/flow-x.md#build-the-prompt) | Reads the CMS show by `showId` and passes `synopsis` into `buildPrompt`. |
| [Save a show · Update the show](../flows/save-show.md#update-the-show) | Changes `shows.title` for the row identified by `show.id`. |
```

In generated pages, use real step anchors such as `## Build the prompt` for incoming links. If a query, client, queue consumer, or dynamic target is unavailable, identify the last verified handoff and the missing connection there. When several paths use the same value, give each path its own source and backlink.
