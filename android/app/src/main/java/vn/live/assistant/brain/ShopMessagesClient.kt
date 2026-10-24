package vn.live.assistant.brain

import java.net.HttpURLConnection
import java.net.Proxy
import java.net.UnknownHostException
import java.net.ConnectException
import javax.net.ssl.SSLException
import java.net.SocketTimeoutException
import java.net.URL
import java.util.concurrent.CompletableFuture
import java.util.concurrent.CompletionStage
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledExecutorService
import java.util.concurrent.TimeUnit

/** Clock/scheduler inject để JVM kiểm biên không sleep theo deadline thật. */
interface StreamTimer : AutoCloseable {
    fun nowMillis(): Long
    fun every(intervalMs: Long, action: () -> Unit)
}
class SystemStreamTimer : StreamTimer {
    private val executor: ScheduledExecutorService = Executors.newSingleThreadScheduledExecutor { r ->
        Thread(r, "brain-stream-timer").apply { isDaemon = true }
    }
    override fun nowMillis() = System.nanoTime() / 1_000_000
    override fun every(intervalMs: Long, action: () -> Unit) {
        executor.scheduleAtFixedRate({ action() }, intervalMs, intervalMs, TimeUnit.MILLISECONDS)
    }
    override fun close() { executor.shutdown() }
}

data class StreamPolicy(
    val headerMs: Long = 8_000, val firstTextMs: Long = 8_000, val totalBeforeTextMs: Long = 12_000,
    val totalAfterTextMs: Long = 30_000, val idleMs: Long = 30_000, val drainMs: Long = 90_000,
    val maxDraining: Int = 4, val collectLateHeaders: Boolean = true, val collectHeaderMs: Long = 30_000,
    val collectMaxReservedVnd: String = "40", val noticeIntervalMs: Long = 60_000,
) {
    init {
        require(headerMs in 1..30_000 && firstTextMs in 1..totalBeforeTextMs && totalBeforeTextMs <= totalAfterTextMs)
        require(totalAfterTextMs <= 30_000 && idleMs in 1..30_000 && drainMs in 1..90_000 && maxDraining in 1..4)
        require(noticeIntervalMs >= 60_000)
        if (collectLateHeaders) require(collectHeaderMs in maxOf(headerMs, firstTextMs)..30_000)
        require(Money.parse(collectMaxReservedVnd) <= Money.parse("40"))
    }
}
data class MessagesCall(
    val requestId: String, val profile: BrainProfile, val text: String, val rate: TokenRate,
    val model: String = "claude-haiku-5-5", val image: ByteArray? = null,
    val history: List<HistoryMessage> = emptyList(), val maxTokens: Int = 240,
    val creditToVnd: String = "3250", val cacheSystemPrompt: Boolean = false,
)
enum class SendPhase(val wire: String) { NOT_SENT("not_sent"), BODY_STARTED("body_started") }
enum class BudgetReason(val wire: String) { DAY("day"), HOUR("hour"), GO("go"), UNKNOWN("unknown") }
data class DeliveryResult(val completed: Boolean, val reason: String?, val httpStatus: Int? = null,
                          val budgetReason: BudgetReason? = null)
data class SettlementResult(
    val requestId: String, val model: String, val outcome: String, val status: CostStatus?,
    val vnd: String?, val usage: TokenUsage?, val headerMs: Long?, val firstTextMs: Long?,
    val effectiveHeaderMs: Long, val inputBasis: String?, val outputBasis: String?, val httpStatus: Int? = null,
    val sendPhase: SendPhase = SendPhase.NOT_SENT, val reserved: Boolean = false, val budgetReason: BudgetReason? = null,
)
class MessagesHandle internal constructor(
    val delivery: CompletionStage<DeliveryResult>, val settlement: CompletionStage<SettlementResult>,
    private val stop: (String) -> Unit,
) {
    /** Không cancel future HTTP/pump. Callback chữ chạy trên worker; UI tự post về main. */
    fun stopDelivery(reason: String = "user_stop") {
        require(reason in setOf("user_stop", "barge_in", "hedge_lost", "superseded", "session_stop", "huy", "dung_phien", "final_audio_timeout"))
        stop(reason)
    }
}

/** Một client cho một session. Không đọc file key; không retry/redirect/hedge tự động. */
class ShopMessagesClient(
    private val keyProvider: () -> String,
    private val policy: StreamPolicy = StreamPolicy(),
    private val timer: StreamTimer = SystemStreamTimer(),
    private val endpoint: URL = URL("https://api.shopaikey.com/v1/messages"),
    private val trace: (Map<String, Any?>) -> Unit = {},
    private val notice: (String) -> Unit = {},
) : AutoCloseable {
    // Inject chỉ cho JVM fixture; không đọc key hoặc đổi endpoint qua đường này.
    internal var openConnection: (URL) -> HttpURLConnection = { it.openConnection(Proxy.NO_PROXY) as HttpURLConnection }
    private val lock = Any()
    private val io = Executors.newCachedThreadPool { r -> Thread(r, "brain-messages").apply { isDaemon = true } }
    private val closer = Executors.newFixedThreadPool(4) { r -> Thread(r, "brain-drain-close").apply { isDaemon = true } }
    private val settlements = Executors.newSingleThreadExecutor { r ->
        Thread(r, "brain-stream-settlement").apply { isDaemon = true }
    }
    private val pending = linkedMapOf<String, State>()
    private val draining = linkedMapOf<String, State>()
    private var closing = false
    private var lastNotice: Long? = null
    private var shutdownFuture: CompletableFuture<Void>? = null

    private class State(val call: MessagesCall, val gate: TurnBudgetGate, val body: ByteArray,
                        val upper: String, val inputBound: Long, val effectiveHeader: Long, val onText: (String) -> Unit) {
        val delivery = CompletableFuture<DeliveryResult>()
        val settlement = CompletableFuture<SettlementResult>()
        val transport = CompletableFuture<Void>()
        var settlementClaimed = false
        var deliver = true; var finished = false; var reserved = false; var transportEnded = false
        var startedAt: Long? = null; var sentAt: Long? = null; var headerAt: Long? = null; var firstTextAt: Long? = null
        var httpStatus: Int? = null
        var lastByte = 0L; var drainAt: Long? = null; @Volatile var forceUnknown: String? = null
        var discardReason: String? = null; var connection: HttpURLConnection? = null
    }
    init {
        // Fixture HTTP chỉ loopback tường minh; không gửi credential tới URL tuỳ ý hoặc qua proxy.
        require(endpoint.userInfo == null && endpoint.ref == null && endpoint.query == null && endpoint.path == "/v1/messages")
        require((endpoint.protocol == "https" && endpoint.host == "api.shopaikey.com" && endpoint.port == -1) ||
            (endpoint.protocol == "http" && endpoint.host == "127.0.0.1" && endpoint.port in 1024..65535)) { "invalid_endpoint" }
        timer.every(10) { deadlines() }
    }
    fun start(call: MessagesCall, gate: TurnBudgetGate, onText: (String) -> Unit): MessagesHandle {
        fun reject(condition: Boolean, code: StartCode) { if (!condition) throw StartRejected(code) }
        reject(Regex("[A-Za-z0-9_.:-]{1,128}").matches(call.requestId), StartCode.INVALID_REQUEST_ID)
        reject(call.history.size <= 8, StartCode.INVALID_HISTORY)
        reject(Regex("claude-[A-Za-z0-9_.:-]{1,128}").matches(call.model), StartCode.INVALID_MODEL)
        reject(call.maxTokens in 1..512, StartCode.INVALID_MAX_TOKENS)
        val copy = call.copy(image = call.image?.copyOf(), history = call.history.toList())
        val inputBound = try { Pricing.inputBound(copy.text, copy.profile.systemPrompt, copy.history, copy.image) }
            catch (_: IllegalArgumentException) { throw StartRejected(StartCode.INVALID_FRAME) }
        val upper = try { Money.text(Pricing.reserveRequest(copy.rate, copy.text, copy.profile.systemPrompt,
            copy.history, copy.maxTokens, copy.image, copy.creditToVnd)) }
            catch (_: IllegalArgumentException) { throw StartRejected(StartCode.INVALID_PRICE) }
        val body = try { StreamJson.encode(PromptBuilder.build(copy.profile, copy.text, copy.model, copy.image,
            copy.history, copy.maxTokens, copy.cacheSystemPrompt)).toByteArray(Charsets.UTF_8) }
            catch (_: IllegalArgumentException) { throw StartRejected(StartCode.INVALID_BODY) }
        reject(body.size <= 8_000_000, StartCode.REQUEST_TOO_LARGE)
        val effective = if (policy.collectLateHeaders && Money.parse(upper) <= Money.parse(policy.collectMaxReservedVnd))
            policy.collectHeaderMs else policy.headerMs
        val state = State(copy, gate, body, upper,
            inputBound, effective, onText)
        synchronized(lock) {
            reject(!closing, StartCode.CLIENT_CLOSED)
            reject(pending.values.count { it.deliver && !it.finished } < 2, StartCode.ACTIVE_LIMIT)
            // Nếu transport không chịu đóng, không tạo vô hạn worker chờ socket.
            reject(pending.values.count { it.forceUnknown != null } < 4, StartCode.TRANSPORT_STALLED)
            reject(!pending.containsKey(copy.requestId), StartCode.DUPLICATE_PENDING)
            pending[copy.requestId] = state
            io.execute { pump(state) }
        }
        return MessagesHandle(state.delivery.thenApply { it }, state.settlement.thenApply { it }) { reason ->
            synchronized(lock) { detach(state, reason) }
        }
    }
    private fun event(row: Map<String, Any?>) { runCatching { trace(row) } }
    private fun detach(s: State, reason: String) {
        if (!s.deliver || s.finished) return
        s.deliver = false; s.discardReason = reason
        s.delivery.complete(DeliveryResult(false, reason))
        if (s.sentAt == null || s.transportEnded) {
            // Chưa ghi body: có thể dừng connect; không vào pool stream đã gửi.
            if (!s.transportEnded) s.connection?.let { c -> closer.execute { runCatching { c.disconnect() } } }
            return
        }
        while (draining.size >= policy.maxDraining) {
            val oldest = draining.values.first(); draining.remove(oldest.call.requestId)
            abort(oldest, "pool_full")
        }
        s.drainAt = timer.nowMillis(); draining[s.call.requestId] = s
    }
    private fun abort(s: State, reason: String) {
        if (s.finished || s.transportEnded || s.forceUnknown != null) return
        s.forceUnknown = reason
        if (s.deliver) {
            s.deliver = false; s.discardReason = reason
            s.delivery.complete(DeliveryResult(false, reason))
        }
        if (reason in setOf("idle_30s", "drain_90s", "pool_full")) {
            event(mapOf("type" to "drain_warning", "level" to "WARNING", "reason" to reason,
                "model" to s.call.model, "request_id" to s.call.requestId))
            val now = timer.nowMillis()
            if (lastNotice == null || now - lastNotice!! >= policy.noticeIntervalMs) {
                lastNotice = now; runCatching { notice("llm_drain_cost_unknown") }
            }
        }
        // Chốt tiền độc lập với read/disconnect: HttpURLConnection có thể giữ khóa đọc.
        s.settlementClaimed = true
        draining.remove(s.call.requestId)
        settlements.execute { settleForced(s, reason) }
        s.connection?.let { c -> closer.execute { runCatching { c.disconnect() } } }
    }
    private fun settleForced(s: State, reason: String) {
        val sent = synchronized(lock) { s.sentAt != null }
        var outcome = reason
        var status = if (sent) CostStatus.UNKNOWN else CostStatus.FINAL
        var amount = if (sent) s.upper else "0"
        try {
            if (sent) s.gate.markUnknown(s.call.requestId)
            else s.gate.settle(s.call.requestId, "0", CostStatus.FINAL)
        } catch (_: Exception) { outcome = "ledger_error"; status = CostStatus.UNKNOWN; amount = s.upper }
        val result = synchronized(lock) {
            SettlementResult(s.call.requestId, s.call.model, outcome, status, amount, null,
                s.headerAt?.let { it - (s.startedAt ?: it) }, s.firstTextAt?.let { it - (s.startedAt ?: it) },
                s.effectiveHeader, if (sent) null else "not_sent", if (sent) null else "not_sent", s.httpStatus,
                if (sent) SendPhase.BODY_STARTED else SendPhase.NOT_SENT, s.reserved)
        }
        completeSettlement(s, result, null)
    }
    private fun completeSettlement(s: State, result: SettlementResult, outputBytes: Long?) {
        synchronized(lock) {
            s.finished = true; draining.remove(s.call.requestId)
            event(mapOf("type" to "attempt_end", "request_id" to s.call.requestId, "model" to s.call.model,
                "outcome" to result.outcome, "discard_reason" to s.discardReason, "status" to result.status?.wire,
                "send_phase" to result.sendPhase.wire, "reserved" to s.reserved, "budget_reason" to result.budgetReason?.wire,
                "vnd" to result.vnd, "header_ms" to result.headerMs, "ttft_ms" to result.firstTextMs,
                "effective_header_timeout_ms" to s.effectiveHeader, "output_bytes" to outputBytes,
                "input_basis" to result.inputBasis, "output_basis" to result.outputBasis,
                "elapsed_ms" to s.startedAt?.let { timer.nowMillis() - it }, "http_status" to s.httpStatus,
                "usage" to result.usage?.let { mapOf("input_tokens" to it.input, "output_tokens" to it.output,
                    "cache_read_tokens" to it.cacheRead, "cache_write_tokens" to it.cacheWrite) }))
        }
        s.settlement.complete(result)
    }
    private fun deadlines() = synchronized(lock) {
        val now = timer.nowMillis()
        for (s in pending.values.toList()) {
            val started = s.startedAt ?: continue
            if (s.finished || s.transportEnded || s.forceUnknown != null) continue
            if (s.sentAt == null) {
                if (now - started >= policy.headerMs) abort(s, "connect_timeout")
                continue
            }
            if (s.headerAt == null && now - started >= s.effectiveHeader) { abort(s, "header_timeout"); continue }
            if (s.headerAt != null && now - s.lastByte >= policy.idleMs) { abort(s, "idle_30s"); continue }
            if (s.drainAt != null && now - s.drainAt!! >= policy.drainMs) { abort(s, "drain_90s"); continue }
            if (s.deliver && s.firstTextAt == null && now - started >= policy.firstTextMs) detach(s, "first_text_timeout")
            if (s.deliver && now - started >= if (s.firstTextAt == null) policy.totalBeforeTextMs else policy.totalAfterTextMs)
                detach(s, if (s.firstTextAt == null) "total_turn_timeout" else "total_after_text_timeout")
        }
    }
    private fun receiveText(s: State, text: String) = synchronized(lock) {
        // Đồng hồ thắng timer: byte/chữ đến đúng hạn vẫn không kéo dài delivery.
        deadlines()
        if (s.firstTextAt == null) s.firstTextAt = timer.nowMillis()
        if (s.deliver && s.forceUnknown == null) {
            try { s.onText(text) } catch (_: Exception) { detach(s, "consumer_error") }
        }
    }
    private fun pump(s: State) {
        var deniedReason: BudgetReason? = null
        var error: String? = null; var eof = false; var status: CostStatus? = null; var amount: String? = null
        var inputBasis: String? = null; var outputBasis: String? = null
        val parser = MessagesSse(onText = { text -> receiveText(s, text) })
        var actualUsage: TokenUsage? = null
        var stopTraced = false
        try {
            val admission = s.gate.reserveForPost(s.call.requestId, s.upper)
            if (admission != Admission.RESERVED) {
                deniedReason = if (admission in setOf(Admission.RUN_REQUIRED, Admission.RUN_BUDGET)) BudgetReason.GO
                    else BudgetReason.UNKNOWN
                error = if (admission == Admission.SPECULATIVE_CAP) "speculative_cap" else
                    if (admission == Admission.DUPLICATE) "duplicate" else "budget_denied"
            } else {
                s.reserved = true
                val shouldSend = synchronized(lock) { s.deliver && !closing }
                if (!shouldSend) error = "cancelled_before_send" else {
                    val key = try { keyProvider() } catch (_: Exception) { throw LocalFailure("key_unavailable") }
                    if (key.isEmpty() || key.length > 512 || key.any { it.code !in 33..126 }) throw LocalFailure("invalid_key")
                    val c = openConnection(endpoint)
                    c.instanceFollowRedirects = false; c.requestMethod = "POST"; c.doOutput = true
                    c.connectTimeout = policy.headerMs.toInt(); c.readTimeout = s.effectiveHeader.toInt()
                    c.setFixedLengthStreamingMode(s.body.size)
                    c.setRequestProperty("Authorization", "Bearer $key")
                    c.setRequestProperty("anthropic-version", "2023-06-01")
                    c.setRequestProperty("Accept", "text/event-stream")
                    c.setRequestProperty("Content-Type", "application/json")
                    val connect = synchronized(lock) {
                        if (!s.deliver || closing) false else {
                            s.connection = c; s.startedAt = timer.nowMillis()
                            true
                        }
                    }
                    if (!connect) { error = "cancelled_before_send"; c.disconnect() } else {
                        c.connect() // TCP/TLS trước mốc tính là đã gửi body (V1).
                        if (synchronized(lock) { !s.deliver || closing || s.forceUnknown != null })
                            throw LocalFailure("cancelled_before_send")
                        c.outputStream.use { output ->
                            val send = synchronized(lock) {
                                deadlines()
                                if (!s.deliver || closing || s.forceUnknown != null) false else {
                                    s.sentAt = timer.nowMillis(); s.lastByte = s.sentAt!!
                                    event(mapOf("type" to "attempt_start", "request_id" to s.call.requestId,
                                        "model" to s.call.model, "effective_header_timeout_ms" to s.effectiveHeader,
                                        "body_start_ms" to (s.sentAt!! - s.startedAt!!), "reserved_vnd" to s.upper))
                                    true
                                }
                            }
                            if (!send) throw LocalFailure("cancelled_before_send")
                            output.write(s.body) // Sau mốc này lỗi bất kỳ giữ unknown, kể cả write lỗi.
                        }
                        val http = c.responseCode
                        synchronized(lock) {
                            deadlines(); s.headerAt = timer.nowMillis(); s.lastByte = s.headerAt!!
                            s.httpStatus = http.takeIf { it in 100..599 }
                            event(mapOf("type" to "response_headers", "request_id" to s.call.requestId, "status" to http,
                                "header_ms" to (s.headerAt!! - s.startedAt!!)))
                        }
                        s.forceUnknown?.let { throw LocalFailure(it) }
                        c.readTimeout = policy.idleMs.toInt()
                        if (http != 200) error = "http_error"
                        else if (!(c.contentType ?: "").contains("text/event-stream")) error = "not_sse"
                        val stream = if (http >= 400) c.errorStream else c.inputStream
                        if (stream == null) { eof = true; synchronized(lock) { s.transportEnded = true } } else stream.use { input ->
                            val bytes = ByteArray(4096)
                            while (s.forceUnknown == null) {
                                val count = input.read(bytes)
                                if (count < 0) { eof = true; synchronized(lock) { s.transportEnded = true }; break }
                                if (count == 0) continue
                                synchronized(lock) { deadlines(); s.lastByte = timer.nowMillis() }
                                if (error == null && s.forceUnknown == null) parser.feed(bytes, count)
                                event(mapOf("type" to "response_bytes", "request_id" to s.call.requestId, "bytes" to count))
                                if (parser.messageStopped && !stopTraced) {
                                    stopTraced = true
                                    event(mapOf("type" to "stream_message_stop", "request_id" to s.call.requestId))
                                }
                            }
                        }
                        if (error == null) error = parser.endOfInput()
                    }
                }
            }
        } catch (e: LocalFailure) { error = e.code }
        catch (_: SocketTimeoutException) {
            synchronized(lock) {
                if (s.sentAt == null) abort(s, "connect_timeout")
                else if (s.headerAt == null) abort(s, "header_timeout") else abort(s, "idle_30s")
            }
            error = s.forceUnknown
        } catch (_: SecurityException) { error = if (s.sentAt == null) "permission_denied" else "network_error" }
        catch (_: UnknownHostException) { error = if (s.sentAt == null) "dns_error" else "network_error" }
        catch (_: SSLException) { error = if (s.sentAt == null) "tls_error" else "network_error" }
        catch (_: ConnectException) { error = if (s.sentAt == null) "connect_error" else "network_error" }
        catch (_: Exception) { error = if (s.sentAt == null) "connect_error" else "network_error" }
        finally {
            // EOF/lỗi transport hoặc đúng trần L36; không chạy nhánh này chỉ vì user hủy.
            synchronized(lock) { s.transportEnded = true }
            runCatching { s.connection?.disconnect() }
            val claim = synchronized(lock) {
                error = s.forceUnknown ?: error
                if (s.settlementClaimed) false else { s.settlementClaimed = true; true }
            }
            if (claim) {
                try {
                    if (s.reserved) {
                        if (s.sentAt == null) {
                            s.gate.settle(s.call.requestId, "0", CostStatus.FINAL)
                            status = CostStatus.FINAL; amount = "0"; inputBasis = "not_sent"; outputBasis = "not_sent"
                        } else if (eof && error == null && parser.usage != null) {
                            var u = parser.usage!!; inputBasis = "usage"; outputBasis = "usage"
                            if (u.input == 0L && u.cacheRead == 0L && u.cacheWrite == 0L) {
                                u = u.copy(input = s.inputBound); inputBasis = "request_bound_zero_usage"
                            }
                            if (parser.usageSource != "message_delta" || (u.output == 0L && parser.outputBytes > 0)) {
                                u = u.copy(output = maxOf(u.output, (parser.outputBytes + 2) / 3)); outputBasis = "stream_utf8_div3"
                            } else if (parser.outputBytes > parser.bytesAtUsage) {
                                u = u.copy(output = u.output + (parser.outputBytes - parser.bytesAtUsage + 2) / 3)
                                outputBasis = "usage_plus_stream_utf8_div3"
                            }
                            actualUsage = u
                            val price = Pricing.estimate(u, s.call.rate, s.call.creditToVnd)
                            if (price != null) {
                                amount = Money.text(price.vnd); status = CostStatus.ESTIMATED
                                s.gate.settle(s.call.requestId, amount!!, status!!)
                            }
                        }
                        if (status == null) {
                            if (error == null) error = if (parser.usage == null) "missing_usage" else "missing_price"
                            s.gate.markUnknown(s.call.requestId); status = CostStatus.UNKNOWN; amount = s.upper
                        }
                    }
                } catch (_: Exception) { error = "ledger_error"; status = CostStatus.UNKNOWN; amount = s.upper }
                val result: SettlementResult
                synchronized(lock) {
                    val reason = error ?: if (parser.outputBytes == 0L) "empty_response" else null
                    val budgetReason = deniedReason.takeIf { error == "budget_denied" }
                    if (s.deliver) s.delivery.complete(DeliveryResult(reason == null, reason,
                        s.httpStatus.takeIf { reason == "http_error" }, budgetReason))
                    result = SettlementResult(s.call.requestId, s.call.model, error ?: "complete", status, amount,
                        actualUsage ?: parser.usage, s.headerAt?.let { it - (s.startedAt ?: it) }, s.firstTextAt?.let { it - (s.startedAt ?: it) },
                        s.effectiveHeader, inputBasis, outputBasis, s.httpStatus,
                        if (s.sentAt == null) SendPhase.NOT_SENT else SendPhase.BODY_STARTED, s.reserved, budgetReason)
                }
                completeSettlement(s, result, parser.outputBytes)
            }
            // Chỉ đường transport kết thúc future này; chốt tiền hết hạn không giả lập EOF.
            event(mapOf("type" to "transport_end", "request_id" to s.call.requestId))
            s.transport.complete(null)
            s.settlement.whenComplete { _, _ -> synchronized(lock) { pending.remove(s.call.requestId) } }
        }
    }
    fun shutdown(): CompletionStage<Void> = synchronized(lock) {
        shutdownFuture?.let { return@synchronized it.thenApply { value -> value } }
        closing = true
        val states = pending.values.toList()
        states.forEach { detach(it, "session_stop") }
        val all = CompletableFuture.allOf(*states.flatMap { listOf(it.settlement, it.transport) }.toTypedArray())
        shutdownFuture = all
        all.whenComplete { _, _ -> timer.close(); io.shutdown(); closer.shutdown(); settlements.shutdown() }
        all.thenApply { it }
    }
    override fun close() { shutdown() }
    private class LocalFailure(val code: String) : Exception()
}
