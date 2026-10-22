"""VC01..14: nhận cả câu từ người dùng, không tìm từ khoá trong ảnh/lời model."""
from dataclasses import dataclass
import re
import unicodedata


def words(text):
    text = unicodedata.normalize('NFC', text).lower()
    return ' '.join(re.sub(r'[^\w\s]|_', ' ', text).split())


def polite(text):
    text = words(text)
    # Chỉ bỏ các cụm lịch sự ở biên; giữ phủ định và đối tượng bên trong câu.
    while True:
        old = text
        text = re.sub(r'^(?:bạn hãy|hãy|làm ơn|xin|bạn) ', '', text)
        text = re.sub(r' (?:giúp tôi|giúp mình|nhé|với|ạ)$', '', text)
        if old == text:
            return text


@dataclass(frozen=True)
class Command:
    action: str
    target: str | None = None
    reply: str | None = None
    content: str | None = None
    speak: bool = True


PROFILES = {'code':'code', 'lập trình':'code', 'nestwidget':'nestwidget',
            'nghiên cứu nestwidget':'nestwidget', 'viết tài liệu':'viet-tai-lieu',
            'soạn tài liệu':'viet-tai-lieu', 'chung':'chung'}
PHRASES = {
    'memory_recall': ('lần trước mình dừng ở đâu','buổi trước tôi đang làm tới đâu','nhắc lại việc đang dở lần trước','mình tiếp tục việc hôm trước từ đâu'),
    'memory_summary': ('tóm tắt buổi','tóm tắt buổi làm việc này','nhắc ngắn những việc mình vừa làm'),
    'memory_summary_day': ('tổng kết cuộc trò chuyện hôm nay',),
    'memory_summary_stop': ('tóm tắt rồi dừng phiên',),
    'pause_listen': ('tạm dừng nghe','ngừng nghe tôi một lát','tắt nghe','đừng nghe nữa'),
    'resume_listen': ('tiếp tục nghe','bật micro trở lại','bật nghe trở lại'),
    'pause_vision': ('tạm dừng nhìn','ngừng xem màn hình một lát','đừng nhìn nữa','tắt nhìn'),
    'resume_vision': ('tiếp tục nhìn','xem màn hình tiếp','bật nhìn trở lại','xem lại cửa sổ đi'),
    'repeat': ('nói lại','nhắc lại phần vừa nói','tôi muốn nghe lại câu trả lời'),
    'repeat_last': ('nói lại câu cuối',),
    'interrupt': ('dừng câu trả lời','hủy câu trả lời này','huỷ câu trả lời này','ngừng nói câu này'),
    'short_stop': ('thôi','dừng','dừng lại','im đi'),
    'stop_session': ('dừng phiên','kết thúc phiên','kết thúc buổi trò chuyện này','dừng phiên ngay'),
}


def parse_command(text):
    """None = nội dung thường; clarify = giữ quyền/trạng thái và hỏi tại máy."""
    raw = text.strip().rstrip('.!?… ')
    if len(raw) > 1 and raw[0] in '\"“‘' and raw[-1] in '\"”’':
        if parse_command(raw[1:-1]):
            return Command('clarify', reply='Bạn muốn thực hiện lệnh này hay đang nhắc đến câu nói?')
        return None
    norm = polite(text)
    if not norm:
        return None
    if norm in {'nghe lại','nghe lại câu này'}:
        return Command('clarify',reply='Bạn muốn nghe lại câu trả lời hay bật nghe?')
    if norm == 'nói lại và nghĩ kỹ hơn' or norm == 'nói lại và nghĩ kĩ hơn':
        return Command('clarify',reply='Bạn muốn nghe nguyên câu cũ hay nhận phân tích mới?',speak=False)
    if norm == 'tạm dừng nhìn nhưng cứ nghe tôi':
        return Command('pause_vision')
    if norm == 'tạm dừng nhìn rồi tiếp tục nhìn ngay':
        return Command('pause_vision_clarify',reply='Bạn muốn tạm dừng nhìn hay tiếp tục nhìn?')
    if norm == 'dừng phiên rồi bật nghe lại':
        return Command('stop_session',speak=False)

    # Câu ghép đã mô tả rõ: đổi hồ sơ rồi dùng model nặng cho một câu hỏi.
    compound = re.split(r'\s+rồi\s+', unicodedata.normalize('NFC',text), maxsplit=1, flags=re.I)
    if len(compound) == 2:
        first, second = parse_command(compound[0]), parse_command(compound[1])
        if first and first.action == 'profile' and second and second.action == 'deep_content':
            return Command('profile_content',target=first.target,content=second.content)

    result = None
    for action, phrases in PHRASES.items():
        if norm in phrases:
            result = Command(action,speak=action not in {'interrupt','short_stop','stop_session'})
            break
    if result is None:
        match = re.fullmatch(r'(?:chuyển(?: sang)?|đổi(?: sang)?|dùng|quay lại) (?:chế độ|hồ sơ)(?: (.*))?',norm)
        if not match:
            match = re.fullmatch(r'(?:chuyển sang|đổi sang) (.*)',norm)
        if match:
            target = match.group(1)
            if not target:
                result = Command('clarify',reply='Bạn muốn chuyển sang hồ sơ nào?')
            elif target in PROFILES:
                result = Command('profile',target=PROFILES[target])
            else:
                result = Command('clarify',reply='Chưa có hồ sơ đó. Bạn muốn chọn Code, Nghiên cứu NestWidget, Viết tài liệu hay Chung?')
    if result:
        return result

    # VC09 đứng riêng không gọi LLM; có nội dung thì chỉ gọi cho chính nội dung đó.
    deep = re.fullmatch(r'(?:nghĩ (?:kĩ|kỹ)(?: đi)?|suy nghĩ (?:kĩ|kỹ) trước khi trả lời|dùng model nặng cho câu này)(?: (.+))?',norm)
    if deep:
        return Command('deep_content',content=text) if deep.group(1) else Command('deep_next')
    return None
