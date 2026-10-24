package vn.live.assistant.brain

import android.app.Activity
import android.app.Instrumentation
import android.os.Bundle
import org.junit.runner.JUnitCore
import org.junit.runner.notification.Failure
import org.junit.runner.notification.RunListener
import org.junit.runner.Description

/** Chỉ nằm trong test APK; không mạng/model/key, không cần AndroidX tải thêm. */
class LedgerInstrumentationRunner : Instrumentation() {
    private var arguments = Bundle()
    override fun onCreate(arguments: Bundle?) {
        super.onCreate(arguments)
        this.arguments = arguments ?: Bundle()
        start()
    }

    override fun onStart() {
        LedgerTestEnvironment.instrumentation = this
        val mode = arguments.getString("ledger_mode") ?: "suite"
        try {
            if (mode != "suite") {
                require(mode == "seed" || mode == "verify") { "invalid_ledger_mode" }
                val token = arguments.getString("ledger_token") ?: error("missing_ledger_token")
                val message = LedgerRestartProbe.run(targetContext, mode, token)
                finish(Activity.RESULT_OK, Bundle().apply { putString("stream", "$message\nOK (1 test)\n") })
                return
            }
            val core = JUnitCore()
            var index = 0
            val failed = mutableSetOf<Description>()
            fun report(code: Int, d: Description, detail: String? = null) {
                sendStatus(code, Bundle().apply {
                    putString("class", d.className); putString("test", d.methodName)
                    putInt("current", index)
                    putString("id", "LedgerInstrumentationRunner")
                    if (detail != null) putString("stack", detail)
                })
            }
            core.addListener(object : RunListener() {
                override fun testStarted(d: Description) { index++; report(1, d) }
                override fun testFailure(f: Failure) {
                    failed += f.description
                    report(-2, f.description, f.trace)
                }
                override fun testFinished(d: Description) { if (d !in failed) report(0, d) }
            })
            val result = core.run(SqliteLedgerStoreInstrumentationTest::class.java)
            finish(Activity.RESULT_OK, Bundle().apply {
                putString("stream", if (result.wasSuccessful()) "\nOK (${result.runCount} tests)\n"
                    else "\nFAILURES!!! Tests run: ${result.runCount}, Failures: ${result.failureCount}\n")
                putInt("tests", result.runCount); putInt("failures", result.failureCount)
            })
        } catch (failure: Throwable) {
            // Fixture không chứa bí mật; mã lỗi và stack giúp QA phân biệt test lỗi/runner lỗi.
            finish(Activity.RESULT_CANCELED, Bundle().apply {
                putString("shortMsg", failure.javaClass.simpleName)
                putString("stream", "LEDGER_TEST_FAILED: ${failure.message}\n")
            })
        }
    }
}

internal object LedgerTestEnvironment {
    lateinit var instrumentation: Instrumentation
}
