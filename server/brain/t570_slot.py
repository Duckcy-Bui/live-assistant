"""Slot bền của harness; bổ sung cho GO của lead, không tự cấp quyền chạy."""
import os
from pathlib import Path
import re
import secrets
import stat

from .t570_plan import canonical


class RunSlot:
    """Một file chung cho mọi run; crash/đổi ngày KHÔNG tự thu hồi slot.

    Caller truyền đường trong dự án đã được lead chốt. Không dùng một file riêng
    theo run: như vậy hai run sẽ không loại trừ nhau. Không tự tìm/giết PID cũ.
    """
    def __init__(self, path, *, day):
        self.path, self.day = Path(path), day
        self.fd = None
        self.record = None
        self.guard = None

    def acquire(self, *, go_ref, plan_sha256, port, ledger_day, clean_before,
                daily_remaining_vnd, max_run_vnd, task="T5.70", study=None):
        from .ledger import money
        if self.fd is not None:
            raise ValueError('slot_already_owned')
        if (not isinstance(go_ref, str) or not go_ref.strip() or
                not re.fullmatch('[a-f0-9]{64}', plan_sha256)):
            raise ValueError('slot_GO_required')
        if task not in {'T5.70', 'T5.40'}:
            raise ValueError('slot_task_invalid')
        if not (task == 'T5.40' and port is None) and (type(port) is not int or not 1024 <= port <= 65535 or port == 8770):
            raise ValueError('slot_dedicated_port_required')
        if ledger_day != self.day() or clean_before is not True:
            raise ValueError('slot_day_or_previous_drain')
        # T5.40's separate 60đ GO guard remains unchanged.
        from .t570_study import limits
        if task!='T5.70' and study is not None:raise ValueError('slot_study_invalid')
        limit = limits(study)[0] if task == 'T5.70' else 1500
        if not 0 < money(max_run_vnd) <= limit or money(daily_remaining_vnd) < money(max_run_vnd):
            raise ValueError('slot_daily_headroom')
        record = dict(task=task, go_ref=go_ref, plan_sha256=plan_sha256,
                      port=port, day=ledger_day, max_run_vnd=str(money(max_run_vnd)),
                      owner=secrets.token_hex(16), pid=os.getpid(), state='held')
        if study is not None:record['study']=study
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            raw = canonical(record)
            with os.fdopen(os.dup(fd), 'wb') as out:
                out.write(raw); out.flush(); os.fsync(out.fileno())
            parent = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try: os.fsync(parent)
            finally: os.close(parent)
        except BaseException:
            os.close(fd)  # file vẫn giữ để lead kiểm, không âm thầm thu hồi
            raise
        self.fd, self.record = fd, record
        return {k:v for k,v in record.items() if k != 'owner'}

    def require(self, *, same_day=True):
        if self.fd is None:
            raise ValueError('slot_not_owned')
        st, actual = os.fstat(self.fd), os.stat(self.path, follow_symlinks=False)
        if (not stat.S_ISREG(actual.st_mode) or actual.st_nlink != 1 or
                (st.st_dev, st.st_ino) != (actual.st_dev, actual.st_ino) or
                os.pread(self.fd, 8192, 0) != canonical(self.record)):
            raise ValueError('slot_changed')
        if same_day and self.day() != self.record['day']:
            raise ValueError('day_changed')
        if same_day and self.guard is not None:self.guard()

    def release(self, *, lead_ref, finalization):
        """Chỉ sau lệnh lead mới; không được gọi tự động bởi finalizer/finally."""
        self.require(same_day=False)
        if self.record['task'] != 'T5.70':
            raise ValueError('slot_probe_release_requires_lead_review')
        if (not isinstance(lead_ref, str) or not lead_ref.strip() or
                lead_ref == self.record['go_ref'] or
                finalization.get('state') != 'SNAPSHOTS_COMPLETE' or
                finalization.get('shutdown', {}).get('stopped') is not True):
            raise ValueError('slot_release_needs_lead_and_finalization')
        # Kể cả crash rồi khôi phục: không dùng snapshot GPU cũ để trả slot.
        from .t570_environment import probe_environment
        try:
            current=probe_environment(self.record['port'])
        except Exception:
            raise ValueError('slot_release_cleanup_unverified') from None
        runtime=self.path.parent/('t570-'+self.record['plan_sha256'][:12])/'vieneu.sock'
        if (current.get('compute_pids')!=[] or current.get('listening') is not False or
                runtime.exists() or runtime.is_symlink()):
            raise ValueError('slot_release_environment_not_clean')
        os.unlink(self.path)
        parent = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(parent)
        finally: os.close(parent)
        os.close(self.fd)
        self.fd = None

    def release_probe(self, *, cleanup):
        """Lead12:10: T5.40 tự trả sau khi không còn I/O/pending, kể cả run lỗi.

        Không chứng minh đối soát/shop đã hết tiền trễ. T5.70 giữ luật release cũ.
        """
        self.require(same_day=False)
        if self.record['task']!='T5.40':
            raise ValueError('slot_probe_task_required')
        if (cleanup.get('provider_closed') is not True or
                cleanup.get('engine_pending') is not False or
                cleanup.get('pending_ids')!=[] or
                type(cleanup.get('reserved_count')) is not int or cleanup['reserved_count']!=0):
            raise ValueError('slot_probe_cleanup_unverified')
        os.unlink(self.path)
        parent=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(parent)
        finally:os.close(parent)
        os.close(self.fd)
        self.fd=None

    def abandon_handle(self):
        """Đóng FD nhưng GIỮ file: lỗi/crash không giải phóng slot cho run khác."""
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
