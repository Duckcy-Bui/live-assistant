package vn.live.assistant.brain.memory

import java.io.Closeable
import java.io.FileDescriptor
import org.junit.Assert.*
import org.junit.Test

class OwnedNoteDescriptorTest {
    private class FakeOs {
        val fd = FileDescriptor()
        val events = mutableListOf<String>()
        var live = 0
        fun open(): FileDescriptor { check(live == 0); live++; events += "open"; return fd }
        fun close(value: FileDescriptor) { assertSame(fd, value); check(live == 1); live--; events += "fd_close" }
    }
    private class Failure(val phase: String) : RuntimeException(phase)
    private fun access(os: FakeOs, fail: String? = null): Int = withOwnedNoteDescriptor(os::open, os::close) {
        assertSame(os.fd, it)
        os.events += "construct"
        if (fail == "construct") throw Failure(fail)
        // Stream Android mượn FD: close() không đóng FD của caller.
        Closeable { os.events += "stream_close"; if (fail == "stream_close") throw Failure(fail) }.use {
            os.events += "acquire"
            if (fail == "acquire") throw Failure(fail)
            Closeable { os.events += "release"; if (fail == "release") throw Failure(fail) }.use {
                os.events += "action"
                if (fail == "action") throw Failure(fail)
                17
            }
        }
    }
    @Test fun successReleasesLockAndStreamBeforeDescriptorExactlyOnce() {
        val os = FakeOs(); assertEquals(17, access(os)); assertEquals(0, os.live)
        assertEquals(listOf("open", "construct", "acquire", "action", "release", "stream_close", "fd_close"), os.events)
    }
    @Test fun constructorFailureStillClosesCallerDescriptor() {
        val os=FakeOs()
        try { access(os,"construct"); fail() } catch(e:Failure) { assertEquals("construct",e.phase) }
        assertEquals(listOf("open","construct","fd_close"),os.events); assertEquals(0,os.live)
    }
    @Test fun lockActionAndCleanupFailuresNeverLeakDescriptor() {
        for(phase in listOf("acquire","action","release","stream_close")) {
            val os=FakeOs()
            try { access(os,phase); fail(phase) } catch(e:Failure) { assertEquals(phase,e.phase) }
            assertEquals(phase,0,os.live); assertEquals(phase,1,os.events.count{it=="fd_close"})
            assertEquals("fd_close",os.events.last()); assertTrue(os.events.indexOf("stream_close")<os.events.indexOf("fd_close"))
            if(phase!="acquire") assertTrue(os.events.indexOf("release")<os.events.indexOf("stream_close"))
        }
    }
    @Test fun openFailureDoesNotCloseUnownedDescriptor() {
        var closes=0
        try { withOwnedNoteDescriptor({throw Failure("open")},{closes++}) { fail("action") }; fail() }
        catch(e:Failure) { assertEquals("open",e.phase) }
        assertEquals(0,closes)
    }
    @Test fun repeatedSuccessAndFailureLeaveNoLiveDescriptors() {
        val os=FakeOs()
        repeat(1000) { i -> try { access(os,if(i%2==0) "action" else null) } catch(_:Failure) {} }
        assertEquals(0,os.live); assertEquals(1000,os.events.count{it=="open"}); assertEquals(1000,os.events.count{it=="fd_close"})
    }
}
