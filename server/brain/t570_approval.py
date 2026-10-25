"""JSON GO + SHA lead công bố; KHÔNG phải chữ ký mật mã, không tự cấp GO."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import stat

from .ledger import money
from .t570_plan import digest
from .t570_study import validate_study, limits


def validate_approval(document, plan, day):
    study=validate_study(plan)
    max_run,max_arm,_=limits(study)
    if not isinstance(document,dict):raise ValueError('GO_invalid')
    if (document.get('task')!='T5.70' or document.get('approved_by')!='la-lead' or
            document.get('decision')!='GO' or document.get('day')!=day or
            document.get('plan_sha256')!=plan.get('sha256') or
            not isinstance(document.get('go_ref'),str) or not document['go_ref'].strip()):
        raise ValueError('GO_plan_day_or_authority_mismatch')
    for name in ('max_run_vnd','max_arm_vnd'):
        if isinstance(document.get(name),bool) or money(document.get(name))!=money(plan[name]):
            raise ValueError('GO_cap_mismatch')
    if not 0 < money(document['max_run_vnd']) <= max_run or not 0 < money(document['max_arm_vnd']) <= max_arm:
        raise ValueError('GO_cap_invalid')
    return document


def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('GO_duplicate_key')
        result[key]=value
    return result


@dataclass(frozen=True)
class ApprovalFile:
    path: Path
    sha256: str
    main_root: Path

    def verify(self, plan, day):
        return validate_approval(self.read_document('T5.70'), plan, day)

    def read_document(self, task):
        if task not in {'T5.70','T5.40'}:raise ValueError('GO_task_invalid')
        root=self.main_root.resolve()
        path=self.path.absolute()
        if not path.resolve().is_relative_to(root) or not re.fullmatch('[0-9a-f]{64}',self.sha256):
            raise ValueError('GO_path_or_hash_invalid')
        try:
            # Kiểm loại tệp sau open không được chờ writer của FIFO.
            # O_NONBLOCK không đổi cách đọc file thường đã qua fstat.
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            try:
                before=os.fstat(fd)
                if (not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_uid!=os.getuid() or
                        stat.S_IMODE(before.st_mode)!=0o600 or not 0<before.st_size<=65536):
                    raise ValueError('GO_file_invalid')
                raw=os.read(fd,65537);after=os.fstat(fd)
                stamp=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
                if stamp(before)!=stamp(after) or digest(raw)!=self.sha256:
                    raise ValueError('GO_changed_or_hash_mismatch')
            finally:os.close(fd)
            publication=(root/'status/lead-checks.md').read_text()
            lines={line.strip() for line in publication.splitlines()}
            if (task+' GO-SHA256: '+self.sha256 not in lines or
                    task+' REVOKE-SHA256: '+self.sha256 in lines):
                raise ValueError('GO_not_published_or_revoked')
            document=json.loads(raw,object_pairs_hook=unique_object)
            return document
        except (OSError,UnicodeError,json.JSONDecodeError):
            raise ValueError('GO_unavailable_or_invalid') from None
