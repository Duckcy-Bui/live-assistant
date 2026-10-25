package vn.live.assistant.pin

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.attribute.PosixFilePermissions
import java.time.Instant
import vn.live.assistant.brain.StreamJson

/** Probe reviewer: chạy trong git archive, nguồn Android không sửa. Không adb/cảm biến thật. */
class T62cBatteryReviewTest {
    @get:Rule val tmp = TemporaryFolder()
    private val base = 1_800_000_000_000L
    private var wall = base
    private var mono = 0L
    private var active = true
    private var reads = 0
    private val files get() = tmp.root.toPath()
    private val flag get() = files.resolve(GoPinNhiet.TEP)
    private val dir get() = files.resolve(KhoPinNhiet.THU_MUC)
    private val sample = MauPin(77, 321, 0, 2)
    private fun mode(path: Path, value: String) = Files.setPosixFilePermissions(path, PosixFilePermissions.fromString(value))
    private fun raw(id: String = "review", end: Long = base + 7_200_000) =
        """{"version":1,"enabled":true,"run_id":"$id","go_ref":"CPU_review","het_han":"${Instant.ofEpochMilli(end)}"}"""
    private fun put(text: String = raw()) {
        if (!Files.exists(flag.parent)) Files.createDirectory(flag.parent)
        Files.write(flag, text.toByteArray(Charsets.UTF_8)); mode(flag, "rw-------")
    }
    private fun recorder(read: () -> MauPin = { sample }) = GhiPinNhiet(KhoPinNhiet(files), { wall }, { mono },
        { active }, { GoPinNhiet.docTep(files, it) }, { reads++; read() })
    private fun paths(): List<Path> = if (!Files.exists(dir)) emptyList() else Files.list(dir).use { it.toList() }
    private fun rows(): List<String> = paths().flatMap { Files.readAllLines(it) }
    private fun step() { wall += 60_000; mono += 60_000 }

    @Test fun paidGoAloneCannotOptInAndIsNeverChanged() {
        Files.createDirectory(files.resolve("go"))
        val paid = files.resolve("go/a3-run.json")
        val sentinel = "fixture-paid-metadata-no-pin-consent"
        Files.write(paid, sentinel.toByteArray()); mode(paid, "rw-------")
        recorder().use { it.tick(); step(); it.tick() }
        assertEquals(0, reads); assertFalse(Files.exists(dir))
        assertEquals(sentinel, String(Files.readAllBytes(paid)))
    }

    @Test fun realGoSessionChargingUnplugStopAndRestartMatrix() {
        put(); var plug: Int? = 1
        val r = recorder { sample.copy(plugged = plug) }
        active = false; r.tick(); assertEquals(0, reads)
        active = true; r.tick(); assertFalse(Files.exists(dir))
        plug = null; step(); r.tick(); assertFalse(Files.exists(dir))
        plug = 0; step(); r.tick(); r.tick(); assertEquals(1, rows().size)
        step(); r.tick(); assertEquals(2, rows().size)
        active = false; r.tick(); active = true; step(); r.tick(); r.close()
        recorder().use { it.tick() }; assertEquals(2, rows().size)
        assertEquals(PosixFilePermissions.fromString("rwx------"), Files.getPosixFilePermissions(dir))
        assertEquals(PosixFilePermissions.fromString("rw-------"), Files.getPosixFilePermissions(paths().single()))
        for (row in rows()) {
            val obj = StreamJson.parse(row) as Map<*, *>
            assertEquals(setOf("level", "temperature", "plugged", "thermal_status"), obj.keys)
            assertEquals(StreamJson.Number("0"), obj["plugged"])
        }
    }

    @Test fun expiryDuringSensorReadProducesNoFile() {
        val end = wall + 1
        put(raw(end = end))
        recorder { wall = end; sample }.use { it.tick() }
        assertEquals(1, reads); assertFalse(Files.exists(dir))
        assertTrue(active); assertTrue(Files.exists(flag))
    }

    @Test fun grantChangedDuringReadCannotSaveIntoEitherRun() {
        put(raw("first"))
        var first = true
        recorder {
            if (first) { put(raw("second")); first = false }
            sample
        }.use { it.tick(); assertFalse(Files.exists(dir)); step(); it.tick() }
        assertEquals(1, paths().size)
        assertTrue(paths().single().fileName.toString().endsWith("-second.jsonl"))
        assertEquals(1, rows().size)
    }

    @Test fun changedPermissionsStopOnlyMeasurementAndPreserveExistingRows() {
        put()
        recorder().use {
            it.tick(); val p = paths().single(); val before = Files.readAllBytes(p)
            mode(p, "rw-r--r--"); step(); it.tick()
            assertArrayEquals(before, Files.readAllBytes(p))
            mode(p, "rw-------"); put(raw("new_run")); step(); it.tick()
            assertEquals(1, paths().size); assertTrue(active); assertNotNull(GoPinNhiet.docTep(files, wall))
        }
    }

    @Test(timeout = 2000) fun fifoGoRejectedBeforeBlockingRead() {
        Files.createDirectory(flag.parent)
        assertEquals(0, ProcessBuilder("mkfifo", "-m", "600", flag.toString()).start().waitFor())
        assertNull(GoPinNhiet.docTep(files, wall))
        recorder().use { it.tick() }; assertEquals(0, reads); assertFalse(Files.exists(dir))
    }

    @Test fun retentionDeletesOnlyOwnedRegularOldNameNotBoundaryOrOtherTypes() {
        val kho = KhoPinNhiet(files)
        fun log(id: String, at: Long): Path {
            kho.mo(GoPinNhiet(id, "review", at + 1000), at).close()
            return dir.resolve("pin-$at-$id.jsonl")
        }
        val old = log("expired", wall - KhoPinNhiet.GIU_MS - 1)
        val edge = log("edge", wall - KhoPinNhiet.GIU_MS)
        val future = log("future", wall + 1)
        val oldEpoch = wall - KhoPinNhiet.GIU_MS - 1
        val nested = dir.resolve("pin-$oldEpoch-directory.jsonl")
        Files.createDirectory(nested); mode(nested, "rwx------")
        val child = nested.resolve("must-remain"); Files.write(child, byteArrayOf(1))
        val fifo = dir.resolve("pin-$oldEpoch-fifo.jsonl")
        assertEquals(0, ProcessBuilder("mkfifo", "-m", "600", fifo.toString()).start().waitFor())
        val wrongName = dir.resolve("cap-$oldEpoch-other.jsonl")
        Files.write(wrongName, byteArrayOf(2)); mode(wrongName, "rw-------")
        kho.donQuaHan(wall)
        assertFalse(Files.exists(old))
        for (p in listOf(edge, future, nested, child, fifo, wrongName)) assertTrue(p.toString(), Files.exists(p))
    }

    @Test fun invalidFileGoMatrixDoesNotReadSensorsOrCreateLog() {
        for (text in listOf(raw().replace("\"enabled\":true", "\"enabled\":false"),
            raw().replace("\"version\":1", "\"version\":1.0"), raw().replace("{", "{\"extra\":0,"),
            raw().replace("CPU_review", "../outside"), raw(end = wall), raw(end = wall + 7_200_001), " ".repeat(4097))) {
            put(text); recorder().use { it.tick() }
            assertEquals(0, reads); assertFalse(Files.exists(dir))
        }
    }
}
