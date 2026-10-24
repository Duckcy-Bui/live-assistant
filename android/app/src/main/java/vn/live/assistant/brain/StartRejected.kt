package vn.live.assistant.brain

/** Danh sách đóng cho lỗi đồng bộ của start(); không đưa message exception hệ thống ra UI. */
enum class StartCode(val wire: String) {
    INVALID_REQUEST_ID("invalid_request_id"), INVALID_HISTORY("invalid_history"),
    INVALID_MODEL("invalid_model"), INVALID_MAX_TOKENS("invalid_max_tokens"),
    INVALID_FRAME("invalid_frame"), INVALID_PRICE("invalid_price"), INVALID_BODY("invalid_body"),
    REQUEST_TOO_LARGE("request_too_large"), CLIENT_CLOSED("client_closed"),
    ACTIVE_LIMIT("active_limit"), TRANSPORT_STALLED("transport_stalled"), DUPLICATE_PENDING("duplicate_pending"),
}
class StartRejected(val code: StartCode) : RuntimeException(code.wire)
