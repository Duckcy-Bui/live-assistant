"""Hạn mức quan sát bền vững, giao dịch chung SQLite với ledger ngày; không lưu nội dung."""
import asyncio
from decimal import Decimal
import time


class Clock:
    def wall(self): return time.time()
    def mono(self): return time.monotonic()


class ObserveAccounting:
    def _init_observe(self, conn):
        conn.execute('CREATE TABLE IF NOT EXISTS request_clock (id TEXT PRIMARY KEY, wall REAL, mono REAL, '
                     'source TEXT, group_id TEXT, stage TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS observe_groups (id TEXT PRIMARY KEY, wall REAL, mono REAL, '
                     'window_s REAL, hour_cap TEXT, llm_hold TEXT, tts_hold TEXT, closed INTEGER, '
                     'speech INTEGER DEFAULT 0, end_wall REAL, end_mono REAL, '
                     'llm_wall REAL, llm_mono REAL, speech_wall REAL, speech_mono REAL)')
        columns={row[1] for row in conn.execute('PRAGMA table_info(observe_groups)')}
        for column in ('llm_wall','llm_mono','speech_wall','speech_mono'):
            if column not in columns: conn.execute(f'ALTER TABLE observe_groups ADD COLUMN {column} REAL')
        conn.execute('CREATE TABLE IF NOT EXISTS observe_frames (group_id TEXT, wall REAL, mono REAL)')
        conn.execute('CREATE TABLE IF NOT EXISTS observe_seen (kind TEXT, key TEXT, wall REAL, mono REAL, PRIMARY KEY(kind,key))')
        # Không biết giờ request cũ: tính vào giờ đầu sau migration, không giả số đã dùng bằng 0.
        conn.execute("INSERT OR IGNORE INTO request_clock SELECT id, ?, ?, 'dialogue', NULL, NULL FROM requests",
                     (self.clock.wall(), self.clock.mono()))

    def _age(self, wall, mono):
        # Monotonic cho lúc chạy; sau restart vẫn cùng clock máy. Đồng hồ lùi/reboot: giữ tiền
        # bảo thủ thay vì cho hết hạn sớm; không tự bỏ unknown nếu chưa xác định được tuổi.
        return max(0, min(self.clock.wall() - wall, self.clock.mono() - mono))

    def _groups(self, conn):
        cols=('id','wall','mono','window_s','hour_cap','llm_hold','tts_hold','closed','speech','end_wall','end_mono',
              'llm_wall','llm_mono','speech_wall','speech_mono')
        return [dict(zip(cols,row)) for row in conn.execute('SELECT * FROM observe_groups')]

    def _holds(self, conn):
        return [g for g in self._groups(conn) if not g['closed'] and self._age(g['wall'],g['mono']) < g['window_s']]

    def _rolling_amount(self, conn, window, *, source=None):
        rows=conn.execute('SELECT r.amount,c.wall,c.mono,c.source FROM requests r JOIN request_clock c ON r.id=c.id')
        return sum((Decimal(amount) for amount,wall,mono,src in rows
                    if self._age(wall,mono) < window and (source is None or src==source)),Decimal(0))

    def _admit_general(self, conn, amount, day):
        holds=self._holds(conn)+self._memory_holds(conn)
        held=sum((Decimal(g['llm_hold'])+Decimal(g['tts_hold']) for g in holds),Decimal(0))
        daily=sum((Decimal(r[0]) for r in conn.execute('SELECT amount FROM requests WHERE day=?',(day,))),Decimal(0))
        if daily+held+amount > self.cap:
            return False
        policies=[(g['window_s'],Decimal(g['hour_cap'])) for g in holds]
        if self.observe_policy is not None:
            policies.append((self.observe_policy.window_s,Decimal(str(self.observe_policy.hour_vnd))))
        if self.memory_policy is not None:
            policies.append((self.memory_policy.window_s,Decimal(str(self.memory_policy.hour_vnd))))
        return all(self._rolling_amount(conn,window)+held+amount <= cap for window,cap in policies)

    def _stamp_request(self, conn, request_id, source='dialogue', group_id=None, stage=None):
        conn.execute('INSERT INTO request_clock VALUES (?,?,?,?,?,?)',
                     (request_id,self.clock.wall(),self.clock.mono(),source,group_id,stage))

    def observe_snapshot(self, policy):
        with self._connect() as conn:
            return self._observe_snapshot(conn,policy)

    def _observe_snapshot(self, conn, policy):
        all_groups=self._groups(conn)
        groups=[g for g in all_groups if self._age(g['wall'],g['mono']) < policy.window_s or
                (g['llm_wall'] is not None and self._age(g['llm_wall'],g['llm_mono'])<policy.window_s)]
        holds=self._holds(conn)
        held=sum((Decimal(g['llm_hold'])+Decimal(g['tts_hold']) for g in holds),Decimal(0))
        frames=[r for r in conn.execute('SELECT wall,mono FROM observe_frames') if self._age(*r)<policy.window_s]
        speech=[g for g in all_groups if g['speech'] and self._age(
            g['speech_wall'] if g['speech_wall'] is not None else g['wall'],
            g['speech_mono'] if g['speech_mono'] is not None else g['mono'])<policy.window_s]
        def frees_slot(remaining, limit):
            # Khi config hạ trần, có thể phải đợi nhiều hơn một lượt hết hạn.
            return sorted(remaining)[len(remaining)-limit] if len(remaining)>=limit else 0
        view_left=[max(policy.window_s-self._age(g['wall'],g['mono']),
            policy.window_s-self._age(g['llm_wall'],g['llm_mono']) if g['llm_wall'] is not None else 0) for g in groups]
        speech_left=[policy.window_s-self._age(
            g['speech_wall'] if g['speech_wall'] is not None else g['wall'],
            g['speech_mono'] if g['speech_mono'] is not None else g['mono']) for g in speech]
        frame_left=[policy.window_s-self._age(*r) for r in frames]
        rate_wait=max(frees_slot(view_left,policy.max_views),frees_slot(speech_left,policy.max_speeches),
                      frees_slot(frame_left,policy.max_frames))
        return {'rate_limit_wait_s':rate_wait,'views':len(groups),'speeches':len(speech),'frames':len(frames),'held_vnd':float(held),
                'observe_vnd':float(self._rolling_amount(conn,policy.window_s,source='observe')),
                'hour_vnd':float(self._rolling_amount(conn,policy.window_s)),
                'view_wait_s':max([0]+[policy.view_cooldown_s-self._age(g['wall'],g['mono']) for g in groups]),
                'speech_wait_s':max([0]+[policy.speech_cooldown_s-self._age(
                    g['end_wall'] if g['end_wall'] is not None else g['wall'],
                    g['end_mono'] if g['end_mono'] is not None else g['mono']) for g in speech]),
                'active':bool(holds)}

    def begin_observe(self, group_id, policy):
        with self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            snap=self._observe_snapshot(conn,policy)
            upper=Decimal(str(policy.llm_reserve_vnd))+Decimal(str(policy.tts_reserve_vnd))
            if (snap['active'] or snap['views']>=policy.max_views or snap['speeches']>=policy.max_speeches or
                snap['frames']>=policy.max_frames or snap['view_wait_s']>0 or snap['speech_wait_s']>0 or
                Decimal(str(snap['observe_vnd']))+upper>Decimal(str(policy.observe_vnd)) or
                Decimal(str(snap['hour_vnd']))+upper>Decimal(str(policy.hour_vnd)) or
                not self._admit_general(conn,upper,self.day())):
                return False
            if conn.execute('SELECT 1 FROM observe_groups WHERE id=?',(group_id,)).fetchone(): return False
            conn.execute('INSERT INTO observe_groups (id,wall,mono,window_s,hour_cap,llm_hold,tts_hold,closed) '
                         'VALUES (?,?,?,?,?,?,?,0)',(group_id,self.clock.wall(),self.clock.mono(),policy.window_s,
                         str(policy.hour_vnd),str(policy.llm_reserve_vnd),str(policy.tts_reserve_vnd)))
            return True

    def observe_frame(self, group_id, policy):
        with self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            if not any(g['id']==group_id for g in self._holds(conn)): return False
            snap=self._observe_snapshot(conn,policy)
            count=conn.execute('SELECT COUNT(*) FROM observe_frames WHERE group_id=?',(group_id,)).fetchone()[0]
            if count>=policy.max_group_frames or snap['frames']>=policy.max_frames: return False
            conn.execute('INSERT INTO observe_frames VALUES (?,?,?)',(group_id,self.clock.wall(),self.clock.mono()))
            return True

    async def reserve_observe(self, request_id, upper_vnd, group_id, stage, policy):
        amount=Decimal(str(upper_vnd))
        if not amount.is_finite() or amount<0 or stage not in {'llm','tts'}: raise ValueError('Reserve observe không hợp lệ')
        task=asyncio.create_task(asyncio.to_thread(self._reserve_observe,request_id,amount,group_id,stage,policy))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            def completed(result):
                if not result.cancelled() and result.exception() is None and result.result(): self.mark_unknown(request_id)
            task.add_done_callback(completed)
            raise

    def _reserve_observe(self, request_id, amount, group_id, stage, policy):
        with self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            group=next((g for g in self._holds(conn) if g['id']==group_id),None)
            if group is None or conn.execute('SELECT 1 FROM requests WHERE id=?',(request_id,)).fetchone(): return False
            if stage=='llm' and conn.execute("SELECT 1 FROM request_clock WHERE group_id=? AND stage='llm'",(group_id,)).fetchone():
                return False
            hold=Decimal(group[stage+'_hold'])
            snap=self._observe_snapshot(conn,policy)
            if amount>0 and (amount>hold or Decimal(str(snap['observe_vnd']))+Decimal(str(snap['held_vnd']))>Decimal(str(policy.observe_vnd))
                or not self._admit_general(conn,Decimal(0),self.day())): return False
            if stage=='tts' and not group['speech']:
                if snap['speeches']>=policy.max_speeches or snap['speech_wait_s']>0: return False
                conn.execute('UPDATE observe_groups SET speech=1,speech_wall=?,speech_mono=? WHERE id=?',
                             (self.clock.wall(),self.clock.mono(),group_id))
            if stage=='llm':
                conn.execute('UPDATE observe_groups SET llm_wall=?,llm_mono=? WHERE id=?',
                             (self.clock.wall(),self.clock.mono(),group_id))
            conn.execute('INSERT INTO requests (id,day,reserved,amount,status,bucket) VALUES (?,?,?,?,?,?)',
                         (request_id,self.day(),str(amount),str(amount),'reserved',None))
            self._stamp_request(conn,request_id,'observe',group_id,stage)
            column='llm_hold' if stage=='llm' else 'tts_hold'
            conn.execute(f'UPDATE observe_groups SET {column}=? WHERE id=?',(str(hold-amount),group_id))
            return True

    def finish_observe_llm(self, group_id):
        with self._connect() as conn:
            conn.execute("UPDATE observe_groups SET llm_hold='0' WHERE id=?",(group_id,))

    def close_observe(self, group_id):
        with self._connect() as conn:
            conn.execute("UPDATE observe_groups SET closed=1,llm_hold='0',tts_hold='0',end_wall=?,end_mono=? "
                         'WHERE id=? AND closed=0',(self.clock.wall(),self.clock.mono(),group_id))

    def observe_seen(self, kind, key, window):
        with self._connect() as conn:
            row=conn.execute('SELECT wall,mono FROM observe_seen WHERE kind=? AND key=?',(kind,key)).fetchone()
        return row is not None and self._age(*row)<window

    def mark_observe_seen(self, kind, key):
        with self._connect() as conn:
            conn.execute('INSERT OR REPLACE INTO observe_seen VALUES (?,?,?,?)',
                         (kind,key,self.clock.wall(),self.clock.mono()))


class ObserveGate:
    def __init__(self, ledger, group_id, stage, policy, eligible=lambda:True, on_request=lambda rid:None):
        self.ledger,self.group_id,self.stage,self.policy,self.eligible=ledger,group_id,stage,policy,eligible
        self.on_request=on_request
    async def reserve(self, request_id, upper_vnd):
        if not self.eligible(): return False
        self.on_request(request_id)  # Bao gồm reserve bị hủy; event voice.cost có thể đến sau stop.
        return await self.ledger.reserve_observe(request_id,upper_vnd,self.group_id,self.stage,self.policy)
    def settle(self, request_id, vnd, status): self.ledger.settle(request_id,vnd,status)
    def mark_unknown(self, request_id): self.ledger.mark_unknown(request_id)
