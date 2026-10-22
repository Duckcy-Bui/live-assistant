import math

import pytest

from bench.timing import assess_turn, ping_calibration, playback_to_server, summarize_rows


def row(**changes):
    return dict(mode="mock", timing_clock="server", device_id="fixture-speaker",
                speech_end_ms=1000, turn_final_ms=1700, llm_first_text_ms=3000,
                tts_first_byte_ms=4000, playback_start_ms=5000,
                clock_sync_uncertainty_ms=2, device_roundtrip_ms=200,
                output_latency_ms=None, input_latency_ms=None,
                device_calibration=dict(id="fixture-01", device_id="fixture-speaker", conditions_match=True)) | changes


def test_ping_offset_sign_and_processing_delay():
    calibration = ping_calibration(1000, 1105, 1107, 1012)
    assert calibration == dict(server_minus_client_ms=100, network_rtt_ms=10, uncertainty_ms=5)
    assert playback_to_server(4900, calibration) == 5000


@pytest.mark.parametrize("values", [(10, 5, 4, 12), (10, 5, 9, 11), (10, 12, 13, 9), (math.nan, 0, 0, 1)])
def test_invalid_ping_is_rejected(values):
    with pytest.raises(ValueError):
        ping_calibration(*values)


def test_l14b_adds_roundtrip_not_output_twice():
    result = assess_turn(row(output_latency_ms=50))
    assert result["perceived_latency_ms"] == 3500
    assert result["latency_from_speech_end_ms"] == 4200
    assert result["device_roundtrip_ms"] == 200 and result["output_latency_ms"] == 50
    assert result["eligible_for_measured_check"] and result["within_target"]
    assert result["acceptance"] == "unassessed"


def test_missing_roundtrip_requires_both_browser_estimates():
    assert assess_turn(row(device_roundtrip_ms=None, output_latency_ms=100))["perceived_latency_ms"] is None
    result = assess_turn(row(device_roundtrip_ms=None, output_latency_ms=100, input_latency_ms=30))
    assert result["perceived_latency_ms"] == 3430
    assert result["measurement"] == "estimated_browser_latencies"
    assert not result["eligible_for_measured_check"]


def test_no_aec_calibration_for_aec_session_is_labelled():
    result = assess_turn(row(device_calibration=dict(id="no-aec", device_id="fixture-speaker", conditions_match=False)))
    assert result["perceived_latency_ms"] == 3500
    assert not result["eligible_for_measured_check"]
    assert "calibration_conditions_differ_or_unknown" in result["reasons"]


def test_wrong_device_or_clock_is_not_accepted():
    assert assess_turn(row(device_id="bluetooth"))["perceived_latency_ms"] is None
    assert assess_turn(row(timing_clock="browser"))["perceived_latency_ms"] is None


def test_uncertainty_and_each_turn_threshold():
    assert assess_turn(row(playback_start_ms=7499))["within_target"] is None
    assert assess_turn(row(playback_start_ms=7497))["within_target"] is True
    assert assess_turn(row(playback_start_ms=7503))["within_target"] is False
    assert not assess_turn(row(clock_sync_uncertainty_ms=None))["eligible_for_measured_check"]


@pytest.mark.parametrize(("key", "value"), [("speech_end_ms", math.nan), ("output_latency_ms", -1),
                                          ("device_roundtrip_ms", True), ("playback_start_ms", 3000)])
def test_invalid_or_inverted_timing_is_not_reported_as_zero(key, value):
    assert assess_turn(row(**{key: value}))["perceived_latency_ms"] is None


def test_speculative_first_text_may_arrive_before_final():
    assert assess_turn(row(llm_first_text_ms=1200))["perceived_latency_ms"] == 3500


def test_five_second_window_is_excluded_from_primary_but_retained_in_reference():
    result = assess_turn(row(turn_final_ms=6000, llm_first_text_ms=3000,
                             tts_api_first_byte_ms=4000, tts_first_byte_ms=6020, playback_start_ms=6100))
    assert result["perceived_latency_ms"] == 300
    assert result["latency_from_speech_end_ms"] == 5300
    assert result["eligible_for_measured_check"]


def test_prepared_tts_api_byte_before_final_is_allowed_but_sent_pcm_is_not():
    result = assess_turn(row(turn_final_ms=6000, llm_first_text_ms=3000,
                             tts_api_first_byte_ms=4000, tts_first_byte_ms=5900, playback_start_ms=6100))
    assert result["perceived_latency_ms"] is None
    assert "inverted_turn_final_ms_tts_first_byte_ms" in result["reasons"]


def test_missing_milestone_keeps_incomplete_label():
    result = assess_turn(row(llm_first_text_ms=None))
    assert result["perceived_latency_ms"] == 3500 and not result["eligible_for_measured_check"]


def test_summary_separates_modes_devices_and_does_not_export_text():
    report = summarize_rows([row(text="secret-fixture"), row(mode="local"),
                             row(device_id="bt", device_roundtrip_ms=None)])
    assert len(report["groups"]) == 3
    assert report["groups"][2]["stats"]["n_missing"] == 1
    assert "secret-fixture" not in str(report)
