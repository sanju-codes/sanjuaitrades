# QUBIT AI

**Beyond Classical Intelligence.**

QUBIT AI is being developed as an independent AI platform with its own trainable neural-network brain. The long-term direction is to own the model, inference, memory, evaluation and training pipeline instead of depending on external AI APIs as the core intelligence.

## Current status

- QUBIT AI web interface exists as an early MVP.
- Phase 1 own-brain prototype has been added: a small decoder-only Transformer implemented in PyTorch.
- Character tokenizer, sample training corpus, training/validation loop, checkpoint export and text generation are included.
- A free Google Colab notebook is provided for a first experiment. Free GPU access is subject to availability and quotas.
- The experimental brain is **not yet connected to the public web chat interface**.

The Phase 1 model is an educational prototype, not a ChatGPT-class assistant. The tiny included corpus only verifies that the training pipeline works; it does not provide broad knowledge or reliable reasoning.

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

## Phase 1 repository structure

```text
brain/
  model.py             # causal decoder-only Transformer
  tokenizer.py         # simple character tokenizer
  train.py             # training, validation and checkpoint saving
  generate.py          # sample text generation
  config.json          # model and training configuration
  data/sample.txt      # tiny demo corpus
  artifacts/           # local model outputs (git-ignored)
docs/
  QUBIT_BRAIN_PHASE1.md
notebooks/
  QUBIT_Brain_Free_Colab.ipynb
requirements-brain.txt
```

## Architecture direction

1. **QUBIT Foundation Model:** own model weights and tokenizer; begin with a small Transformer, then evaluate suitable open-weight base models for larger-scale fine-tuning.
2. **QUBIT Inference:** serve the selected model on compute that we control.
3. **QUBIT Memory:** separate conversation memory and retrieval knowledge base, with privacy controls.
4. **QUBIT Learning:** curated datasets, supervised fine-tuning, evaluation and versioned checkpoints.
5. **QUBIT Tools:** search, code execution and document workflows with explicit permissions and sandboxing.

## Free compute reality

GitHub stores source code and runs lightweight syntax checks; it is not a persistent GPU training server. Google Colab's free GPU is best-effort and may be unavailable or time-limited. For larger models or always-on inference, a dedicated GPU server will eventually be needed. Do not commit model checkpoints, private datasets, user uploads, secrets or personal conversations to Git.

## Data and safety rules

- Use only datasets with documented legal permission and licensing.
- Never automatically train on raw user conversations. Require explicit consent, privacy filtering, human review and evaluation.
- Keep model checkpoints in `brain/artifacts/` or private model storage; this path is git-ignored.
- Track dataset source, license, collection date, filtering and preprocessing for every future training dataset.
- Evaluate a new model before promoting it to production; keep rollback checkpoints.

## Phase 1 limitations

- Character-level tokenization is inefficient.
- The included corpus is intentionally tiny and repetitive.
- Output quality will be poor and may be incoherent.
- No instruction tuning, retrieval, multimodal model, distributed training or production inference service is included yet.
- The own-brain prototype is not currently wired into the website chat UI.

## Next milestones

1. Run and validate the Phase 1 training pipeline.
2. Add a subword tokenizer and licensed, curated training data.
3. Add evaluation benchmarks and reproducible experiment tracking.
4. Fine-tune a suitable open-weight model using free/available GPU compute where possible.
5. Build a model-serving API and connect it to the QUBIT website.
6. Add memory, retrieval, tools and multimodal capabilities.

## License

No license has been specified. All rights remain with the repository owner unless a license is added.
