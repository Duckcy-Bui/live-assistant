package vn.live.assistant.pin

import java.io.File
import org.junit.Assert.*
import org.junit.Test

/** Fixture reviewer: export serializer production thật cho công cụ PC, không Android/adb. */
class VoicePinTimeContractTest {
    @Test fun exportSchema2WithWallRollbackForPcConsumer() {
        val wall = listOf(1800000000000L, 1800000060000L, 1799999999999L)
        val samples = (0..2).map { i -> MauPin(80-i,312+i*6,0,i,i*60000L,wall[i]) }
        val text = samples.joinToString("") { it.json() }
        assertEquals(samples,text.lines().filter { it.isNotBlank() }.map(MauPin::docJson))
        File(System.getenv("VOICE_PIN_EVIDENCE"),"kotlin-schema2.jsonl").writeText(text)
    }
}
