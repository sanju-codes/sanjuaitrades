# QUBIT Video AI — Architecture v1.0

**Status:** architecture and repository scaffold only. No video model is trained or deployed yet.

## Goal

Add a modular video subsystem to QUBIT AI for:
1. Video understanding: inspect uploaded video, sample frames, detect scenes/events, transcribe speech, answer questions with timestamps.
2. Video generation: text-to-video and image-to-video through pluggable model backends.
3. Video editing: trim, concatenate, resize, transcode, extract audio, create subtitles and export edited media.
4. Audio intelligence: speech-to-text, text-to-speech/dubbing adapters and audio/video alignment.

## High-level architecture

```text
QUBIT Web / Chat UI
        |
        v
Video API (upload, validate, create job, status, result)
        |
        v
Job Queue / Worker Scheduler
        |
        +--> Ingest & Media Probe (FFprobe / FFmpeg)
        |
        +--> Understanding Worker
        |      +--> Frame sampler / scene detector
        |      +--> Vision-language model adapter
        |      +--> Speech transcription adapter
        |      +--> Timestamped event index
        |
        +--> Generation Worker
        |      +--> Text-to-video adapter
        |      +--> Image-to-video adapter
        |      +--> Model-specific resource checks
        |
        +--> Editing Worker
        |      +--> FFmpeg operations
        |      +--> Subtitle / audio track composition
        |
        v
Private Object Storage + Metadata DB
        |
        v
QUBIT Brain (reasoning, user instructions, summaries, retrieval)
```

## Repository layout target

```text
video_ai/
  __init__.py
  config.json
  api/                 # upload, job creation and status endpoints
  core/                # job schema, validation, orchestration
  ingest/              # ffprobe, ffmpeg, frame/audio extraction
  understanding/       # scene, object, action and video QA adapters
  generation/          # text-to-video and image-to-video adapters
  editing/             # trim, merge, subtitles, transcode
  audio/               # transcription, speech and dubbing adapters
  storage/             # private object-storage interface
  workers/             # asynchronous task workers
  tests/
docs/
  QUBIT_VIDEO_AI_ARCHITECTURE.md
```

## Model strategy

### Understanding
Use a pluggable vision-language adapter. Qwen2.5-VL is a candidate because its model documentation describes video input, temporal sampling and event localization. Start with frame sampling and short clips; long-video support must be benchmarked on the actual deployment hardware.

### Generation
Keep generation behind an adapter interface. Wan family models are candidates for text-to-video and image-to-video experiments. Their official repository documents multiple generation/editing tasks, but the larger checkpoints need substantial GPU memory. Do not download model weights into GitHub or assume a free Colab GPU is always available.

### Editing
Use FFmpeg/FFprobe for deterministic media operations. These are processing tools, not generative AI models.

### Audio
Add a speech-to-text adapter first; add TTS/dubbing only after the video ingest and export pipeline is stable.

Model choice is provisional. Before deployment, verify each model's current license, commercial-use terms, hardware requirements and model-card restrictions.

## Job lifecycle

`created -> validating -> queued -> processing -> completed | failed | cancelled`

Every job should have:
- opaque job ID, owner ID and operation type
- input object reference (never a public raw filesystem path)
- requested settings and model adapter
- progress, timestamps, error code and retry count
- output object references and expiry policy

## API contract (planned)

- `POST /api/video/jobs` — create an analysis, generation or editing job
- `GET /api/video/jobs/{job_id}` — status and progress
- `GET /api/video/jobs/{job_id}/result` — result metadata and signed download URL
- `DELETE /api/video/jobs/{job_id}` — cancel a queued/running job where supported

This is a planned contract, not a live API.

## Storage and privacy

- GitHub is for source code, not user video uploads or model checkpoints.
- Store uploads and outputs in private object storage (for example, an S3-compatible service); issue short-lived signed URLs.
- Keep metadata in a database; never expose bucket credentials or permanent public upload URLs.
- Enforce file-size, duration, format, codec and user-quota limits.
- Scan/validate media before processing; sandbox FFmpeg and model workers; restrict network and filesystem access.
- Delete temporary extracted frames/audio after the job retention period.
- Never train on user-uploaded videos or conversations without explicit opt-in, rights checks and privacy review.

## Free-first rollout

1. **Phase V1-A — media foundation:** validate files, probe metadata, extract thumbnails/frames/audio, basic FFmpeg trim/merge/export. CPU-friendly; no GPU required.
2. **Phase V1-B — understanding:** timestamped transcription + sampled-frame summaries using a small/quantized vision-language model when a suitable GPU is available.
3. **Phase V1-C — generation adapter:** connect a compatible open-weight model in a separate GPU worker; start with short low-resolution experiments. Free GPU availability is not guaranteed.
4. **Phase V1-D — editing intelligence:** natural-language edit plans converted to safe FFmpeg commands, with preview and user confirmation before export.
5. **Phase V1-E — product integration:** connect job API, private storage and progress UI to QUBIT chat.

## Acceptance tests

- Reject unsupported, oversized and malformed media safely.
- Correctly report duration, resolution, frame rate and audio presence.
- Extract selected frames with timestamps.
- Preserve input media; write outputs to a separate destination.
- Return job status and structured errors.
- Ensure one user's media cannot be accessed by another user.
- Run without a GPU for the media-foundation phase.

## Non-goals for this scaffold

- No claim that QUBIT has generated or understood a video yet.
- No automatic user-data training.
- No always-on free GPU promise.
- No model weights committed to this repository.
