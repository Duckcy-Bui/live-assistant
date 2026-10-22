"""Đo 8 lượt/model tuần tự, ngân sách riêng 300đ (la-lead cấp 22/10)."""
import argparse
from dataclasses import asdict
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import time
import urllib.request

from .bench import ROOT
from .costs import estimate
from .providers import NoRedirect, ProviderError, Usage, stream


def percentiles(values):
    if not values:
        return {"n": 0, "p50_s": None, "p90_s": None, "max_s": None}
    ordered = sorted(values)
    return {"n": len(values), "p50_s": statistics.median(values),
            "p90_s": ordered[math.ceil(len(values) * .9) - 1], "max_s": max(values)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--resume", action="store_true", help="Tiếp các mẫu CHƯA chạy; không gọi lại mẫu lỗi")
    parser.add_argument("--config", type=Path, default=ROOT / "config/brain.json")
    parser.add_argument("--budget-vnd", type=int, default=300)
    args = parser.parse_args()
    if not args.live:
        print("Kế hoạch: 8 lượt/model × 3 model, tuần tự xen kẽ, max_tokens=80, chỉ fixture, ≤300đ ước tính.")
        return
    if args.output is None or not args.output.resolve().is_relative_to(ROOT / "server/brain"):
        parser.error("Cần file output mới trong server/brain/")
    if not 1 <= args.budget_vnd <= 300 or not args.config.resolve().is_relative_to(ROOT / "config"):
        parser.error("Config phải trong config/; budget 1–300đ")
    config_data = args.config.read_bytes()
    config = json.loads(config_data)
    image = (ROOT / "tests/fixtures/terminal-error.jpg").read_bytes()
    with args.output.open("r+" if args.resume else "x+") as out:
        prior = json.load(out) if args.resume else None
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(config["pricing_url"], timeout=20) as response:
            pricing = json.load(response)
        rates, reserves = [], []
        for m in config["models"]:
            group = next(g for g in pricing["groups"] if g["name"] == m["group"])
            rate = next(r for r in group["models"] if r["name"] == m["model"])
            rates.append({k: rate.get(k) for k in ("input", "completion", "cacheRead", "cacheWrite", "quotaType")})
            conservative = {**rate, "input": max(rate["input"], rate.get("cacheWrite") or 0)}
            reserves.append(Decimal(estimate(Usage(2000, 80), conservative,
                            adjustment=m["adjustment"], credit_to_vnd=config["credit_to_vnd"])["vnd"]))
        if sum(reserves) * 8 > args.budget_vnd:
            raise ValueError("Giá mới vượt dự phòng được cấp; không gọi model")
        report = {"started_at": subprocess.check_output(["date", "-Is"], text=True).strip(),
                  "pricing_version": pricing["pricing_version"], "pricing_source": config["pricing_url"],
                  "config_sha256": hashlib.sha256(config_data).hexdigest(),
                  "group_evidence": config.get("group_evidence"),
                  "fixture_sha256": hashlib.sha256(image).hexdigest(), "max_tokens": 80,
                  "budget_vnd": args.budget_vnd, "planned_reserve_vnd": str(sum(reserves) * 8),
                  "usage_reconciled": False, "results": [], "summary": {}}
        if prior is not None:
            for key in ("config_sha256", "fixture_sha256", "pricing_version", "max_tokens", "budget_vnd"):
                if prior[key] != report[key]:
                    raise ValueError("Không resume bench khi config/fixture/giá đổi")
            expected = [(sample, m["model"]) for sample in range(1, 9) for m in config["models"]]
            seen = [(r["sample"], r["model"]) for r in prior["results"]]
            if seen != expected[:len(seen)] or any(r["state"] == "started" for r in prior["results"]):
                raise ValueError("Bench còn lượt không rõ kết quả hoặc sai thứ tự; cần đối soát")
            report = prior

        def save():
            out.seek(0); json.dump(report, out, ensure_ascii=False, indent=2); out.truncate(); out.flush()

        save()
        spent = Decimal(report.get("estimated_or_reserved_vnd", "0"))
        stop = False
        for sample in range(1, 9):
            for m, rate, reserve in zip(config["models"], rates, reserves):
                if any(r["sample"] == sample and r["model"] == m["model"] for r in report["results"]):
                    continue
                if spent + reserve > args.budget_vnd:
                    stop = True
                    break
                row = {**m, "sample": sample, "rate": rate, "state": "started",
                       "started_at": subprocess.check_output(["date", "-Is"], text=True).strip(),
                       "first_text_s": None, "total_s": None, "usage": None, "cost": None}
                report["results"].append(row); save()
                usage = None
                started = time.monotonic()
                try:
                    for event in stream(m["protocol"], m["model"],
                                        "Nêu lỗi trong ảnh bằng đúng một câu tiếng Việt ngắn, không quá 20 từ.",
                                        image=image, max_tokens=80, timeout_s=30):
                        if event.kind == "text" and row["first_text_s"] is None:
                            row["first_text_s"] = event.elapsed_s
                        elif event.kind == "usage":
                            usage = event.usage
                        elif event.kind == "done":
                            row["total_s"] = event.elapsed_s
                    row["state"] = "complete" if usage else "missing_usage"
                except ProviderError as e:
                    row["state"] = "error"; row["error"] = str(e)
                    row["error_elapsed_s"] = time.monotonic() - started
                if usage:
                    row["usage"] = asdict(usage)
                    row["cost"] = estimate(usage, rate, adjustment=m["adjustment"], credit_to_vnd=config["credit_to_vnd"])
                spent += Decimal(row["cost"]["vnd"]) if row["cost"] and row["state"] == "complete" else reserve
                report["estimated_or_reserved_vnd"] = str(spent)
                for item in config["models"]:
                    rows = [r for r in report["results"] if r["model"] == item["model"]]
                    report["summary"][item["model"]] = {
                        **percentiles([r["first_text_s"] for r in rows if r["first_text_s"] is not None]),
                        "attempts": len(rows), "errors": sum(r["state"] != "complete" for r in rows)}
                save()
                print(json.dumps({"model": m["model"], "sample": sample, "state": row["state"],
                                  "ttft_s": row["first_text_s"], "accounted_vnd": str(spent)}), flush=True)
                if "model_unavailable" in row.get("error", "") or row.get("error") in {"HTTP 401", "HTTP 403", "HTTP 404"}:
                    stop = True
                    break
                # Lượt lỗi giữ nguyên, tính trọn reserve; lượt kế tiếp là mẫu mới theo kế hoạch.
            if stop:
                break


if __name__ == "__main__":
    main()
