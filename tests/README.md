# Testing ReelStash

## Offline tests

From the repository root:

```sh
python -m unittest discover -s tests -v
```

These tests mock network extractors and use a real generated two-second video with FFmpeg to test local extraction, and frame/audio preparation. No paid APIs or accounts are used. The generated media and notes are temporary test fixtures, not real AI analysis.

## Live anonymous benchmark

Install dependencies and use the managed Python interpreter from `setup.py --check`. Make a `urls.txt` file containing public links you are allowed to download, one per line. Include several Instagram reels, TikTok videos, X video and text posts, YouTube Shorts/full videos, and articles. Avoid private content, live streams, DRM and mass requests.

```sh
python tests/benchmark.py urls.txt --report benchmark-results.json --timeout 90
```

The script runs the actual fallback pipeline, deletes temporary media, and writes a JSON report with statuses, attempts, elapsed time and media details. It never loads credentials. Do not publish the report if the links are personal.

Count `video` as successful video acquisition only, not AI understanding. `partial` or `images` on a video URL is not a successful video result. Inspect text results for login walls and completeness. Test the same links again after upstream updates. A third extractor should only be considered if this benchmark demonstrates a meaningful coverage gap that cannot be resolved by updating the two existing tools.

## Harness acceptance test

1. Install the same skill in two agents with access to the same local library.
2. Send a permitted public video link or a local video file to agent A. Confirm it actually inspects video/frames and audio/captions, writes a useful note, reports limitations, and updates the index.
3. Ask agent B for tools related to that note. Confirm it reads descriptions first and only opens matching notes, citing the original source.
4. Send the same link again and verify no duplicate is created.
5. Send a restricted link and confirm the agent reports the failure without requesting credentials or claiming visual analysis.

## Release validation

The offline suite covers extraction routing and media preparation. Markdown capture and recall are agent workflows; verify them with the harness acceptance test above. The live platform benchmark, optional Whisper inference, and real harness acceptance tests could not be run there because the extractor/model dependencies were unavailable. Run them on the target machine before relying on anonymous platform coverage.
