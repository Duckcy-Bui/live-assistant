"""Chỉ bật trong worker riêng của readiness, qua PYTHONPATH do helper dựng."""
import os
if os.environ.get('LA_T570_READY_RUNTIME'):
    try:
        from server.voice.spike.t570_ready_guard import install
        install(os.environ['LA_T570_READY_RUNTIME'])
    except BaseException:
        # Python thường bỏ qua lỗi sitecustomize; worker này phải fail-closed.
        os._exit(78)
