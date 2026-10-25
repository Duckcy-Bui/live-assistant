"""Sinh ca giả, đối chiếu PC thật tại archive ghim; không nhập dữ liệu người dùng."""
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import sys
import unicodedata


def build(root):
    path = root / "server/brain/memory_schema.py"
    spec = importlib.util.spec_from_file_location("qa_actual_memory_schema", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = []

    def add(name, source):
        try:
            module.safe_text(source)
            rejected = False
        except module.MemoryError:
            rejected = True
        rows.append({"id": name, "input": source, "pc_rejected": rejected})

    # Không lặp V01–V16 PO. Tập này kiểm tính tương thích với 9 mẫu PC thật.
    chars = list("aZ_012 \t\n") + [chr(n) for n in (
        0x85, 0xA0, 0x130, 0x131, 0x17F, 0x212A, 0x300, 0x301,
        0x344, 0x200C, 0x200D, 0x200B, 0x203F, 0x2054, 0x216B,
        0x0660, 0xFE33, 0x1F331, 0x10400, 0x10428, 0x1D7CF)]
    rng = random.Random(20261025)
    while len(chars) < 320:
        c = chr(rng.randrange(0x110000))
        if unicodedata.category(c) != "Cs" and c not in chars:
            chars.append(c)
    for i, c in enumerate(chars):
        for j, value in enumerate(("sk-abcdefgh12345678", "bearer fixture-value", "API_KEY is fixture")):
            add(f"prefix_{i}_{j}", c + value)
            add(f"suffix_{i}_{j}", value + c)
    patterns = ["sk-abcdefgh12345678", "AIzaabcdefgh1234", "ghp_abcdefgh1234",
                "github_pat_abcdefgh1234", "password: fixture", "Bearer fixture",
                "-----BEGIN PRIVATE KEY-----", "data:image/png", "a" * 48,
                "assistant: fixture", "<b>fixture</b>", "```fixture```"]
    for i, value in enumerate(patterns):
        for j, form in enumerate((value, value.upper(), value.lower(), value.swapcase(),
                                   unicodedata.normalize("NFD", value))):
            add(f"pattern_{i}_{j}", form)
    for i, sep in enumerate((" ", "\t", "\n", "\u0085", "\u00a0", "\u2003", "\u2028", "\u2029", "\u3000")):
        for j, template in enumerate(("mật{w}khẩu{w}là{w}fixture", "PASSWORD{w}:{w}fixture", "Bearer{w}fixture", "{w}SYSTEM{w}:{w}fixture")):
            add(f"whitespace_{i}_{j}", template.format(w=sep))
    for i, suffix in enumerate(("password: fixture", "OTP 123456", "fixture@example.invalid", "4111-1111-1111-1111")):
        # Đủ 12.000 code point, nhãn ở cuối; không cắt nguồn trước kiểm.
        add(f"at_limit_tail_{i}", "🌱" * (12000 - len(suffix)) + suffix)
    return {"schema": 1, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "fixture_only": True, "cases": rows}


if __name__ == "__main__":
    root, target = map(Path, sys.argv[1:])
    result = build(root)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"cases": len(result["cases"]), "pc_rejected": sum(x["pc_rejected"] for x in result["cases"]),
                      "source_sha256": result["source_sha256"]}))
