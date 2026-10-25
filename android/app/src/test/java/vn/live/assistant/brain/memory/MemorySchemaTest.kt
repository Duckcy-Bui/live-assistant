package vn.live.assistant.brain.memory

import com.google.gson.Gson
import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.brain.StreamJson

class MemorySchemaTest {
    private data class Vector(val name: String, val input_json: String, val valid: Boolean, val normalized_json: String?)
    private data class Vectors(val cases: List<Vector>)
    @Test fun vectorPCKhongDocKhoThatVaUnicodeCodePoint() {
        val text=javaClass.classLoader!!.getResourceAsStream("brain/memory-note-v1.json")!!.bufferedReader().use{it.readText()}
        val vectors=Gson().fromJson(text,Vectors::class.java).cases
        assertTrue(vectors.size>=30)
        for(v in vectors) {
            try {
                val note=NoteSchema.decode(v.input_json.toByteArray(Charsets.UTF_8))
                assertTrue(v.name,v.valid)
                assertEquals(v.name,StreamJson.parse(v.normalized_json!!),StreamJson.parse(NoteSchema.encode(note).toString(Charsets.UTF_8)))
            } catch(e:NoteError) { assertFalse("${v.name}: ${e.code}",v.valid) }
        }
    }
    @Test fun duplicateMalformedUtf8DepthFileBytesAndInvalidTimestamp() {
        for(b in listOf("{\"version\":1,\"version\":1}".toByteArray(), byteArrayOf(0xc3.toByte(),0x28),
            ("[".repeat(65)+"]".repeat(65)).toByteArray(), "{\"n\":1e99999999}".toByteArray())) {
            try { NoteSchema.decode(b); fail("invalid bytes accepted") } catch(_:NoteError){}
        }
        try { NoteSchema.decode(ByteArray(8193)); fail("oversize") } catch(e:NoteError){assertEquals("file_too_large",e.code)}
        try { NoteSchema.text("\uD800"); fail("surrogate") } catch(e:NoteError){assertEquals("invalid_content",e.code)}
    }
    @Test fun tong1500CodePointKhongDemUtf16() {
        val c=NoteContent("T", "🌱".repeat(1499), emptyList(),emptyList(),"",emptyList())
        assertEquals(c,NoteSchema.content(c))
        try { NoteSchema.content(c.copy(goal=c.goal+"🌱"));fail("1501") } catch(e:NoteError){assertEquals("content_too_large",e.code)}
    }
}
