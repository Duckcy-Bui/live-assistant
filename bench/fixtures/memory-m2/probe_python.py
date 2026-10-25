"""Đối chiếu oracle v2 thật trên fixture reviewer, chỉ ghi mã/kết quả."""
import json
from pathlib import Path
import sys


archive = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(archive / 'android/tools'))
import memory_source_vectors_v2 as oracle

assert oracle.ROOT == archive
rows = json.loads(Path(__file__).with_name('voice-cases.json').read_text())['evasions']
results = []
for row in rows:
    result = oracle.reference(row['text'])
    results.append(dict(id=row['id'], can_send=result['can_send'],
                        sendable_present=result['sendable'] is not None,
                        whole_mask=result['redacted'] == '[ĐÃ CHE]', reasons=result['reasons']))
print(json.dumps(results, ensure_ascii=False, indent=2))
