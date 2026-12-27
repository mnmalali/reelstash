# ReelStash

**Save a link. Keep the knowledge.**

ReelStash is a harness-independent Agent Skill that converts public videos, posts, and articles into structured Markdown knowledge. It extracts content locally, prepares media for inspection, and stores reusable tools, techniques, links, and workflows in a shared library.

ReelStash does not provide an AI model or maintain a database. It uses the current agent's existing vision, audio, and reasoning capabilities. No paid ReelStash service, browser account, or API key is required.

## Features

- Capture public Instagram, YouTube, TikTok, X, Reddit, GitHub, and generic web content
- Preserve source URLs and canonical identities
- Generate searchable Markdown entries with YAML metadata
- Prepare timestamped frames and audio from local or downloaded media
- Support optional local speech recognition
- Work across Agent Skills-compatible AI harnesses
- Operate with no database or hosted backend

## Requirements

- Python 3.10 or newer
- `pip` and `venv`
- FFmpeg and FFprobe on `PATH`
- An agent that can execute local commands and read and write files
- Vision or image support for visual analysis; captions or optional transcription for audio content

Install FFmpeg using the platform package manager, for example:

```sh
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg python3-venv

# Windows
winget install Gyan.FFmpeg
```

For YouTube access, yt-dlp may require a supported JavaScript runtime such as [Deno](https://deno.com/) when the extractor reports that requirement.

## Installation

Clone or download this repository, then enter the skill directory:

```sh
cd reelstash/skills/knowledge-capture
python3 scripts/setup.py --install
python3 scripts/setup.py --check
```

On Windows, use `py -3` instead of `python3`. The setup script creates `~/.reelstash/venv`, installs the extraction dependencies, and reports a managed Python interpreter and readiness status.

To enable optional local transcription:

```sh
python3 scripts/setup.py --install --transcribe
```

Faster Whisper uses CPU inference with INT8 quantization. Model weights are downloaded only when `--allow-model-download` is explicitly passed. The transcription package is optional and does not provide ReelStash's reasoning capabilities.

## Install the skill

Copy the complete `skills/knowledge-capture` directory into a skill location supported by the agent. Do not copy only `SKILL.md`; the scripts and references are required.

| Harness | Typical location or integration |
| --- | --- |
| Claude Code | `~/.claude/skills/knowledge-capture/` |
| Codex | `~/.agents/skills/knowledge-capture/` |
| OpenCode | `~/.config/opencode/skills/knowledge-capture/` or another supported Agent Skills directory |
| Other compatible agents | The harness's configured user-level skill directory |
| Cursor, Gemini CLI, Copilot, Windsurf, Cline, and Roo Code | Use native discovery if available, or reference the absolute path to `SKILL.md` |

macOS/Linux example:

```sh
mkdir -p ~/.claude/skills
cp -R "$PWD" ~/.claude/skills/knowledge-capture
```

Restart or refresh skill discovery if it does not appear immediately. As a fallback, explicitly provide the agent with the absolute path to `SKILL.md` or the repository's `AGENTS.md`.

## Usage

Capture a public link:

> Use Knowledge Capture to save this reel: https://example.com/public-post

Recall saved knowledge in any project:

> Search ReelStash for tools and workflows that could help with this project.

The skill checks existing entries before extraction, then reports duplicate, partial, unavailable, or successful capture states. It does not claim that audio or visual content was inspected unless the agent actually inspected it.

## Storage

The default shared library is `~/ReelStash/`. Set `REELSTASH_LIBRARY` consistently across agents to use another location.

```text
~/ReelStash/
├── INDEX.md
└── entries/
    └── title-sourcehash.md
```

The repository's `library/` directory is an empty example. Runtime files and temporary captures are controlled by `REELSTASH_HOME`, defaulting to `~/.reelstash`. The library is ordinary Markdown and can be backed up or synchronized by external tools.

## Command reference

Run commands from `skills/knowledge-capture` using the interpreter returned by `setup.py --check`.

```sh
python scripts/extract.py "https://www.youtube.com/watch?v=VIDEO_ID"
python scripts/extract.py --file "/path/to/video.mp4"
python scripts/prepare_media.py "/path/to/workspace/manifest.json"
```

`extract.py` returns a manifest containing status, attempts, metadata, text, captions, and media paths. `prepare_media.py` creates inspectable frames and optional audio output.

Dense visual pass:

```sh
python scripts/prepare_media.py /path/to/workspace/manifest.json \
  --out /path/to/workspace/detail \
  --start 5 \
  --end 12 \
  --interval 0.25 \
  --max-frames 32
```

Local transcription pass:

```sh
python scripts/prepare_media.py /path/to/workspace/manifest.json \
  --out /path/to/workspace/speech \
  --no-frames \
  --transcribe \
  --allow-model-download
```

Refresh extractors and rerun tests after upstream updates:

```sh
python3 scripts/setup.py --install --upgrade
python -m unittest discover -s ../../tests -v
```

Use `--help` for complete command options. The workflow and entry schema are documented in [SKILL.md](skills/knowledge-capture/SKILL.md) and [entry-format.md](skills/knowledge-capture/references/entry-format.md).

## Architecture

```text
AI harness
    |
    +-- SKILL.md and AGENTS.md
    |
    +-- extract.py
    |       +-- yt-dlp
    |       +-- Scrapling
    |
    +-- prepare_media.py
    |       +-- FFmpeg
    |       +-- Optional Faster Whisper
    |
    +-- Agent vision, audio, and reasoning
    |
    +-- Shared Markdown library
```

The initial extractor route is platform-aware: yt-dlp is preferred for social and video URLs, while Scrapling is preferred for ordinary web pages. Direct fetches include bounded public-IP checks. ReelStash does not provide credential management, challenge solving, proxy rotation, browser automation, or authentication bypass.

## Scope and limitations

- Public access is best effort and platform restrictions may change.
- Private, paywalled, login-only, live, and DRM-protected content is out of scope.
- Carousels, threads, playlists, and multi-video posts may be only partially captured.
- Default limits are 200 MiB per media file, 60 minutes per item, and 24 frames per pass.
- Frame timestamps are approximate and extraction behavior may vary after upstream updates.
- A user-provided public URL is not a guarantee of permitted copying or redistribution; respect platform terms and source rights.
- The scripts are local utilities, not a hardened multi-user service. Do not expose them as a public endpoint.

## Testing

Run the offline suite from the repository root:

```sh
python -m unittest discover -s tests -v
```

The suite covers URL validation and identity, routing, anonymous extractor flags, partial results, path safety, frame sampling, and real FFmpeg preparation when FFmpeg is installed. Mocked network tests do not establish live platform compatibility.

The opt-in live benchmark and harness acceptance procedures are documented in [tests/README.md](tests/README.md). No verified live links or personal media are shipped.

## Dependencies

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - public media extraction
- [Scrapling](https://github.com/D4Vinci/Scrapling) - public web fetching and parsing
- [FFmpeg](https://ffmpeg.org/) - media processing
- [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) - optional local transcription
- [Agent Skills](https://agentskills.io/) - portable skill format

## License

ReelStash is available under the [MIT License](LICENSE). Upstream dependencies retain their respective licenses and are not vendored.
