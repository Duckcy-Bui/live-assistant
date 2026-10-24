package vn.live.assistant.giong

import java.util.concurrent.atomic.AtomicReference

// A3 (la-lead 23:53): khoá chung cả process cho bộ nhận dạng. Một lúc chỉ MỘT chủ dùng: phép thử A2 (A2Activity) hoặc
// phiên nghe A3 (PhienNghe). Hai bên chạy chồng thì dịch vụ nhận dạng trả busy (A06 23:30). Chủ khoá so theo đối tượng,
// nên hai bản PhienNghe / hai lần bấm A2 không trả nhầm khoá của nhau. Thuần Kotlin để test JVM.

class KhoaNhanDang {
    private val chu = AtomicReference<Any?>(null)

    /** Lấy khoá cho `ai`; true nếu lấy được hoặc `ai` đang giữ sẵn. */
    fun lay(ai: Any): Boolean = chu.compareAndSet(null, ai) || chu.get() === ai

    /** Trả khoá; chỉ có tác dụng nếu `ai` đang giữ. */
    fun tra(ai: Any) { chu.compareAndSet(ai, null) }

    val dangGiu: Any? get() = chu.get()

    companion object {
        /** Bản dùng chung cả process (A2Activity + PhienNghe). */
        val CHUNG = KhoaNhanDang()
    }
}
