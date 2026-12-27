# Entry format

One Markdown file per source by default. Write the complete Markdown file directly using the agent’s file tools. Update the index with a relative link and matching metadata.

## Metadata

- `title`: specific, at most 120 characters.
- `description`: 1–2 searchable sentences, at most 320 characters. Include the problem solved, technique and practical applications. Avoid generic summaries.
- `tags`: normalized topics, technologies, use cases.
- `tools`: actual named tools, not guessed names.
- `coverage`: native-video (agent actually watched video), sampled-video (agent actually viewed frames), audio, images, text, or partial. State missing audio, frames, slides, thread replies or unverified details in the body even when a valid coverage type applies. Use partial when important requested content is unavailable.
- `source`, `canonical_source`, `id`, `platform`, `saved_at`: copy from the extraction manifest (`id` = `source_id`); set `saved_at` to the current ISO 8601 date/time.

The frontmatter uses JSON-encoded values, a valid YAML subset. Preserve that syntax when editing manually. Use the header to rebuild the index without reading full entries. Never include secrets, cookies or expiring CDN links.

## Example header (illustrative)

```yaml
---
id: "source-id-from-manifest"
title: "Motion tutorial"
description: "React animation techniques for landing pages."
tags: ["react", "animation"]
tools: ["Motion"]
source: "https://example.com/tutorial"
canonical_source: "https://example.com/tutorial"
platform: "web"
coverage: "text"
saved_at: "2026-12-27T00:00:00Z"
---
```

Add a level-one title after the header. In `INDEX.md`, add one row per entry using its relative path, description, tags/tools and coverage. Escape pipe characters in table cells. Do not add fictional example entries to the real library.

## Required body headings

```markdown
## Summary
What the source demonstrates or argues, in your own words.

## Tools and links
| Tool | Role | Official link | Evidence / verification |
| --- | --- | --- | --- |
| Tool name | What it does | URL or unverified | Observed at 00:12; link checked / not checked |

## Evidence and timeline
- 00:00–00:05 [visual]: observed action, interface, or result.
- 00:05–00:12 [speech/caption]: paraphrase of explanation.
- [text]: specific claim in post/article.
- [inference]: plausible interpretation, not a demonstrated fact.

## Workflow
1. Prerequisites and inputs.
2. Reproduction steps in logical order.
3. Settings or short code snippets only when actually supported by evidence.
4. Identify any inferred steps and missing information.

## Use cases and limitations
Where this fits, when to avoid it, known trade-offs, license/cost if verified.

## Verification
- Source: original public URL or local filename.
- Evidence: native video or sampled frame count/range, captions/transcription, images, text.
- Missing evidence: audio not understood, fast cuts not captured, missing slides, etc.
- Link verification: checked date and method, or unverified.
- Uncertainty: unresolved tool names, inferred workflow, stale claims.
```

For text-only content omit timestamps and cite paragraphs or sections instead. If no tools are identified, explicitly say so. Do not fill missing facts with guesses. A useful entry can be short; prioritize practical knowledge over length. The user can optionally keep supporting screenshots in a separate `assets/` directory, but default storage is Markdown only.
