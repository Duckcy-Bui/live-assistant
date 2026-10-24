"""GO cache: JSON phê duyệt + SHA công bố, không phải chữ ký mật mã."""
from decimal import Decimal, InvalidOperation
from .t570_approval import ApprovalFile
from .t570_usage import KEY_PATH


class ProbeApprovalFile(ApprovalFile):
    def verify(self, plan, day, *, max_run_vnd, go_ref):
        doc=self.read_document('T5.40')
        fields={'version','task','decision','approved_by','day','plan_sha256',
                'max_run_vnd','requests','key_path','go_ref'}
        if not isinstance(doc,dict) or set(doc)!=fields:
            raise ValueError('GO_shape_invalid')
        if (type(doc['version']) is not int or doc['version']!=1 or
                doc['task']!='T5.40' or doc['decision']!='GO' or doc['approved_by']!='la-lead' or
                doc['day']!=day or doc['plan_sha256']!=plan.get('plan_sha256') or
                type(doc['requests']) is not int or doc['requests']!=3 or
                doc['requests']!=plan.get('requests') or doc['key_path']!=KEY_PATH or
                not isinstance(doc['go_ref'],str) or not doc['go_ref'].strip() or
                doc['go_ref']!=go_ref):
            raise ValueError('GO_plan_day_or_authority_mismatch')
        try:
            cap=Decimal(doc['max_run_vnd']) if type(doc['max_run_vnd']) in (str,int) else Decimal('NaN')
            if (not cap.is_finite() or not 0<cap<=60 or
                    cap!=Decimal(str(max_run_vnd)) or cap!=Decimal(str(plan['max_run_vnd']))):
                raise ValueError('GO_cap_mismatch')
        except (InvalidOperation,TypeError,KeyError):
            raise ValueError('GO_cap_invalid') from None
        return doc
