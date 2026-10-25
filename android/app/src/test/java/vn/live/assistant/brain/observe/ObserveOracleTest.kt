package vn.live.assistant.brain.observe

import com.google.gson.JsonElement
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

internal object ObserveVectors {
    fun root(): JsonObject = javaClass.getResourceAsStream("/brain/observe-policy-v1.json")!!.bufferedReader(Charsets.UTF_8).use {
        JsonParser.parseReader(it).asJsonObject
    }
    fun time(v: JsonElement): ObserveTime = v.asJsonObject.let { ObserveTime(it["wallMs"].asLong,it["monoMs"].asLong) }
    private fun optional(v: JsonElement) = if(v.isJsonNull) null else time(v)
    fun state(v: JsonElement): ObserveQuotaState {
        val o=v.asJsonObject
        return ObserveQuotaState(o.getAsJsonArray("groups").map { it.asJsonObject.let { g ->
            ObserveGroup(g["id"].asString, time(g["begun"]),optional(g["requestAt"]),optional(g["speechAt"]),optional(g["ended"])) } },
            o.getAsJsonArray("frames").map { it.asJsonObject.let { f -> ObserveFrame(f["groupId"].asString,time(f["at"])) } })
    }
    fun bytes(hex: String) = hex.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
}

@RunWith(Parameterized::class)
class ObserveOracleTest(private val id: String, private val row: JsonObject) {
    companion object {
        @JvmStatic @Parameterized.Parameters(name="{0}") fun cases(): List<Array<Any>> =
            ObserveVectors.root().getAsJsonArray("snapshots").map { arrayOf(it.asJsonObject["id"].asString,it.asJsonObject) }
    }
    @Test fun snapshotMatchesPinnedPc() {
        val expected=row.getAsJsonObject("expected")
        val result=ObservePolicy.snapshot(ObserveVectors.state(row["state"]),ObserveVectors.time(row["now"]))
        assertEquals(id, ObserveSnapshot(expected["views"].asInt,expected["speeches"].asInt,expected["frames"].asInt,
            expected["viewWaitMs"].asLong,expected["speechWaitMs"].asLong,expected["rateWaitMs"].asLong,expected["active"].asBoolean),result)
    }
}
