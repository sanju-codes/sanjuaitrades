# QUBIT AI

**Beyond Classical Intelligence.**

QUBIT AI is being developed as an independent AI platform with its own trainable neural-network brain. The long-term direction is to own the model, inference, memory, evaluation and training pipeline instead of depending on external AI APIs as the core intelligence.

## Current status

- QUBIT AI web interface exists as an early MVP.
- Phase 1 own-brain prototype has been added: a small decoder-only Transformer implemented in PyTorch.
- Character tokenizer, sample training corpus, training/validation loop, checkpoint export and text generation are included.
- A free Google Colab notebook is provided for a first experiment. Free GPU access is subject to availability and quotas.
- The experimental brain is **not yet connected to the public web chat interface**.
- QUBIT Video AI architecture scaffold has been added for video understanding, generation, editing and audio workflows. **No video model is trained or deployed yet.**

The Phase 1 language model is an educational prototype, not a ChatGPT-class assistant. The tiny included corpus only verifies that the training pipeline works; it does not provide broad knowledge or reliable reasoning.

## QUBIT Video AI

Architecture: [QUBIT Video AI Architecture v1.0](docs/QUBIT_VIDEO_AI_ARCHITECTURE.md)

Initial package:
- `video_ai/__init__.py`
- `video_ai/config.json`

Planned capabilities:
1. Video upload, validation, metadata probing and frame/audio extraction.
2. Video understanding with timestamped summaries and question answering.
3. Text-to-video and image-to-video through optional model adapters.
4. Editing operations such as trim, merge, subtitles and export.
5. Audio transcription and, later, dubbing.

The current files are an architecture/configuration scaffold only. The API, workers, model adapters, storage and UI integration still need to be implemented. GitHub is source control, not a persistent GPU host. Video generation models can require substantial GPU memory; free GPU availability is not guaranteed.

## Phase 1: run the QUBIT Brain

### Easiest route: Google Colab

1. Open the notebook: [QUBIT Brain — Free Colab](https://colab.research.google.com/github/sanju-codes/sanjuaitrades/blob/main/notebooks/QUBIT_Brain_Free_Colab.ipynb).
2. In Colab, select **Runtime → Change runtime type → T4 GPU** if a free GPU is offered. GPU availability and quotas are not guaranteed.
3. Run the notebook cells from top to bottom.
4. The training cell creates a checkpoint under `brain/artifacts/` in the Colab runtime.
5. The final cell generates sample text from that checkpoint.

### Run locally (CPU or CUDA)

Install Python 3.10+ and PyTorch, then run:

```bash
pip install -r requirements-brain.txt
python -m brain.train --steps 10
python -m brain.generate --prompt "QUBIT AI" --tokens 80
```

A CPU run may be slow. Lower model dimensions, sequence length and batch size in `brain/config.json` if memory is limited.

## Repository structure

```text
brain/
  model.py
  tokenizer.py
  train.py
  generate.py
  config.json
  data/sample.txt
  artifacts/              # local model outputs (git-ignored)
video_ai/
  __init__.py
  config.json              # initial video pipeline configuration
docs/
  QUBIT_BRAIN_PHASE1.md
  QUBIT_VIDEO_AI_ARCHITECTURE.md
notebooks/
  QUBIT_Brain_Free_Colab.ipynb
requirements-brain.txt
```

## Architecture direction

1. **QUBIT Foundation Model:** own model weights and tokenizer; begin with a small Transformer, then evaluate suitable open-weight base models for larger-scale fine-tuning.
2. **QUBIT Inference:** serve the selected model on compute that we control.
3. **QUBIT Memory:** separate conversation memory and retrieval knowledge base, with privacy controls.
4. **QUBIT Learning:** curated datasets, supervised fine-tuning, evaluation and versioned checkpoints.
5. **QUBIT Video AI:** modular ingest, understanding, generation, editing and audio workers connected to QUBIT Brain.
6. **QUBIT Tools:** search, code execution and document workflows with explicit permissions and sandboxing.

## Free compute reality

GitHub stores source code and runs lightweight syntax checks; it is not a persistent GPU training server. Google Colab's free GPU is best-effort and may be unavailable or time-limited. For larger models, video generation or always-on inference, a dedicated GPU server will eventually be needed. Do not commit model checkpoints, private datasets, user uploads, secrets or personal conversations to Git.

## Data and safety rules

- Use only datasets with documented legal permission and licensing.
- Never automatically train on raw user conversations or uploaded videos. Require explicit consent, rights checks, privacy filtering, human review and evaluation.
- Keep model checkpoints and uploaded media in private storage, not Git.
- Track dataset source, license, collection date, filtering and preprocessing for every future training dataset.
- Evaluate new models before promoting them to production; keep rollback checkpoints.
- Validate media, enforce file and duration limits, isolate processing workers and use private object storage with expiring access links.

## Phase 1 limitations

- Character-level tokenization is inefficient.
- The included corpus is intentionally tiny and repetitive.
- Output quality will be poor and may be incoherent.
- No instruction tuning, retrieval, multimodal model, distributed training or production inference service is included yet.
- The own-brain prototype is not currently wired into the website chat UI.
- Video AI currently has architecture/configuration only; no video processing or generation feature is live.

## Next milestones

1. Run and validate the Phase 1 training pipeline.
2. Add a subword tokenizer and licensed, curated training data.
3. Add evaluation benchmarks and reproducible experiment tracking.
4. Build the Video AI media foundation: validation, FFprobe/FFmpeg metadata and frame/audio extraction.
5. Add video understanding and generation adapters on suitable compute.
6. Build model-serving APIs and connect the modules to the QUBIT website.
7. Add memory, retrieval and tools.

## License

No license has been specified. All rights remain with the repository owner unless a license is added.
