package vn.live.assistant.chup

/** Một khung đã chụp, BẤT BIẾN: byte JPEG + mốc chụp (elapsedRealtime) + số thứ tự. Service đổi khung bằng MỘT tham
 *  chiếu volatile, nên bên đọc luôn thấy jpeg/mốc/seq của cùng một khung (QA P2 d1820e2: hai volatile riêng không atomic).
 *  Byte chỉ trong RAM, không ghi đĩa. */
class KhungChup(val jpeg: ByteArray, val chupLuc: Long, val seq: Long)
