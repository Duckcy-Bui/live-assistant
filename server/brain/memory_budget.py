"""Quỹ nhớ là phần con quỹ giờ/ngày, giao dịch cùng ledger; không chứa ghi chú."""
import asyncio
from decimal import Decimal


class MemoryAccounting:
    def _init_memory(self,conn):
        conn.execute('CREATE TABLE IF NOT EXISTS memory_groups (id TEXT PRIMARY KEY, wall REAL, mono REAL, '
            'window_s REAL, hour_cap TEXT, llm_hold TEXT, tts_hold TEXT, closed INTEGER, '
            'kind TEXT, speech INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0, speech_wall REAL, speech_mono REAL)')

    def _memory_groups(self,conn):
        cols=('id','wall','mono','window_s','hour_cap','llm_hold','tts_hold','closed','kind','speech','attempts','speech_wall','speech_mono')
        return [dict(zip(cols,row)) for row in conn.execute('SELECT * FROM memory_groups')]

    def _memory_holds(self,conn):
        return [g for g in self._memory_groups(conn) if not g['closed'] and self._age(g['wall'],g['mono'])<g['window_s']]

    def _memory_snapshot(self,conn,p):
        groups=self._memory_groups(conn)
        live=[g for g in groups if self._age(g['wall'],g['mono'])<p.window_s]
        held=sum((Decimal(g['llm_hold'])+Decimal(g['tts_hold']) for g in self._memory_holds(conn)),Decimal(0))
        return {'generations':sum(g['kind']=='summary' for g in live),
            'speeches':sum(bool(g['speech']) and self._age(g['speech_wall'],g['speech_mono'])<p.window_s for g in groups),
            'held_vnd':float(held),'memory_vnd':float(self._rolling_amount(conn,p.window_s,source='memory'))}

    def memory_snapshot(self,p):
        with self._connect() as conn: return self._memory_snapshot(conn,p)

    def begin_memory(self,group_id,p,*,summary,speak):
        with self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            snap=self._memory_snapshot(conn,p)
            llm=Decimal(str(p.llm_reserve_vnd)) if summary else Decimal(0)
            tts=Decimal(str(p.tts_reserve_vnd)) if speak else Decimal(0)
            upper=llm+tts
            if (summary and snap['generations']>=p.max_generations or
                speak and snap['speeches']>=p.max_speech_groups or
                Decimal(str(snap['memory_vnd']))+Decimal(str(snap['held_vnd']))+upper>Decimal(str(p.memory_vnd)) or
                self._rolling_amount(conn,p.window_s)+upper>Decimal(str(p.hour_vnd)) or
                not self._admit_general(conn,upper,self.day())): return False
            if conn.execute('SELECT 1 FROM memory_groups WHERE id=?',(group_id,)).fetchone(): return False
            conn.execute('INSERT INTO memory_groups (id,wall,mono,window_s,hour_cap,llm_hold,tts_hold,closed,kind) '
                'VALUES (?,?,?,?,?,?,?,0,?)',(group_id,self.clock.wall(),self.clock.mono(),p.window_s,
                    str(p.hour_vnd),str(llm),str(tts),'summary' if summary else 'recall'))
            return True

    async def reserve_memory(self,rid,upper,group_id,stage,p):
        amount=Decimal(str(upper))
        if not amount.is_finite() or amount<0 or stage not in {'llm','tts'}: raise ValueError('Memory reserve không hợp lệ')
        task=asyncio.create_task(asyncio.to_thread(self._reserve_memory,rid,amount,group_id,stage,p))
        try: return await asyncio.shield(task)
        except asyncio.CancelledError:
            def completed(result):
                if not result.cancelled() and result.exception() is None and result.result(): self.mark_unknown(rid)
            task.add_done_callback(completed)
            raise

    def _reserve_memory(self,rid,amount,group_id,stage,p):
        with self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            group=next((g for g in self._memory_holds(conn) if g['id']==group_id),None)
            if group is None or conn.execute('SELECT 1 FROM requests WHERE id=?',(rid,)).fetchone(): return False
            if stage=='llm' and (group['kind']!='summary' or group['attempts']>=2): return False
            hold=Decimal(group[stage+'_hold']);snap=self._memory_snapshot(conn,p)
            if amount>0 and (amount>hold or Decimal(str(snap['memory_vnd']))+Decimal(str(snap['held_vnd']))>Decimal(str(p.memory_vnd))
                or not self._admit_general(conn,Decimal(0),self.day())): return False
            if stage=='tts' and amount>0 and not group['speech']:
                if snap['speeches']>=p.max_speech_groups: return False
                conn.execute('UPDATE memory_groups SET speech=1,speech_wall=?,speech_mono=? WHERE id=?',
                    (self.clock.wall(),self.clock.mono(),group_id))
            if stage=='llm': conn.execute('UPDATE memory_groups SET attempts=attempts+1 WHERE id=?',(group_id,))
            conn.execute('INSERT INTO requests (id,day,reserved,amount,status,bucket) VALUES (?,?,?,?,?,NULL)',
                (rid,self.day(),str(amount),str(amount),'reserved'))
            self._stamp_request(conn,rid,'memory',group_id,stage)
            conn.execute('UPDATE memory_groups SET '+stage+'_hold=? WHERE id=?',(str(hold-amount),group_id))
            return True

    def finish_memory_llm(self,group_id):
        with self._connect() as conn: conn.execute("UPDATE memory_groups SET llm_hold='0' WHERE id=?",(group_id,))

    def close_memory(self,group_id):
        with self._connect() as conn:
            conn.execute("UPDATE memory_groups SET closed=1,llm_hold='0',tts_hold='0' WHERE id=?",(group_id,))


class MemoryGate:
    def __init__(self,ledger,group_id,stage,policy,eligible,on_request):
        self.ledger,self.group_id,self.stage,self.policy=ledger,group_id,stage,policy
        self.eligible,self.on_request=eligible,on_request
    async def reserve(self,rid,upper):
        if not self.eligible(): return False
        self.on_request(rid)
        return await self.ledger.reserve_memory(rid,upper,self.group_id,self.stage,self.policy)
    def settle(self,rid,amount,status): self.ledger.settle(rid,amount,status)
    def mark_unknown(self,rid): self.ledger.mark_unknown(rid)
