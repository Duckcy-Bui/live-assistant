package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Test

class QaVoiceBridgeTest {
    @Test fun cancelledTurnDiscardsWorkerCallbacksStillQueuedForMain() {
        val queued = mutableListOf<() -> Unit>()
        val player = MayDocGia()
        val results = mutableListOf<KetQuaDoc>()
        val doc = DocTheoDoan(100, player, { 0L }) { results += it }
        val bridge = doc.giaoQua { queued += it }
        bridge.onText("Câu đã xếp lịch nhưng chưa giao về main. ")
        bridge.onEnd()
        doc.huy()
        queued.toList().forEach { it() }
        assertEquals(0, player.doan.size)
        assertEquals(1, results.size)
        assertEquals("huy", results.single().lyDo)
        assertEquals(1, player.dung)
    }
}
