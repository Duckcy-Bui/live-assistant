package vn.live.assistant.brain

import java.io.InputStream
import java.io.OutputStream
import java.lang.reflect.Proxy
import java.util.concurrent.Executor
import java.net.InetSocketAddress
import java.net.URL
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicLong

class ManualStreamTimer : StreamTimer {
    private val clock = AtomicLong(1000)
    private val actions = CopyOnWriteArrayList<() -> Unit>()
    override fun nowMillis() = clock.get()
    override fun every(intervalMs: Long, action: () -> Unit) { actions += action }
    fun advance(ms: Long) { clock.addAndGet(ms); actions.forEach { it() } }
    override fun close() { actions.clear() }
}
class TraceRows {
    private val monitor = Object()
    private val rows = mutableListOf<Map<String, Any?>>()
    fun add(row: Map<String, Any?>) = synchronized(monitor) { rows += row; monitor.notifyAll() }
    fun all() = synchronized(monitor) { rows.toList() }
    fun await(type: String, id: String, count: Int = 1) = synchronized(monitor) {
        val until = System.nanoTime() + TimeUnit.SECONDS.toNanos(5)
        while (rows.count { it["type"] == type && it["request_id"] == id } < count) {
            val left = until - System.nanoTime()
            check(left > 0) { "fixture_event_timeout:$type:$id" }
            TimeUnit.NANOSECONDS.timedWait(monitor, left)
        }
    }
}
/** AGP dùng Android bootclasspath lúc compile; chỉ fixture reflection tới module JDK có sẵn. */
class FixtureExchange(private val raw: Any) {
    private val type = Class.forName("com.sun.net.httpserver.HttpExchange")
    val requestBody get() = type.getMethod("getRequestBody").invoke(raw) as InputStream
    val responseBody get() = type.getMethod("getResponseBody").invoke(raw) as OutputStream
    @Suppress("UNCHECKED_CAST") fun requestHeader(key: String): String? =
        (type.getMethod("getRequestHeaders").invoke(raw) as Map<String, List<String>>)[key]?.firstOrNull()
    @Suppress("UNCHECKED_CAST") fun responseHeader(key: String, value: String) {
        (type.getMethod("getResponseHeaders").invoke(raw) as MutableMap<String, List<String>>)[key] = listOf(value)
    }
    fun send(status: Int) { type.getMethod("sendResponseHeaders", Int::class.javaPrimitiveType, Long::class.javaPrimitiveType).invoke(raw, status, 0L) }
    fun close() { type.getMethod("close").invoke(raw) }
}
class FakeShop(private val handler: (FixtureExchange) -> Unit) : AutoCloseable {
    val bodies = CopyOnWriteArrayList<String>()
    val auth = CopyOnWriteArrayList<String>()
    val arrived = CountDownLatch(1)
    private val executor = Executors.newCachedThreadPool { r -> Thread(r, "fixture-http").apply { isDaemon = true } }
    private val type = Class.forName("com.sun.net.httpserver.HttpServer")
    private val server = type.getMethod("create", InetSocketAddress::class.java, Int::class.javaPrimitiveType)
        .invoke(null, InetSocketAddress("127.0.0.1", 0), 0)
    init {
        type.getMethod("setExecutor", Executor::class.java).invoke(server, executor)
        val handlerType = Class.forName("com.sun.net.httpserver.HttpHandler")
        val proxy = Proxy.newProxyInstance(handlerType.classLoader, arrayOf(handlerType)) { _, method, args ->
            if (method.name == "handle") {
                val e = FixtureExchange(args!![0])
                try {
                    bodies += String(e.requestBody.readBytes(), Charsets.UTF_8)
                    auth += e.requestHeader("Authorization") ?: ""
                    arrived.countDown(); handler(e)
                } finally { e.close() }
            }
            null
        }
        type.getMethod("createContext", String::class.java, handlerType).invoke(server, "/v1/messages", proxy)
        type.getMethod("start").invoke(server)
    }
    val url: URL get() = URL("http://127.0.0.1:${(type.getMethod("getAddress").invoke(server) as InetSocketAddress).port}/v1/messages")
    override fun close() { type.getMethod("stop", Int::class.javaPrimitiveType).invoke(server, 0); executor.shutdownNow() }
}
fun CountDownLatch.awaitFixture() { check(await(5, TimeUnit.SECONDS)) { "fixture_latch_timeout" } }
fun FixtureExchange.headers(status: Int = 200, type: String = "text/event-stream") {
    responseHeader("Content-Type", type); send(status)
}
fun FixtureExchange.emit(s: String) { responseBody.write(s.toByteArray(Charsets.UTF_8)); responseBody.flush() }
val START = "data: {\"type\":\"message_start\",\"message\":{\"usage\":{\"input_tokens\":200,\"output_tokens\":0,\"cache_read_input_tokens\":5,\"cache_creation_input_tokens\":7}}}\n\n"
fun textDelta(s: String) = "data: " + StreamJson.encode(mapOf("type" to "content_block_delta", "delta" to mapOf("type" to "text_delta", "text" to s))) + "\n\n"
val END = "data: {\"type\":\"message_delta\",\"usage\":{\"output_tokens\":6}}\n\ndata: {\"type\":\"message_stop\"}\n\n"
val fixtureRate = TokenRate("1", "5", ".1", "1.25")
fun call(id: String = "r") = MessagesCall(id, BrainProfile("chung", "Chung", "Chỉ xem.", "STT_ONLY"), "Mẫu 3 lượt", fixtureRate)
fun gate(ledger: BudgetLedger, id: String = "r") = TurnBudgetGate(ledger, "fixture:1:$id", false, runBudget = RunBudget("fixture-run", "5000", "offline-test"))
