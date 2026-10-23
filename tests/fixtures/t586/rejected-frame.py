"""Probe contract: bất kỳ FRAME_IN nào cũng tiêu thụ slot meta tự gửi. Chỉ fake, không socket."""
import json
from server.app.protocol import FrameIn
from server.app.fakes import fake_factories
from server.app.session import AppSession

vf, bf = fake_factories()
s = AppSession('s_qa_t586', vf, bf)
s.controls['vision'] = 'paused'
s.on_frame_meta({'req_id': 0, 'frame_seq': 7, 'source_epoch': 1, 'baseline_id': 1, 'revision': 1})
s.on_frame(FrameIn(seq=7, t_ms=1, width=16, height=9, diff_bp=0, reason=2, req_id=0, jpeg=b'\xff\xd8fixture'))
print(json.dumps({'dropped_vision': s.stats.frames_dropped_vision,
                  'pending_meta_after_rejected_frame': s._meta_tu_gui}, sort_keys=True))
assert s._meta_tu_gui is None, 'FRAME_IN bị bỏ do vision paused vẫn phải xóa slot metadata theo contract'
