"""A transparent character tokenizer for the first educational prototype."""
import json
from pathlib import Path


class CharTokenizer:
    def __init__(self, characters):
        self.characters = sorted(set(characters))
        self.stoi = {ch: i for i, ch in enumerate(self.characters)}
        self.itos = {i: ch for ch, i in self.stoi.items()}

    @classmethod
    def from_text(cls, text):
        if not text:
            raise ValueError("Training text is empty")
        return cls(text)

    @property
    def vocab_size(self):
        return len(self.characters)

    def encode(self, text):
        # Unknown characters are skipped in this minimal prototype.
        return [self.stoi[ch] for ch in text if ch in self.stoi]

    def decode(self, ids):
        return "".join(self.itos[int(i)] for i in ids)

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps({"characters": self.characters}, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["characters"])
