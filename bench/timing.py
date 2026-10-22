"""Đọc trace đã ghép theo lượt; tính L-21/L-14b, không gọi API hay ghi payload."""
import argparse
import json
import math
from pathlib import Path

from bench.metrics import summarize_ms

MILESTONES = ("speech_end_ms", "turn_final_ms", "llm_first_text_ms",
              "tts_first_byte_ms", "playback_start_ms")


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def nonnegative(value):
    return number(value) and value >= 0


def ping_calibration(client_sent_ms, server_received_ms, server_sent_ms, client_received_ms):
    """Offset server-minus-client; RTT/2 là bound nếu hai đường truyền bất đối xứng."""
    if not all(number(x) for x in (client_sent_ms, server_received_ms, server_sent_ms, client_received_ms)):
        raise ValueError("Ping phải có 4 mốc hữu hạn")
    rtt = client_received_ms - client_sent_ms - (server_sent_ms - server_received_ms)
    if client_received_ms < client_sent_ms or server_sent_ms < server_received_ms or rtt < 0:
        raise ValueError("Thứ tự mốc ping không hợp lệ")
    return dict(server_minus_client_ms=((server_received_ms - client_sent_ms) +
                                       (server_sent_ms - client_received_ms)) / 2,
                network_rtt_ms=rtt, uncertainty_ms=rtt / 2)


def playback_to_server(client_playback_ms, calibration):
    if not number(client_playback_ms) or not number(calibration.get("server_minus_client_ms")):
        raise ValueError("Thiếu playback/offset hợp lệ")
    return client_playback_ms + calibration["server_minus_client_ms"]


def assess_turn(row, target_ms=6000):
    """Một row có mốc server; giữ riêng đo roundtrip và ước tính browser latency.

    `eligible_for_measured_check` chỉ khi đã đo roundtrip, có calibration thiết bị
    khớp và `conditions_match` (cùng processing AEC/NS/AGC của phiên đo).
    """
    if not nonnegative(target_ms):
        raise ValueError("Ngưỡng phải hữu hạn và không âm")
    result = dict(measurement="unavailable", perceived_latency_ms=None, latency_from_speech_end_ms=None,
                  device_roundtrip_ms=None, output_latency_ms=None, input_latency_ms=None,
                  within_target=None, eligible_for_measured_check=False,
                  missing_milestones=[k for k in MILESTONES if row.get(k) is None],
                  reasons=[], acceptance="unassessed")
    if row.get("timing_clock") != "server":
        result["reasons"].append("clock_not_normalized")
        return result
    for key in MILESTONES:
        if row.get(key) is not None and not nonnegative(row[key]):
            result["reasons"].append("invalid_" + key)
    for first, second in (("speech_end_ms", "turn_final_ms"), ("turn_final_ms", "tts_first_byte_ms"),
                          ("tts_first_byte_ms", "playback_start_ms"), ("turn_final_ms", "playback_start_ms")):
        if number(row.get(first)) and number(row.get(second)) and row[first] > row[second]:
            result["reasons"].append("inverted_" + first + "_" + second)
    for key in ("output_latency_ms", "input_latency_ms", "device_roundtrip_ms"):
        if row.get(key) is not None:
            if not nonnegative(row[key]):
                result["reasons"].append("invalid_" + key)
            else:
                result[key] = row[key]
    if result["reasons"]:
        return result
    if not all(nonnegative(row.get(k)) for k in ("turn_final_ms", "playback_start_ms")):
        result["reasons"].append("missing_turn_final_or_playback")
        return result
    calibration = row.get("device_calibration")
    if row.get("device_roundtrip_ms") is not None:
        if (not isinstance(calibration, dict) or not calibration.get("id") or
                not row.get("device_id") or calibration.get("device_id") != row["device_id"]):
            result["reasons"].append("missing_or_mismatched_device_calibration")
            return result
        correction = row["device_roundtrip_ms"]
        result["measurement"] = "measured_device_roundtrip"
        result["eligible_for_measured_check"] = calibration.get("conditions_match") is True
        if not result["eligible_for_measured_check"]:
            result["reasons"].append("calibration_conditions_differ_or_unknown")
    elif all(nonnegative(row.get(k)) for k in ("output_latency_ms", "input_latency_ms")):
        correction = row["output_latency_ms"] + row["input_latency_ms"]
        result["measurement"] = "estimated_browser_latencies"
    else:
        result["reasons"].append("missing_roundtrip_and_browser_latency_pair")
        return result
    latency = row["playback_start_ms"] - row["turn_final_ms"] + correction
    if latency < 0:
        result.update(measurement="unavailable", eligible_for_measured_check=False)
        result["reasons"].append("negative_perceived_latency")
        return result
    result["perceived_latency_ms"] = latency
    if nonnegative(row.get("speech_end_ms")):
        result["latency_from_speech_end_ms"] = row["playback_start_ms"] - row["speech_end_ms"] + correction
    # Thiếu một mốc L-14 thì vẫn báo số tính được, nhưng chưa đủ trace chuẩn.
    if result["missing_milestones"]:
        result["eligible_for_measured_check"] = False
        result["reasons"].append("incomplete_milestones")
    uncertainty = row.get("clock_sync_uncertainty_ms")
    if not nonnegative(uncertainty):
        result["eligible_for_measured_check"] = False
        result["reasons"].append("unknown_clock_sync_uncertainty")
    elif latency + uncertainty <= target_ms:
        result["within_target"] = True
    elif latency - uncertainty > target_ms:
        result["within_target"] = False
    else:
        result["reasons"].append("clock_uncertainty_straddles_target")
    return result


def summarize_rows(rows):
    groups = {}
    results = []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"Dòng {index}: cần object, không ghi payload lỗi")
        mode = row.get("mode")
        if mode not in {"mock", "local", "live_api"}:
            raise ValueError(f"Dòng {index}: thiếu mode mock/local/live_api")
        result = assess_turn(row)
        result.update(row=index, mode=mode)
        results.append(result)
        # Không trộn mock/local/live hoặc thiết bị khác nhau vào cùng phân bố.
        key = (mode, str(row.get("device_id", "unknown")), result["measurement"])
        groups.setdefault(key, []).append(result)
    summary = []
    for (mode, device, method), values in groups.items():
        summary.append(dict(mode=mode, device_id=device, measurement=method, stats=summarize_ms([v["perceived_latency_ms"] for v in values]),
                            n_measured=sum(v["measurement"] == "measured_device_roundtrip" for v in values),
                            n_estimated=sum(v["measurement"] == "estimated_browser_latencies" for v in values),
                            n_eligible=sum(v["eligible_for_measured_check"] for v in values),
                            n_within_target_measured=sum(v["eligible_for_measured_check"] and v["within_target"] is True for v in values)))
    return dict(schema_version=1, policy="L-21", correction="L-14b", acceptance="unassessed", groups=summary, turns=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rows = []
    try:
        for index, line in enumerate(args.trace.read_text().splitlines(), 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    parser.error(f"JSON không hợp lệ ở dòng {index}; không in nội dung")
        report = summarize_rows(rows)
    except (OSError, ValueError):
        parser.error("Không đọc được trace hoặc schema/mode không hợp lệ; không in nội dung")
    output = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(output)
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
