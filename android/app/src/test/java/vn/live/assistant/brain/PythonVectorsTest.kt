package vn.live.assistant.brain

import com.google.gson.*
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.runners.Parameterized
import java.security.MessageDigest

/** Expected chỉ đọc từ artifact Python ghim; adapter không tự tính expected. */
@RunWith(Parameterized::class)
class PythonVectorsTest(private val id: String, private val vector: JsonObject) {
    companion object {
        val gson: Gson = GsonBuilder().serializeNulls().create()
        fun resource(path: String): ByteArray = requireNotNull(PythonVectorsTest::class.java.getResourceAsStream("/brain/$path")).use { it.readBytes() }
        fun digest(bytes: ByteArray) = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
        @JvmStatic @Parameterized.Parameters(name = "{0}") fun cases(): List<Array<Any>> {
            val releases = listOf(
                listOf("v1", "36", "cea942732403174eb17b68ad4aca09103935a0c2a456886a3484f62406ef8679",
                    "6feb7cd45340d39f20d6dc80921acc7915468cbfee42a6aa88945713ab1ffe95"),
                listOf("v2", "38", "39a5fe82d239df38a349eabab23af57aa1d756d23b879f38fd19f5e10b86f7d9",
                    "72b7eca99dc167c13b67adffc166e257feb48b0595b25e6c2dd8429d9b4e2454"))
            return releases.flatMap { (version, count, manifestSha, vectorSha) ->
                check(digest(resource("$version/manifest.json")) == manifestSha)
                val vectors = resource("$version/vectors.json")
                check(digest(vectors) == vectorSha)
                val json = JsonParser.parseString(String(vectors, Charsets.UTF_8)).asJsonObject
                json.getAsJsonArray("vectors").map { row ->
                    val v = row.asJsonObject
                    arrayOf<Any>(version + ":" + v.getAsJsonObject("input").get("id").asString, v)
                }.also { check(it.size == count.toInt()) }
            }
        }
        fun obj(vararg entries: Pair<String, Any?>) = mapOf(*entries)
    }
    private fun JsonObject.s(key: String): String = get(key).let {
        require(it is JsonPrimitive && it.isString) { "invalid_string" }; it.asString
    }
    private fun JsonObject.opt(key: String): String? = if (has(key) && !get(key).isJsonNull) s(key) else null
    private fun JsonObject.n(key: String, default: Long = 0): Long = if (!has(key)) default else get(key).let {
        require(it is JsonPrimitive && it.isNumber && Regex("[0-9]+").matches(it.asString)) { "invalid_usage" }
        it.asString.toLong()
    }
    private fun JsonObject.flag(key: String) = has(key) && get(key).asBoolean
    private fun JsonObject.list(key: String) = if (has(key)) getAsJsonArray(key).map { it.asJsonObject } else emptyList()
    private fun snapshot(s: LedgerSnapshot) = obj("day" to s.day, "day_vnd" to Money.text(s.dayVnd),
        "hour_vnd" to Money.text(s.hourVnd), "requests" to s.requests.map {
            obj("request_id" to it.id, "day" to it.day, "reserved_vnd" to Money.text(it.reserved),
                "vnd" to Money.text(it.amount), "status" to it.status.wire, "bucket" to it.bucket) })
    private fun history(input: JsonObject) = input.list("history").map { HistoryMessage(it.s("role"), it.s("content")) }
    private fun usageSnapshot(j: JsonObject) = UsageSnapshot(j.s("day"), j.s("key_ref"), j.opt("credit_to_vnd"), j.s("total_vnd"))

    private fun ledger(c: JsonObject): Any {
        val clock = TestClock(); var store = TestLedgerStore(); var ledger = BudgetLedger(store, clock)
        var gate = TurnBudgetGate(ledger, "fixture-sid:1:utt-1", c.flag("speculative"))
        val events = c.list("steps").map { step ->
            val op = step.s("op")
            val result = try {
                val value = when (op) {
                    "reserve" -> gate.reserve(step.s("id"), step.s("vnd")) == Admission.RESERVED
                    "hedge" -> gate.reserveHedge(step.s("id"), step.s("vnd")) == Admission.RESERVED
                    "promote" -> { gate.promote(); true }
                    "settle" -> { gate.settle(step.s("id"), step.s("vnd"), CostStatus.parse(step.s("status"))); true }
                    "unknown" -> { gate.markUnknown(step.s("id")); true }
                    "advance" -> { clock.wall += step.n("seconds") * 1000; clock.mono += step.n("seconds") * 1000; true }
                    "rewind_wall" -> { clock.wall -= step.n("seconds") * 1000; true }
                    "reboot" -> { clock.mono = 0; store = store.reopen(); ledger = BudgetLedger(store, clock)
                        gate = TurnBudgetGate(ledger, gate.bucket, gate.speculative); true }
                    else -> throw IllegalArgumentException("operation")
                }
                obj("op" to op, "result" to value)
            } catch (e: IllegalArgumentException) { obj("op" to op, "error" to "invalid_operation") }
            result + obj("state" to snapshot(ledger.snapshot()))
        }
        return obj("events" to events, "final" to snapshot(ledger.snapshot()))
    }
    private fun pricing(c: JsonObject): Any? {
        val r = c.getAsJsonObject("rate")
        require(r.n("quotaType") == 0L)
        val rate = TokenRate(r.opt("input"), r.opt("completion"), r.opt("cacheRead"), r.opt("cacheWrite"), r.opt("adjustment") ?: "1")
        if (c.opt("operation") == "reserve") return obj("reserved_vnd" to Money.text(
            Pricing.reserveRequest(rate, c.s("text"), c.s("system"), history(c))))
        val u = c.getAsJsonObject("usage")
        val p = Pricing.estimate(TokenUsage(u.n("input_tokens"), u.n("output_tokens"), u.n("cache_read_tokens"), u.n("cache_write_tokens")), rate)
        return p?.let { obj("credit_usd" to Money.text(it.credit), "vnd" to Money.text(it.vnd), "status" to "estimated") }
    }
    private fun prompt(c: JsonObject): Any {
        val raw = resource("profiles-v1.json")
        check(digest(raw) == "dbadee51d85de744edd41915245c4d2f2a07b29f3f5d0aca21e59f5066c6c148")
        val p = JsonParser.parseString(String(raw, Charsets.UTF_8)).asJsonObject
        val catalog = ProfileCatalog(p.s("shared"), p.list("specs").map {
            ProfileSpec(it.s("id"), it.s("name"), it.s("system_prompt"), it.s("initial_prompt"))
        }, p.s("default_profile")) { p.getAsJsonObject("files").s(it) }
        val profile = catalog.get(c.opt("profile") ?: "chung")
        val image = c.opt("image_hex")?.chunked(2)?.map { it.toInt(16).toByte() }?.toByteArray()
        return obj("body" to PromptBuilder.build(profile, c.s("text"), c.opt("model") ?: "claude-haiku-5-5",
            image, history(c), cacheSystemPrompt = c.flag("cache")), "stt_initial_prompt" to profile.initialPrompt,
            "system_utf8_bytes" to profile.systemPrompt.toByteArray(Charsets.UTF_8).size)
    }
    private fun evaluate(c: JsonObject): Any? = try {
        when (c.s("family")) {
            "ledger" -> ledger(c)
            "price" -> pricing(c)
            "prompt" -> prompt(c)
            "reconcile" -> {
                val rows = c.list("requests")
                if (rows.any { it.s("status") !in CostStatus.entries.map { s -> s.wire } }) obj("error" to "invalid_status")
                else Reconciliation.compare(usageSnapshot(c.getAsJsonObject("before")), usageSnapshot(c.getAsJsonObject("after")),
                    rows.map { AuditRequest(it.s("id"), it.s("vnd"), CostStatus.parse(it.s("status"))) },
                    if (c.has("pending_ids")) c.getAsJsonArray("pending_ids").map { it.asString } else emptyList())
            }
            "before_go" -> Reconciliation.beforeAndroidGo(usageSnapshot(c.getAsJsonObject("day_start")),
                usageSnapshot(c.getAsJsonObject("before_go")), c.s("run_cap_vnd"), c.s("android_day_vnd"))
            else -> throw IllegalArgumentException("family")
        }
    } catch (e: IllegalArgumentException) { obj("error" to "invalid_input") }

    @Test fun matchesPinnedPython() {
        assertEquals(id, vector.get("expected"), gson.toJsonTree(evaluate(vector.getAsJsonObject("input"))))
    }
}
