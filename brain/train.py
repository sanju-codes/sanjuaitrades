"""Train the QUBIT character-level Transformer prototype (CPU or CUDA)."""
import argparse
import json
import random
from pathlib import Path

import torch
import torch.nn.functional as F

from brain.model import QubitTransformer
from brain.tokenizer import CharTokenizer


def get_batch(data, batch_size, seq_len, device):
    if len(data) <= seq_len:
        raise ValueError("Dataset is too small for the configured sequence length")
    starts = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i:i + seq_len] for i in starts])
    y = torch.stack([data[i + 1:i + seq_len + 1] for i in starts])
    return x.to(device), y.to(device)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="brain/config.json")
    parser.add_argument("--dataset", default=None)
    parser.add_argument("--steps", type=int, default=None)
    args = parser.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    dataset_path = Path(args.dataset or cfg["dataset"])
    text = dataset_path.read_text(encoding="utf-8")
    tokenizer = CharTokenizer.from_text(text)
    tokens = torch.tensor(tokenizer.encode(text), dtype=torch.long)
    split = max(2, int(0.9 * len(tokens)))
    train_data, val_data = tokens[:split], tokens[split:]
    if len(val_data) <= cfg["max_seq_len"]:
        # Tiny demo datasets may not contain enough held-out tokens.
        val_data = train_data
    random.seed(cfg["seed"])
    torch.manual_seed(cfg["seed"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = QubitTransformer(
        tokenizer.vocab_size, cfg["d_model"], cfg["n_heads"], cfg["n_layers"],
        cfg["max_seq_len"], cfg["dropout"]
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg["learning_rate"])
    steps = args.steps or cfg["steps"]
    out = Path(cfg["output_dir"])
    out.mkdir(parents=True, exist_ok=True)
    tokenizer.save(out / "tokenizer.json")

    for step in range(1, steps + 1):
        model.train()
        xb, yb = get_batch(train_data, cfg["batch_size"], cfg["max_seq_len"], device)
        logits = model(xb)
        loss = F.cross_entropy(logits.reshape(-1, tokenizer.vocab_size), yb.reshape(-1))
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step == 1 or step % cfg["eval_interval"] == 0 or step == steps:
            model.eval()
            with torch.no_grad():
                vx, vy = get_batch(val_data, cfg["batch_size"], cfg["max_seq_len"], device)
                val_loss = F.cross_entropy(model(vx).reshape(-1, tokenizer.vocab_size), vy.reshape(-1))
            print(f"step={step}/{steps} train_loss={loss.item():.4f} val_loss={val_loss.item():.4f} device={device}")

    torch.save({"model_state": model.state_dict(), "config": cfg, "vocab_size": tokenizer.vocab_size}, out / "qubit_brain.pt")
    print(f"Saved prototype checkpoint to {out / 'qubit_brain.pt'}")
    print("NOTE: This character-level demo is an educational prototype, not a capable general-purpose assistant.")


if __name__ == "__main__":
    main()
