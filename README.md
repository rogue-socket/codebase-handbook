# Codebase Handbook

A coding-agent skill that turns a repository into a browsable implementation handbook. Start from a product flow, such as **Generate promo → Flow X**, or an implementation element, such as **Show** or **Video generation provider**. Both views link to each other and to the source.

## Install

Sign in to GitHub CLI with an account that can read this private repository. Codex and Claude Code use the same skill files.

### Codex

```sh
mkdir -p "$HOME/.agents/skills"
gh repo clone rogue-socket/codebase-handbook "$HOME/.agents/skills/codebase-handbook"
```

Open a new Codex session in the repo you want to understand. Invoke the skill with:

```text
$codebase-handbook Generate the implementation handbook for this repo.
```

See [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills).

### Claude Code

```sh
mkdir -p "$HOME/.claude/skills"
gh repo clone rogue-socket/codebase-handbook "$HOME/.claude/skills/codebase-handbook"
```

Start `claude` in the repo you want to understand. Invoke the skill with:

```text
/codebase-handbook
```

Add a scope after the command to start with a particular feature, for example `/codebase-handbook Start with promo generation`. See [Claude Code skills](https://code.claude.com/docs/en/skills).

## Read the handbook

Open `codebase-handbook/README.md` in the analyzed repo to browse the result. The skill writes Markdown pages and Mermaid diagrams using the agent's repo tools.

## What the handbook covers

- **Product flows** from the UI or entry point through calls, storage, integration handoffs, and logs.
- **Element pages** for the domain objects, APIs, tables, integrations, and functions used by those flows.
- **Source and coverage** with links to the implementation and notes on unresolved paths.

To update, run `git pull --ff-only` in the skill's installation directory.
