package vn.live.assistant.brain

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import android.os.SystemClock

class AndroidBrainClock : BrainClock {
    override fun wallMillis() = System.currentTimeMillis()
    override fun monotonicMillis() = SystemClock.elapsedRealtime()
}

/** DB riêng app, không lưu prompt/ảnh/key. Schema v1 đã kiểm A06; migration v2 cần lượt instrumentation riêng. */
class SqliteLedgerStore(context: Context) : LedgerStore, AutoCloseable {
    private val helper = object : SQLiteOpenHelper(context.applicationContext, "brain-ledger-v1.db", null, 2) {
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL("""CREATE TABLE requests (
                id TEXT PRIMARY KEY, day TEXT NOT NULL, reserved TEXT NOT NULL, amount TEXT NOT NULL,
                status TEXT NOT NULL, bucket TEXT, speculative INTEGER NOT NULL,
                wall_ms INTEGER NOT NULL, mono_ms INTEGER NOT NULL, run_id TEXT, run_cap_vnd TEXT)""")
        }
        override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
            check(oldVersion == 1 && newVersion == 2) { "ledger_migration_required" }
            // Chỉ thêm cột; dòng cũ giữ nguyên tiền/status và run=null, không đoán cohort.
            db.execSQL("ALTER TABLE requests ADD COLUMN run_id TEXT")
            db.execSQL("ALTER TABLE requests ADD COLUMN run_cap_vnd TEXT")
        }
    }.apply { setWriteAheadLoggingEnabled(true) }

    override fun <T> transaction(block: LedgerTransaction.() -> T): T {
        val db = helper.writableDatabase
        db.beginTransaction()
        try {
            val tx = object : LedgerTransaction {
                override fun requests(): List<LedgerRequest> {
                    val rows = mutableListOf<LedgerRequest>()
                    db.rawQuery("SELECT id,day,reserved,amount,status,bucket,speculative,wall_ms,mono_ms,run_id,run_cap_vnd FROM requests", null).use { c ->
                        while (c.moveToNext()) rows += LedgerRequest(c.getString(0), c.getString(1),
                            Money.parse(c.getString(2)), Money.parse(c.getString(3)), CostStatus.parse(c.getString(4)),
                            if (c.isNull(5)) null else c.getString(5), c.getInt(6) == 1, c.getLong(7), c.getLong(8),
                            if (c.isNull(9)) null else c.getString(9),
                            if (c.isNull(10)) null else Money.parse(c.getString(10)))
                    }
                    return rows
                }
                override fun insert(request: LedgerRequest) {
                    db.insertOrThrow("requests", null, values(request))
                }
                override fun update(request: LedgerRequest) {
                    check(db.update("requests", values(request), "id=?", arrayOf(request.id)) == 1) { "ledger_row_missing" }
                }
            }
            val result = tx.block()
            db.setTransactionSuccessful()
            return result
        } finally { db.endTransaction() }
    }
    private fun values(r: LedgerRequest) = ContentValues().apply {
        put("id", r.id); put("day", r.day); put("reserved", Money.text(r.reserved)); put("amount", Money.text(r.amount))
        put("status", r.status.wire); put("bucket", r.bucket); put("speculative", if (r.speculative) 1 else 0)
        put("wall_ms", r.wallMillis); put("mono_ms", r.monotonicMillis)
        put("run_id", r.runId); put("run_cap_vnd", r.runCapVnd?.let(Money::text))
    }
    override fun close() = helper.close()
}
