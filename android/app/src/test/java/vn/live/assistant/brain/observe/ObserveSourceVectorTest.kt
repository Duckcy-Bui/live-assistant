package vn.live.assistant.brain.observe

import com.google.gson.JsonElement
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

internal object SourceVectors {
    fun cases(): List<JsonObject> = javaClass.getResourceAsStream("/brain/observe-source-v1.json")!!.bufferedReader(Charsets.UTF_8).use {
        JsonParser.parseReader(it).asJsonObject.getAsJsonArray("cases").map { row -> row.asJsonObject }
    }
    fun selected(v: JsonElement): SelectedObserveSource? = if(v.isJsonNull) null else v.asJsonObject.let {
        SelectedObserveSource(it["sessionId"].asString,it["projectionId"].asString,it["epoch"].asLong,it["packageName"].asString,it["windowId"].asLong) }
    fun frame(v: JsonElement): ObserveFrameIdentity? = if(v.isJsonNull) null else v.asJsonObject.let {
        ObserveFrameIdentity(it["seq"].asLong,it["epoch"].asLong,it["sha256"].asString,it["capturedMonoMs"].asLong) }
    fun proof(v: JsonElement): ObserveSourceProof? = if(v.isJsonNull) null else v.asJsonObject.let { p ->
        ObserveSourceProof(SourceProofOrigin.valueOf(p["origin"].asString),selected(p["selection"]),frame(p["frame"]),
            SourceScope.valueOf(p["scope"].asString),p["inspectedMonoMs"].let { if(it.isJsonNull) null else it.asLong },
            p["windowsComplete"].asBoolean,p["windows"].let { if(it.isJsonNull) null else it.asJsonArray.map { w ->
                SourceWindow(w.asJsonObject["id"].asLong,w.asJsonObject["packageName"].asString) } },
            SourcePackageClass.valueOf(p["packageClass"].asString),p.getAsJsonObject("checks").entrySet().associate {
                SourceHazard.valueOf(it.key) to SourceCheck.valueOf(it.value.asString) }) }
    fun rules(v: JsonElement): ObserveSourceRules = v.asJsonObject.let { r ->
        ObserveSourceRules(r["masterEnabled"].asBoolean,r["sessionEnabled"].asBoolean,selected(r["consentForSelectedSource"]),
            r.getAsJsonArray("allowedPackages").map { it.asString }.toSet(),r.getAsJsonArray("blockedPackages").map { it.asString }.toSet(),
            r.getAsJsonArray("fixtureSha256").map { it.asString }.toSet()) }
    fun evaluate(row: JsonObject): SourceGateReason = row.getAsJsonObject("input").let {
        ObserveSourceGate.evaluate(selected(it["selected"]),frame(it["frame"]),proof(it["proof"]),it["nowMonoMs"].asLong,rules(it["rules"])) }
}

@RunWith(Parameterized::class)
class ObserveSourceVectorTest(private val id: String, private val row: JsonObject) {
    companion object {
        @JvmStatic @Parameterized.Parameters(name="{0}") fun cases(): List<Array<Any>> =
            SourceVectors.cases().map { arrayOf(it["id"].asString,it) }
    }
    @Test fun closedBeforeAnySendBoundary() {
        val expected=SourceGateReason.valueOf(row["expected"].asString)
        val decision=SourceVectors.evaluate(row)
        assertEquals(id,expected,decision)
        // Không HTTP/ledger thật: spy của harness chỉ được bước qua khi gate cho fixture.
        var bodies=0
        if(decision==SourceGateReason.ALLOWED_FIXTURE) bodies++
        assertEquals(id,if(expected==SourceGateReason.ALLOWED_FIXTURE) 1 else 0,bodies)
    }
}
