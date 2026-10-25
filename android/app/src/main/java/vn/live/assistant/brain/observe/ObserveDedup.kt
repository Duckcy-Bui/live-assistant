package vn.live.assistant.brain.observe

import java.nio.ByteBuffer
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

enum class ObserveSeenKind { IMAGE, LABEL }

/** Key HMAC riêng do caller cấp; không phải key API, không đọc Keystore/files ở lát O0. */
class ObserveFingerprint(key: ByteArray) {
    private val keyBytes = key.copyOf()
    init { require(keyBytes.size >= 32) { "observe_hmac_key_too_short" } }
    fun tag(kind: ObserveSeenKind, profile: String, sourceScope: String, content: ByteArray): String {
        require(profile.isNotBlank() && sourceScope.isNotBlank()) { "invalid_observe_scope" }
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(keyBytes, "HmacSHA256"))
        // Length framing: tránh nhập nhằng profile/source/content; không normalize byte đầu vào.
        listOf("la-observe-v1".toByteArray(Charsets.UTF_8), kind.name.toByteArray(Charsets.UTF_8),
            profile.toByteArray(Charsets.UTF_8), sourceScope.toByteArray(Charsets.UTF_8), content).forEach {
            mac.update(ByteBuffer.allocate(4).putInt(it.size).array())
            mac.update(it)
        }
        return mac.doFinal().joinToString("") { "%02x".format(it.toInt() and 255) }
    }
}

data class ObserveSeen(val tag: String, val at: ObserveTime) {
    init { require(tag.matches(Regex("[0-9a-f]{64}"))) { "invalid_observe_tag" } }
}

/** Kho giá trị thuần, riêng hoàn toàn quota/ledger. Không tự lưu/xoá file. */
class ObserveDedup(entries: List<ObserveSeen> = emptyList()) {
    val entries: List<ObserveSeen> = java.util.Collections.unmodifiableList(entries.toList())
    init { require(this.entries.map { it.tag }.distinct().size == this.entries.size) { "duplicate_observe_tag" } }
    fun seen(tag: String, now: ObserveTime): Boolean = entries.any {
        it.tag == tag && now.ageOf(it.at) < ObservePolicy.WINDOW_MS
    }
    fun mark(tag: String, now: ObserveTime): ObserveDedup =
        ObserveDedup(entries.filterNot { it.tag == tag } + ObserveSeen(tag, now))
    fun prune(now: ObserveTime): ObserveDedup =
        ObserveDedup(entries.filter { now.ageOf(it.at) < ObservePolicy.WINDOW_MS })
}
