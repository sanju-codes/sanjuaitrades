# QUBIT AI Brain — Phase 1

## Goal
Build a transparent, reproducible, tiny decoder-only Transformer prototype and a training pipeline. This proves that QUBIT can own and train a small neural language model. It is not yet a ChatGPT-class model.

## Repository map

- `brain/model.py`: causal decoder-only Transformer implemented in PyTorch.
- `brain/tokenizer.py`: character tokenizer for the educational prototype.
- `brain/train.py`: training, validation, gradient clipping, and checkpoint export.
- `brain/generate.py`: sample text generation from a saved checkpoint.
- `brain/config.json`: reproducible hyperparameters.
- `brain/data/sample.txt`: tiny demonstration corpus only.
- `brain/artifacts/`: local checkpoints and tokenizer output (git-ignored).

## Run on free compute

### Google Colab (recommended for a free GPU when available)
1. Open a new notebook at https://colab.research.google.com/.
2. Select Runtime → Change runtime type → T4 GPU if the free tier offers one. Availability and quotas vary; do not assume a GPU is always available.
3. Clone this repository in a notebook cell:

   `!git clone https://github.com/sanju-codes/sanjuaitrades.git`

4. Change into the repository directory and install dependencies:

   `%cd sanjuaitrades`

   `!pip install -r requirements-brain.txt`

5. Train a short smoke run:

   `!python -m brain.train --steps 30`

6. Generate a sample:

   `!python -m brain.generate --prompt "QUBIT AI" --tokens 120`

The first run is intentionally small. The included sample text is only a smoke-test corpus; it cannot teach broad knowledge or useful reasoning. Replace it only with appropriately licensed, quality-checked data before meaningful experiments.

## Local CPU smoke run

Install Python 3.10+ and PyTorch, then run:

```bash
pip install -r requirements-brain.txt
python -m brain.train --steps 10
python -m brain.generate --prompt "QUBIT AI" --tokens 80
```

A CPU run may be slow. Lower `max_seq_len`, `d_model`, `n_layers`, and `batch_size` in the config if memory is limited.

## Data and checkpoint policy

- Do not commit model weights, user uploads, private conversations, API keys, or personal data.
- Checkpoints are written to `brain/artifacts/` and ignored by Git.
- Keep dataset source, license, collection date, filtering, and preprocessing notes with any future training dataset.
- Never automatically train on raw user conversations. Require explicit consent, privacy filtering, review, and evaluation.

## Known limitations

- Character-level tokenization is inefficient and has a small vocabulary.
- The demo corpus is tiny and repetitive; output quality will be poor and may be incoherent.
- No instruction tuning, retrieval, multimodal support, distributed training, or production serving is included in Phase 1.
- GitHub Actions can check Python syntax but does not provide a persistent GPU training service.

## Next phase
Replace the character tokenizer and tiny demo corpus with a documented subword tokenizer and a carefully licensed dataset; add robust evaluation before scaling model size.
