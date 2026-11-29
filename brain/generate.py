"""Generate text from a trained QUBIT prototype checkpoint."""
import argparse
import json
from pathlib import Path

import torch

from brain.model import QubitTransformer
from brain.tokenizer import CharTokenizer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="brain/artifacts/qubit_brain.pt")
    parser.add_argument("--prompt", default="QUBIT AI")
    parser.add_argument("--tokens", type=int, default=200)
    args = parser.parse_args()
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    cfg = checkpoint["config"]
    tokenizer = CharTokenizer.load(Path(args.checkpoint).with_name("tokenizer.json"))
    model = QubitTransformer(checkpoint["vocab_size"], cfg["d_model"], cfg["n_heads"], cfg["n_layers"], cfg["max_seq_len"], cfg["dropout"])
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    ids = tokenizer.encode(args.prompt)
    if not ids:
        ids = [0]
    x = torch.tensor([ids[-cfg["max_seq_len"]:]], dtype=torch.long)
    generated = list(x[0].tolist())
    with torch.no_grad():
        for _ in range(args.tokens):
            context = torch.tensor([generated[-cfg["max_seq_len"]:]], dtype=torch.long)
            probs = torch.softmax(model(context)[0, -1], dim=-1)
            next_id = int(torch.multinomial(probs, num_samples=1).item())
            generated.append(next_id)
    print(tokenizer.decode(generated))


if __name__ == "__main__":
    main()
