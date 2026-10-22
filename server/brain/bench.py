"""python3 -m server.brain.bench [--live --output PATH]. Mặc định không gọi API."""
import argparse
import hashlib
import json
import subprocess
import urllib.request
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from .costs import estimate
from .providers import ProviderError, Usage, stream, NoRedirect

ROOT = Path(__file__).resolve().parents[2]
PROMPT = "Trên ảnh có lỗi gì? Trả lời ngắn gọn bằng tiếng Việt, tối đa hai câu."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    config_bytes = (ROOT / "config/brain.json").read_bytes()
    config = json.loads(config_bytes)
    if not args.live:
        print(json.dumps({"live": False, "models": config["models"], "calls": 3,
                          "max_tokens": 160, "budget_vnd": 1000}, ensure_ascii=False, indent=2))
        return
    if args.output is None:
        parser.error("--live cần --output; file phải mới để không ghi đè bằng chứng")
    target = args.output.resolve()
    if not target.is_relative_to(ROOT / "server/brain"):
        parser.error("Output chỉ được nằm trong server/brain/")
    # Mở độc quyền TRƯỚC mạng, ngăn chạy lại cùng file bằng chứng.
    with target.open("x") as out:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(config["pricing_url"], timeout=20) as response:
            pricing = json.load(response)
        fixture = ROOT / "tests/fixtures/terminal-error.jpg"
        image = fixture.read_bytes()
        if len(image) > 500_000:
            raise ValueError("Fixture vượt giới hạn spike")
        rates = []
        for model in config["models"]:
            group = next(g for g in pricing["groups"] if g["name"] == model["group"])
            rates.append(next(m for m in group["models"] if m["name"] == model["model"]))
        # Khoản dự phòng rất rộng cho fixture nhỏ, không phải tokenizer/hoá đơn.
        reserve = sum(Decimal(estimate(Usage(20_000, 160), rate,
                      adjustment=m["adjustment"], credit_to_vnd=config["credit_to_vnd"])["vnd"])
                      for m, rate in zip(config["models"], rates))
        if reserve > 1000:
            raise ValueError("Giá mới vượt ngân sách T1.3")
        report = {"started_at": subprocess.check_output(["date", "-Is"], text=True).strip(),
                  "pricing_version": pricing["pricing_version"], "pricing_source": config["pricing_url"],
                  "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
                  "fixture_sha256": hashlib.sha256(image).hexdigest(), "max_tokens": 160,
                  "reserve_estimate_vnd": str(reserve), "usage_reconciled": False, "results": []}

        def save():
            out.seek(0)
            json.dump(report, out, ensure_ascii=False, indent=2)
            out.truncate()
            out.flush()

        save()
        for m, rate in zip(config["models"], rates):
            row = {**m, "rate": {k: rate.get(k) for k in
                   ("input", "completion", "cacheRead", "cacheWrite", "quotaType")},
                   "started_at": subprocess.check_output(["date", "-Is"], text=True).strip(),
                   "state": "started", "first_text_s": None, "total_s": None,
                   "usage": None, "cost": None}
            report["results"].append(row)
            save()
            usage = None
            try:
                for event in stream(m["protocol"], m["model"], PROMPT, image=image):
                    if event.kind == "text" and row["first_text_s"] is None:
                        row["first_text_s"] = event.elapsed_s
                    elif event.kind == "usage":
                        usage = event.usage
                    elif event.kind == "done":
                        row["total_s"] = event.elapsed_s
                row["state"] = "complete" if usage else "missing_usage"
            except ProviderError as error:
                row["state"] = "error"
                row["error"] = str(error)
            if usage is not None:
                row["usage"] = asdict(usage)
                row["cost"] = estimate(usage, rate, adjustment=m["adjustment"],
                                       credit_to_vnd=config["credit_to_vnd"])
            save()
            print(json.dumps(row, ensure_ascii=False), flush=True)
            if row["state"] != "complete" or row["cost"] is None:
                break  # Không tự retry hay tiếp tục tiêu tiền khi usage không rõ.


if __name__ == "__main__":
    main()
