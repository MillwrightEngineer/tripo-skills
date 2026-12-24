# Tripo character pipeline

An agent skill for taking a character from reference art, through [Tripo](https://www.tripo3d.ai/), to a clean, riggable model in Blender. It works with Claude Code and other agents that read `SKILL.md` files.

It covers what usually goes wrong: choosing between the HD and Smart Mesh downloads, parts fused together, files called "rigged" with no skeleton, and credits spent without a clear plan.

## Contents

| File | Purpose |
|---|---|
| `skills/tripo-character-pipeline/SKILL.md` | The workflow |
| `.../references/generation.md` | Models, prices, tested commands, rigging, formats |
| `.../references/blender-handoff.md` | Import, quad recovery, known defects, checks before rigging |
| `.../scripts/inspect_glb.py` | Reports what a `.glb` really contains (Python 3, no dependencies, read-only) |
| `.../scripts/inspect_in_blender.py` | The same for FBX and other formats, plus quad and loose-piece counts (needs Blender, read-only) |

## Install

```bash
git clone https://github.com/MillwrightEngineer/tripo-skills.git ~/tripo-skills
ln -s ~/tripo-skills/skills/tripo-character-pipeline ~/.claude/skills/tripo-character-pipeline
```

For generation you also need Tripo's official CLI and a developer account. Generation uses paid credits.

```bash
npm install -g tripo-cli
tripo login
claude mcp add tripo --scope user -- tripo mcp --toolset full   # optional: MCP tools in Claude Code
```

## Origin

This began as a fork of [MeterLong/tripo-skills](https://github.com/MeterLong/tripo-skills), which gave it the idea of mapping plain requests to Tripo steps. The text and scripts here are newly written.

The original skill sent requests, and optionally the user's API key, through a third-party proxy (`tripo-proxy.darknessporo.workers.dev`). This version uses only Tripo's official CLI and MCP server.

This is not an official Tripo product.
