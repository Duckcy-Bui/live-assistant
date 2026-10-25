"""Dữ liệu plain text hữu hạn; lọc trước model và trước lưu, không đọc key để so."""
import json
import re
import unicodedata
from .memory_secret_labels import secret_labels

PROFILES={'code','nestwidget','viet-tai-lieu','chung'}
SOURCES={'user_reported','assistant_said','user_confirmed'}


class MemoryError(ValueError):
    pass


def safe_text(text):
    if not isinstance(text,str): raise MemoryError('invalid_content')
    text=unicodedata.normalize('NFC',text)
    if any(ord(c)<32 and c not in '\n\t' for c in text): raise MemoryError('invalid_content')
    # Chặn mẫu credential/binary/transcript rõ ràng; không lưu hay echo phần khớp.
    patterns=(r'(?i)\b(?:sk-|AIza|ghp_|github_pat_)[A-Za-z0-9_-]{8,}',
        r'(?i)(?:api[_ -]?key|password|passwd|secret|authorization|mật\s*khẩu|khóa\s*api|khoá\s*api)\s*(?:[:=]|\blà\b|\bis\b)\s*\S+',
        r'(?i)\bbearer\s+\S+',r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
        r'(?i)data:(?:image|audio)/',r'[A-Za-z0-9+/=_-]{48,}',
        r'(?im)^\s*(?:user|assistant|system|người dùng|trợ lý)\s*:',
        r'<[^>]+>',r'```')
    if any(re.search(p,text) for p in patterns) or secret_labels(text): raise MemoryError('unsafe_content')
    return text.strip()


def content(value,p):
    keys={'title','goal','done','pending','next_step','uncertain'}
    if not isinstance(value,dict) or set(value)!=keys: raise MemoryError('invalid_content')
    out={k:safe_text(value[k]) for k in ('title','goal','next_step')}
    if not out['title'] or len(out['title'])>p.max_title_chars or len(out['title'].split())>p.max_title_words:
        raise MemoryError('invalid_title')
    if len(out['next_step'])>p.max_next_chars: raise MemoryError('invalid_next_step')
    for name,limit in (('pending',p.max_pending),('uncertain',p.max_uncertain)):
        if not isinstance(value[name],list) or len(value[name])>limit: raise MemoryError('invalid_content')
        out[name]=[safe_text(x) for x in value[name]]
        if any(not x for x in out[name]): raise MemoryError('invalid_content')
    if not isinstance(value['done'],list) or len(value['done'])>p.max_done: raise MemoryError('invalid_content')
    out['done']=[]
    for row in value['done']:
        if not isinstance(row,dict) or set(row)!={'text','source'} or not isinstance(row['source'],str) or row['source'] not in SOURCES:
            raise MemoryError('invalid_source')
        text=safe_text(row['text'])
        if not text: raise MemoryError('invalid_content')
        out['done'].append({'text':text,'source':row['source']})
    size=sum(len(out[k]) for k in ('title','goal','next_step'))
    size+=sum(len(x) for k in ('pending','uncertain') for x in out[k])+sum(len(x['text']) for x in out['done'])
    if size>p.max_content_chars: raise MemoryError('content_too_large')
    return out


def parse_summary(text,p):
    def pairs(rows):
        d={}
        for k,v in rows:
            if k in d: raise MemoryError('invalid_json')
            d[k]=v
        return d
    try: return content(json.loads(text,object_pairs_hook=pairs),p)
    except (TypeError,ValueError): raise MemoryError('invalid_summary') from None
