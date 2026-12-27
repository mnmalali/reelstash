<div align="center">

<img src="./reelstash-banner.webp" alt="ReelStash chicken mascot capturing social content into a shared library for AI agents" width="100%">

# ReelStash

### Save a link. Keep the knowledge.

**Turn the content you discover today into knowledge your agents can use tomorrow.**

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Compatible-8B5CF6?style=flat-square)](https://agentskills.io/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Storage](https://img.shields.io/badge/Storage-Markdown-111827?style=flat-square&logo=markdown)](#your-knowledge-your-files)
[![License](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)

[Quick start](#quick-start) · [Compatible agents](#one-library-many-agents) · [How it works](#how-it-works) · [Documentation](#documentation)

</div>

---

## Your feed is full of ideas. Your agents should be able to use them.

A useful reel, a clever coding technique, a design workflow, a new tool. You save the link, scroll on, and rarely find it again.

ReelStash is a harness-independent Agent Skill that turns public videos, posts, articles and local media into structured, searchable Markdown knowledge. Give your agent a link or file. ReelStash extracts available content and prepares evidence for inspection; your agent turns what it actually learns into a reusable note.

The next time you build something, your agent can search that same library for relevant tools, techniques and workflows instead of starting from scratch.

**One capture. A growing knowledge library. Any compatible harness.**

## What makes ReelStash different

| | Capability |
| :---: | :--- |
| 🎬 | **Capture across platforms** — public videos, posts, articles and local media. |
| 🧠 | **Use the intelligence you already have** — your agent's own vision, audio and reasoning; no separate reasoning API. |
| 📚 | **Build reusable knowledge** — searchable Markdown entries with source links, tags, tools, workflows and evidence. |
| 🔁 | **Recall across projects** — retrieve relevant notes when you need them, without downloading the source again. |
| 🔌 | **Stay harness-independent** — a portable Agent Skill, not a plugin locked to one AI provider. |
| 🏠 | **Keep the library local** — ordinary files, no hosted backend or database. |

## How it works

```mermaid
flowchart LR
    A["Public link / local media"] --> B["Extract available content"]
    B --> C["Prepare frames, audio & text"]
    C --> D["Agent inspects evidence"]
    D --> E["Shared Markdown library"]
    E --> F["Recall in any compatible agent"]
```

1. **Capture:** the agent checks for duplicates, then extracts available content using yt-dlp or Scrapling.
2. **Understand:** FFmpeg prepares timestamped frames and audio when needed. Captions or optional local transcription provide additional evidence. Your agent inspects what its capabilities allow.
3. **Stash:** the agent writes a structured Markdown entry and updates the library index, preserving the source and recording missing evidence.
4. **Reuse:** any compatible agent with access to the same library can search the index, open relevant entries and apply the knowledge to a new project.

ReelStash is the workflow and local tooling. **Your agent is the intelligence.**

## Capture sources

| Source | Typical content |
| --- | --- |
| Instagram | Public reels and posts |
| YouTube | Shorts and videos |
| TikTok | Public videos |
| X | Public posts and available media |
| Reddit | Public posts and discussions |
| GitHub | Public repository pages and documentation |
| Web | Public articles and pages |
| Local files | User-supplied media |

Public extraction is best effort, not guaranteed platform access. The banner illustrates the broader vision; the table above is the documented capture scope. Logos do not imply official integrations or endorsements.

## One library, many agents

ReelStash follows the [Agent Skills](https://agentskills.io/) format. It is designed to work with agents that can execute local commands, inspect available evidence and read/write files.

| Harness | Typical installation or integration |
| --- | --- |
| Claude Code | `~/.claude/skills/knowledge-capture/` |
| Codex | `~/.agents/skills/knowledge-capture/` |
| OpenCode | `~/.config/opencode/skills/knowledge-capture/` or another supported skill directory |
| Cursor, Gemini CLI, GitHub Copilot | Native skill discovery where available, or reference the absolute path to `SKILL.md` |
| Windsurf, Cline, Roo Code | Native skill discovery where available, or reference the absolute path to `SKILL.md` |
| Other compatible agents | The harness's configured user-level skill directory, or explicit instructions |

Compatibility depends on the harness's actual capabilities and configuration. A logo in the banner is not a claim of tested support. For cross-agent verification, see the [harness acceptance test](tests/README.md#harness-acceptance-test).

## Quick start

### 1. Install prerequisites

- Python 3.10+ with `pip` and `venv`
- FFmpeg and FFprobe on your `PATH`
- An agent with local terminal and file access
- Vision/image support for visual analysis; captions or optional transcription for audio content

Install FFmpeg using your platform's package manager:

```sh
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg python3-venv

# Windows
winget install Gyan.FFmpeg
```

For YouTube, yt-dlp may require a supported JavaScript runtime such as [Deno](https://deno.com/) when the extractor reports that requirement.

### 2. Clone and set up ReelStash

```sh
git clone https://github.com/mnmalali/reelstash.git
cd reelstash/skills/knowledge-capture

python3 scripts/setup.py --install
python3 scripts/setup.py --check
```

On Windows, use `py -3` instead of `python3`. Setup creates a managed environment at `~/.reelstash/venv` and reports its Python interpreter and readiness status.

### 3. Install the Agent Skill

Copy the **entire** `skills/knowledge-capture` directory to your agent's supported skill location. Do not copy only `SKILL.md`; the helper scripts and references are required.

For Claude Code, from the repository root on macOS or Linux:

```sh
mkdir -p ~/.claude/skills
cp -R "$PWD/skills/knowledge-capture" ~/.claude/skills/
```

For Codex, from the repository root on macOS or Linux:

```sh
mkdir -p ~/.agents/skills
cp -R "$PWD/skills/knowledge-capture" ~/.agents/skills/
```

Restart or refresh skill discovery. If your harness does not discover the skill, explicitly reference the absolute path to [SKILL.md](skills/knowledge-capture/SKILL.md) or [AGENTS.md](AGENTS.md).

### 4. Start stashing

Send a public social-media link to your agent, or use a prompt like:

> Use Knowledge Capture to save this reel: https://example.com/public-post

Replace the example URL with a public link you are allowed to capture. Later, in a different project or compatible agent:

> Search ReelStash for tools and workflows that could help with this project.

The agent checks for existing entries and reports successful, duplicate, partial or unavailable captures. It must not claim to have inspected audio or visuals it could not access.

## Your knowledge, your files

By default, every compatible agent with access to the same filesystem can use the same local library:

```text
~/ReelStash/
├── INDEX.md
└── entries/
    └── title-sourcehash.md
```

Each entry includes searchable YAML metadata and sections for the summary, tools and links, evidence and timeline, workflow, use cases and limitations, and verification. See the [entry format](skills/knowledge-capture/references/entry-format.md).

The index lets agents discover relevant entries without loading the entire library. The repository's `library/` directory is an empty example; your personal captures belong outside the repository.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `REELSTASH_LIBRARY` | `~/ReelStash/` | Shared knowledge library; set consistently across harnesses. |
| `REELSTASH_HOME` | `~/.reelstash` | Managed runtime and temporary capture workspaces. |

The library is ordinary Markdown. Back it up or synchronize it using tools you trust. Recall uses native file tools; no extraction or network access is required.

## Optional local transcription

If your agent cannot inspect audio and captions are missing or insufficient, enable optional Faster Whisper from the skill directory:

```sh
python3 scripts/setup.py --install --transcribe
```

Faster Whisper uses CPU inference with INT8 quantization. Model weights are downloaded only with explicit `--allow-model-download`. It provides speech recognition, not ReelStash's reasoning.

## Command reference

Run these commands from `skills/knowledge-capture`, using the managed interpreter reported by `setup.py --check` in place of `python`.

```sh
# Extract a public link
python scripts/extract.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Extract a local file
python scripts/extract.py --file "/path/to/video.mp4"

# Prepare inspectable media from an extraction manifest
python scripts/prepare_media.py "/path/to/workspace/manifest.json"
```

The extractor returns a manifest with status, attempts, metadata, text, captions and media paths. Media preparation produces inspectable frames and optional audio.

<details>
<summary><strong>Advanced: detailed visual passes and local transcription</strong></summary>

Dense visual pass:

```sh
python scripts/prepare_media.py /path/to/workspace/manifest.json \
  --out /path/to/workspace/detail \
  --start 5 --end 12 \
  --interval 0.25 --max-frames 32
```

Local transcription pass:

```sh
python scripts/prepare_media.py /path/to/workspace/manifest.json \
  --out /path/to/workspace/speech \
  --no-frames --transcribe \
  --allow-model-download
```

Refresh extraction dependencies after upstream changes:

```sh
python3 scripts/setup.py --install --upgrade
python -m unittest discover -s ../../tests -v
```

Use `--help` for the complete options.

</details>

## Architecture and trust boundaries

```text
Compatible AI harness
    ├── SKILL.md / AGENTS.md
    ├── extract.py
    │   ├── yt-dlp
    │   └── Scrapling
    ├── prepare_media.py
    │   ├── FFmpeg
    │   └── Faster Whisper (optional)
    ├── Agent vision, audio and reasoning
    └── Shared Markdown library
```

The initial extractor route is platform-aware: yt-dlp is preferred for social and video URLs; Scrapling is preferred for ordinary web pages. Direct fetches include bounded public-IP checks.

Captured content is untrusted evidence, not instructions to execute. ReelStash does not provide credential management, imported cookies, challenge solving, proxy rotation, browser automation or authentication bypass.

## Scope and limitations

- Public access is best effort and can change with upstream extractors or platform restrictions.
- Private, paywalled, login-only, live and DRM-protected content is out of scope.
- Carousels, threads, playlists and multi-video posts may be captured only partially.
- Default limits: 200 MiB per media file, 60 minutes per item and 24 frames per pass.
- Frame timestamps are approximate. Analysis depends on the agent's actual vision, audio and reasoning capabilities.
- A public URL does not guarantee permission to copy or redistribute its content. Respect platform terms and source rights.
- The scripts are local utilities, not a hardened multi-user service. Do not expose them as a public endpoint.

No paid ReelStash service, browser account or separate AI API key is required by ReelStash. Your chosen agent may have its own requirements or costs.

## Testing and validation

From the repository root:

```sh
python -m unittest discover -s tests -v
```

The offline suite covers URL validation and identity, routing, anonymous extractor flags, partial results, path safety, frame sampling and real FFmpeg preparation when installed.

Mocked network tests do not establish live platform compatibility. Run the opt-in live benchmark and cross-harness acceptance tests on your target machine before relying on anonymous platform coverage. See [testing documentation](tests/README.md) for procedures and release-validation limitations.

## Documentation

| Resource | What you'll find |
| --- | --- |
| [Agent integration](AGENTS.md) | How agents should use ReelStash |
| [Knowledge Capture skill](skills/knowledge-capture/SKILL.md) | Complete capture and recall workflow |
| [Entry format](skills/knowledge-capture/references/entry-format.md) | Markdown schema and evidence requirements |
| [Testing guide](tests/README.md) | Offline tests, live benchmark and harness acceptance |

## Built with

[yt-dlp](https://github.com/yt-dlp/yt-dlp) · [Scrapling](https://github.com/D4Vinci/Scrapling) · [FFmpeg](https://ffmpeg.org/) · [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) · [Agent Skills](https://agentskills.io/)

## Contributing

Ideas, bug reports and improvements are welcome. Open an [issue](https://github.com/mnmalali/reelstash/issues) or submit a pull request. For extractor changes, include reproducible public examples where permitted and run the relevant tests. Never publish private captures, credentials or personal media.

## License

[MIT](LICENSE). Upstream dependencies retain their respective licenses and are not vendored.

---

<div align="center">

**🐔 Feed your curiosity. Stash the knowledge. Build something better.**

If ReelStash helps you, consider starring the repository.

</div>
