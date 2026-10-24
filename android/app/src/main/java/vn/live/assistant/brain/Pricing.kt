package vn.live.assistant.brain

import java.math.BigDecimal

data class TokenUsage(val input: Long, val output: Long, val cacheRead: Long = 0, val cacheWrite: Long = 0) {
    init { require(listOf(input, output, cacheRead, cacheWrite).all { it >= 0 }) { "invalid_usage" } }
}
data class TokenRate(val input: String?, val completion: String?, val cacheRead: String? = null,
                     val cacheWrite: String? = null, val adjustment: String = "1")
data class PriceEstimate(val credit: BigDecimal, val vnd: BigDecimal)

object Pricing {
    fun estimate(usage: TokenUsage, rate: TokenRate, creditToVnd: String = "3250"): PriceEstimate? {
        val exchange = Money.parse(creditToVnd); val adjustment = Money.parse(rate.adjustment)
        require(exchange.signum() > 0 && adjustment.signum() > 0)
        var total = Money.ZERO
        for ((count, raw) in listOf(usage.input to rate.input, usage.output to rate.completion,
            usage.cacheRead to rate.cacheRead, usage.cacheWrite to rate.cacheWrite)) {
            if (count > 0 && raw == null) return null // Thiếu giá không phải miễn phí.
            if (raw != null) total += BigDecimal.valueOf(count) * Money.parse(raw)
        }
        val credit = total.movePointLeft(6) * adjustment
        return PriceEstimate(credit, credit * exchange)
    }
    /** Giữ chỗ theo giá input/cache lớn nhất, không lấy cache hit dự đoán làm giảm trần. */
    fun reserveRequest(rate: TokenRate, text: String, system: String, history: List<HistoryMessage> = emptyList(),
                       maxTokens: Int = 240, image: ByteArray? = null, creditToVnd: String = "3250"): BigDecimal {
        require(maxTokens in 1..512)
        val bound = inputBound(text, system, history, image)
        val input = Money.parse(requireNotNull(rate.input))
        val upperRate = maxOf(input, rate.cacheRead?.let(Money::parse) ?: Money.ZERO,
            rate.cacheWrite?.let(Money::parse) ?: Money.ZERO)
        return requireNotNull(estimate(TokenUsage(bound, maxTokens.toLong()),
            rate.copy(input = Money.text(upperRate)), creditToVnd)) { "missing_price" }.vnd
    }
    fun inputBound(text: String, system: String, history: List<HistoryMessage> = emptyList(), image: ByteArray? = null): Long {
        var bound = 256L + text.toByteArray(Charsets.UTF_8).size + system.toByteArray(Charsets.UTF_8).size
        bound += history.sumOf { it.content.toByteArray(Charsets.UTF_8).size.toLong() + 128 }
        if (image != null) {
            val (w, h) = jpegDimensions(image)
            bound += maxOf(1600, (w * h + 511) / 512 + 128)
        }
        return bound
    }
    /** Đọc marker, không decode/lưu ảnh; cùng biên 1280 của Python reservation. */
    fun jpegDimensions(data: ByteArray): Pair<Int, Int> {
        fun u(i: Int) = data[i].toInt() and 255
        fun word(i: Int) = u(i) * 256 + u(i + 1)
        require(data.size in 2..2_000_000 && u(0) == 255 && u(1) == 216) { "invalid_frame" }
        var i = 2
        while (i + 4 <= data.size) {
            require(u(i) == 255) { "invalid_frame" }
            while (i < data.size && u(i) == 255) i++
            if (i >= data.size) break
            val marker = u(i++)
            if (marker in 0xD0..0xD9 || marker == 1) continue
            if (i + 2 > data.size) break
            val length = word(i)
            if (length < 2 || i + length > data.size) break
            if (marker in setOf(0xC0, 0xC1, 0xC2) && length >= 8) {
                val h = word(i + 3); val w = word(i + 5)
                require(w in 1..1280 && h in 1..1280) { "frame_dimensions" }
                return w to h
            }
            if (marker == 0xDA) break
            i += length
        }
        throw IllegalArgumentException("invalid_frame")
    }
}
