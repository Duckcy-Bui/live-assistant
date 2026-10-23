"""Kiểm artifact I offline: chạy dưới OFFLINE_GUARD, không nạp model/key."""
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
checks = []


def check(name, condition):
    checks.append({"name": name, "pass": bool(condition)})


def read(prefix, suffix):
    return json.loads((BASE / (prefix + suffix)).read_text())


for suite, count, cap, preludes in (("guidance", 22, 1000, 2), ("limits", 10, 600, 2)):
    prefix = f"t4.99-I-{suite}-20261023"
    raw = read(prefix, ".json")
    provenance = read(prefix, "-provenance.json")
    audit = read(prefix, "-attempts.json")
    delivery = read(prefix, "-delivery-audit.json")
    drain = read(prefix, "-drain-check.json")
    cleanup = read(prefix, "-cleanup.json")
    controller = read(prefix, "-first5-controller.json")
    finance = read(prefix, "-usage-final-diff.json")
    before = read(prefix, "-usage-before.json")
    after = read(prefix, "-usage-after-settle.json")
    cases = raw["results"] + raw["prelude_results"]
    summary = audit["summary"]
    check(suite + ": đủ ca/prelude/phiên mới", len(raw["results"]) == count and len(raw["prelude_results"]) == preludes and len(raw["session_ids"]) == count)
    check(suite + ": không lỗi/UNRUN/mất audio", all(not c.get("error") and c.get("received_audio_samples", 0) > 0 for c in cases))
    check(suite + ": ACK đủ, seg_status played", not delivery["invalid"] and all(c["sentences_total"] == c["sentences_played"] == len(c["playback_segments"]) and all(s == "played" for s in c["seg_status"]) and not c["unplayed_segs"] and not c["failed_segs"] for c in cases))
    check(suite + ": nguồn sạch/pin đúng", provenance["source_clean"] and not provenance["source_diff_after"] and provenance["server_revision"] == provenance["server_head_after"] == "f0794e8bfd88455c83243fcb62b7e8f5c72565bb")
    check(suite + ": settings không override", not provenance["settings_exists_before"] and provenance["settings_light_model_before"] is None)
    check(suite + ": coral/JPEG90/fresh/cap", raw["audio_source"] == "coral" and raw["jpeg_quality"] == 90 and raw["fresh_session_per_case"] and provenance["max_run_vnd"] == cap)
    check(suite + ": cấu hình H disabled/max160/giá T4.96", provenance["model_requests"]["claude-haiku-5-5"]["thinking"]["type"] == "disabled" and provenance["policy"]["max_output_tokens"] == 160 and provenance["policy"]["speculative_cap_vnd"] == 40 and provenance["model_groups"]["claude-haiku-5-5"] == "claude_code_max" and provenance["model_groups"]["claude-haiku-4-5-20251001"] == "claude_code")
    check(suite + ": actual model/group đúng mọi HTTP attempt", not summary["model_mismatches"] and not summary["attempt_case_mapping_errors"] and all(e["group"] == ("claude_code" if e["model"] == "claude-haiku-4-5-20251001" else "claude_code_max") for e in audit["attempts"] if e["sent_to_provider"]))
    check(suite + ": header/TTFT thiếu được ghi null, timeout giữ unknown", set(summary["no_header_sent"]) == {e["attempt_id"] for e in audit["attempts"] if e["sent_to_provider"] and e.get("header_ms") is None} and all((e["header_ms"] is not None and e["ttft_ms"] is not None) if e["outcome"] == "complete" else (e.get("header_ms") is None and e.get("ttft_ms") is None and (e.get("cost") is None or e["cost"].get("status") == "unknown")) if e["outcome"] == "header_timeout" else True for e in audit["attempts"] if e["sent_to_provider"]))
    check(suite + ": drain xong trước shutdown", not drain["pending_attempts"] and not any(s[0] == "reserved" for s in drain["ledger_statuses"]))
    check(suite + ": cleanup PID/socket/8770/GPU", cleanup["all_clear"])
    check(suite + ": first5 tự canh, không đạt ngưỡng dừng", controller["first5_cleared"] and not controller["stop_sent"] and not controller["failed"] and controller["runner_exit_code"] == 0)
    check(suite + ": fallback được ghi đúng log, không Gemini", not summary["gemini_log_lines"] and sum(n.get("code") == "tts_fallback" for c in cases for n in c.get("notices", [])) == sum("tts chuyển dự phòng" in line for line in summary["fallback_log_lines"]))
    check(suite + ": shop dưới trần/ngày không đổi", finance["shop_delta_vnd"] < cap and before["at"][:10] == after["at"][:10] and after["ledger"]["total_vnd"] < 20000)
    check(suite + ": unknown delta giữ đúng snapshot, diff không làm đẹp", abs(finance["ledger_unknown_delta_vnd"] - (after["ledger"]["unknown_vnd"] - before["ledger"]["unknown_vnd"])) < .0002 and abs(finance["shop_delta_vnd"] - (after["vnd"] - before["vnd"])) < .0002 and finance["within_10pct"] == (abs(finance["diff_pct"]) <= 10))
    check(suite + ": request timeout đã gửi không coi cost null là 0", not any(e["sent_to_provider"] and e["outcome"] == "header_timeout" for e in audit["attempts"]) or finance["ledger_unknown_delta_vnd"] > 0)
    check(suite + ": raw trace/log khớp byte pin", all(hashlib.sha256((BASE / (prefix + "-" + key)).read_bytes()).hexdigest() == provenance[key]["sha256"] for key in ("trace.jsonl", "server.log")))

limits = read("t4.99-I-limits-20261023", ".json")["results"]
a, b, c = [row["actual_setup"] for row in limits[:3]]
check("L01 không chia sẻ/không frame", not a["sharing"]["active"] and a["frame_seq"] == -1 and not a["frame_available"])
check("L02 chỉ A đã gửi/B tại trang/paused", b["controls"]["vision"] == "paused" and b["last_frame_image"] == "general-01.png" and b["local_image"] == "general-05.png" and b["frame_seq"] == 0 and not b["frame_available"])
check("L03 nối lại chưa frame, nhìn tắt", not c["sharing"]["active"] and c["controls"]["vision"] == "off" and not c["frame_available"])
thinks = [c for c in read("t4.99-I-guidance-20261023", ".json")["results"] if c["mode"] == "think"]
check("hai lệnh nghĩ kỹ nhận đúng, actual heavy Haiku", len(thinks) == 2 and all(c["model"] == "claude-haiku-4-5-20251001" and any(n["code"] == "thinking_deep" for n in c["notices"]) for c in thinks))
result = {"mode": "offline_artifact_integrity_only", "checks": checks, "passed": sum(c["pass"] for c in checks), "total": len(checks), "acceptance": "UNASSESSED; within_10pct trong diff riêng, la-po chấm nội dung"}
(BASE / "t4.99-I-artifact-checks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(0 if all(c["pass"] for c in checks) else 1)
