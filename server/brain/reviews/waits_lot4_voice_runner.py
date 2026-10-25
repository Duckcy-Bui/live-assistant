"""Dùng lại runner CPU đã ghim của lô2; chỉ đổi danh sách source cần kiểm giữ nguyên."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.brain.reviews import waits_lot2_voice_runner as runner

runner.FILES = tuple(ROOT / ('server/brain/test_' + n + '.py') for n in (
    'app_adapter', 'approval_nonblocking', 't570_pipeline', 't570_provider_policy', 'vision_context'))

if __name__ == '__main__':
    runner.main()
