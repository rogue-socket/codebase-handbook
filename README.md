# Codebase Handbook

A coding-agent skill that turns a repository into a browsable implementation handbook. Start from a product flow, such as **Generate promo → Flow X**, or an implementation element, such as **Show** or **Video generation provider**. Both views link to each other and to the source.

## Install

Codex and Claude Code use the same skill files.

### Codex

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/rogue-socket/codebase-handbook.git "$HOME/.agents/skills/codebase-handbook"
```

Open a new Codex session in the repo you want to understand. Invoke the skill with:

```text
$codebase-handbook Generate the implementation handbook for this repo.
```

See [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills).

### Claude Code

```sh
mkdir -p "$HOME/.claude/skills"
git clone https://github.com/rogue-socket/codebase-handbook.git "$HOME/.claude/skills/codebase-handbook"
```

Start `claude` in the repo you want to understand. Invoke the skill with:

```text
/codebase-handbook
```

Add a scope after the command to start with a particular feature, for example `/codebase-handbook Start with promo generation`. See [Claude Code skills](https://code.claude.com/docs/en/skills).

## Read the handbook

Open `codebase-handbook/index.html` in the analyzed repo. The left sidebar switches between product flows and implementation elements. The diagram beside each walkthrough follows the active step as you scroll, and you can click a node to jump to its details and examples. The skill uses Python 3.9 or later to generate the HTML, which opens directly in a browser.

## What the handbook covers

- **Product flows** from the UI or entry point through calls, storage, integration handoffs, and logs.
- **Element pages** for the domain objects, APIs, tables, integrations, and functions used by those flows.
- **Source and coverage** with links to the implementation and notes on unresolved paths.

To update, run `git pull --ff-only` in the skill's installation directory.
