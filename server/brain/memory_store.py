"""Ghi chú được xác nhận: atomic replace, flock, epoch chống ghi muộn; không lưu nháp."""
from contextlib import contextmanager
import fcntl
import json
import math
import os
from pathlib import Path
import re
import stat
import time
import weakref
from uuid import uuid4

from .memory_policy import MemoryPolicy
from .memory_schema import MemoryError, PROFILES, content


def identifier(value):
    if not isinstance(value,str) or not re.fullmatch('[a-f0-9]{32}',value): raise MemoryError('invalid_id')
    return value


class MemoryStore:
    def __init__(self,root,policy=None,*,now=time.time):
        self.root=Path(root).absolute()
        self.policy=policy or MemoryPolicy()
        self.now=now
        self.listeners=weakref.WeakSet()
        # Không resolve qua symlink và không sửa chmod file/thư mục lạ.
        missing=[]
        for path in [self.root,*self.root.parents]:
            if path.is_symlink(): raise MemoryError('unsafe_path')
            if not path.exists(): missing.append(path)
        for path in reversed(missing): path.mkdir(mode=0o700)
        self._directory(self.root)
        with self._locked(): pass

    def _directory(self,path):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)!=0o700:
            raise MemoryError('unsafe_directory')

    def _open(self,path,flags):
        fd=os.open(path,flags|os.O_NOFOLLOW,0o600)
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)!=0o600:
            os.close(fd);raise MemoryError('unsafe_file')
        return fd

    @contextmanager
    def _locked(self):
        self._directory(self.root)
        fd=self._open(self.root/'.lock',os.O_CREAT|os.O_RDWR)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)

    def _profile(self,profile):
        if profile not in PROFILES: raise MemoryError('invalid_profile')
        path=self.root/profile
        if not path.exists() and not path.is_symlink(): path.mkdir(mode=0o700)
        self._directory(path)
        return path

    def _read(self,path):
        fd=self._open(path,os.O_RDONLY)
        with os.fdopen(fd,'rb') as source:
            data=source.read(self.policy.max_file_bytes+1)
        if len(data)>self.policy.max_file_bytes: raise MemoryError('file_too_large')
        try:
            def unique(rows):
                d={}
                for k,v in rows:
                    if k in d: raise MemoryError('invalid_file')
                    d[k]=v
                return d
            return json.loads(data,object_pairs_hook=unique)
        except (ValueError,UnicodeError): raise MemoryError('invalid_file') from None

    def _write(self,path,value):
        data=json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()
        if len(data)>self.policy.max_file_bytes: raise MemoryError('file_too_large')
        temporary=path.parent/('.tmp-'+uuid4().hex)
        fd=self._open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL)
        try:
            with os.fdopen(fd,'wb') as out:
                out.write(data);out.flush();os.fsync(out.fileno())
            os.replace(temporary,path)
            directory=os.open(path.parent,os.O_DIRECTORY|os.O_NOFOLLOW)
            try: os.fsync(directory)
            finally: os.close(directory)
            if self._read(path)!=value: raise MemoryError('verify_failed')
        finally:
            if temporary.exists(): temporary.unlink()  # Chỉ file tạm do chính thao tác này tạo.

    def _state(self,path):
        state_path=path/'.state.json'
        if not state_path.exists() and not state_path.is_symlink():
            state={'version':1,'epoch':0,'enabled':False}
            self._write(state_path,state)
            return state
        state=self._read(state_path)
        if (not isinstance(state,dict) or set(state)!={'version','epoch','enabled'} or state['version']!=1 or type(state['version']) is not int or
            type(state['epoch']) is not int or state['epoch']<0 or type(state['enabled']) is not bool):
            raise MemoryError('invalid_state')
        return state

    def _advance(self,path,state):
        state={**state,'epoch':state['epoch']+1}
        self._write(path/'.state.json',state)
        for listener in list(self.listeners): listener.invalidate(path.name)
        return state

    def state(self,profile):
        with self._locked(): return self._state(self._profile(profile))

    def set_enabled(self,profile,enabled,epoch):
        if type(enabled) is not bool: raise MemoryError('invalid_enabled')
        with self._locked():
            path=self._profile(profile);state=self._state(path)
            if type(epoch) is not int or state['epoch']!=epoch: raise MemoryError('stale_epoch')
            return self._advance(path,{**state,'enabled':enabled})

    def _record(self,path,profile,*,for_removal=False):
        record=self._read(path)
        keys={'version','id','session_id','profile_id','revision','created_at','updated_at','expires_at','confirmed','content','scope'}
        if not isinstance(record,dict) or set(record)!=keys: raise MemoryError('invalid_file')
        if record['version']!=1 or type(record['version']) is not int or record['confirmed'] is not True:
            raise MemoryError('invalid_file')
        identifier(record['id'])
        if path.name!=record['id']+'.json' or record['profile_id']!=profile: raise MemoryError('invalid_file')
        if not isinstance(record['session_id'],str) or not 0<len(record['session_id'])<=128: raise MemoryError('invalid_file')
        if type(record['revision']) is not int or record['revision']<1: raise MemoryError('invalid_file')
        for k in ('created_at','updated_at','expires_at'):
            v=record[k]
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v): raise MemoryError('invalid_file')
        if not record['created_at']<=record['updated_at']<record['expires_at']: raise MemoryError('invalid_file')
        # Quyền xóa/hạn lưu không phụ thuộc bộ lọc nội dung hiện tại.
        # Đường bảo trì chỉ trả metadata, không đưa nội dung bị chặn ra ngoài.
        if for_removal: record.pop('content')
        else: record['content']=content(record['content'],self.policy)
        self._scope(record['scope'])
        return record

    def _scope(self,s):
        keys={'kind','start_ms','end_ms','message_count','interrupted_count','missing_ack_count'}
        if not isinstance(s,dict) or set(s)!=keys or not isinstance(s['kind'],str) or s['kind'] not in {'available_session','tail_only','manual'}:
            raise MemoryError('invalid_scope')
        for key in ('message_count','interrupted_count','missing_ack_count'):
            if type(s[key]) is not int or s[key]<0: raise MemoryError('invalid_scope')
        for key in ('start_ms','end_ms'):
            if isinstance(s[key],bool) or not isinstance(s[key],(int,float)) or not math.isfinite(s[key]):
                raise MemoryError('invalid_scope')
        if not 0<=s['start_ms']<=s['end_ms']: raise MemoryError('invalid_scope')

    def _list(self,path,profile,*,expired=False,for_removal=False):
        records=[];warnings=[]
        for file in path.iterdir():
            if not re.fullmatch(r'[a-f0-9]{32}\.json',file.name): continue
            try: record=self._record(file,profile,for_removal=for_removal)
            except (MemoryError,OSError):
                warnings.append('invalid_file');continue
            if expired or record['expires_at']>self.now(): records.append(record)
        return records,warnings

    def list(self,profile):
        with self._locked():
            path=self._profile(profile);rows,warnings=self._list(path,profile)
            return {'state':self._state(path),'notes':sorted(rows,key=lambda r:r['scope']['end_ms'],reverse=True),'warnings':warnings}

    def get(self,profile,note_id):
        identifier(note_id)
        with self._locked():
            path=self._profile(profile)
            try: record=self._record(path/(note_id+'.json'),profile)
            except FileNotFoundError: raise MemoryError('not_found') from None
            if record['expires_at']<=self.now(): raise MemoryError('expired')
            return record,self._state(path)

    def previous(self,profile,session_id):
        result=self.list(profile)
        if not result['state']['enabled']: raise MemoryError('disabled')
        return next((r for r in result['notes'] if r['session_id']!=session_id),None)

    def save(self,profile,note_id,session_id,value,scope,*,epoch,revision,confirmed):
        identifier(note_id);value=content(value,self.policy);self._scope(scope)
        if confirmed is not True: raise MemoryError('confirmation_required')
        if not isinstance(session_id,str) or not 0<len(session_id)<=128: raise MemoryError('invalid_session')
        with self._locked():
            path=self._profile(profile);state=self._state(path)
            if type(epoch) is not int or state['epoch']!=epoch: raise MemoryError('stale_epoch')
            if not state['enabled']: raise MemoryError('disabled')
            target=path/(note_id+'.json');old=None
            if target.exists() or target.is_symlink(): old=self._record(target,profile)
            if type(revision) is not int or (old['revision'] if old else 0)!=revision:
                raise MemoryError('stale_revision')
            if old and old['session_id']!=session_id: raise MemoryError('invalid_session')
            all_rows,_=self._list(path,profile)
            if any(r['session_id']==session_id and r['id']!=note_id for r in all_rows):
                raise MemoryError('session_already_saved')
            now=self.now()
            if old and now < old['updated_at']: raise MemoryError('clock_error')
            record={'version':1,'id':note_id,'session_id':session_id,'profile_id':profile,
                'revision':revision+1,'created_at':old['created_at'] if old else now,'updated_at':now,
                'expires_at':now+self.policy.retention_days*86400,'confirmed':True,'content':value,'scope':scope}
            if len(json.dumps(record,ensure_ascii=False).encode())>self.policy.max_file_bytes:
                raise MemoryError('file_too_large')
            # Epoch được bền vững trước thao tác note; crash/lỗi note không mở cửa cho tác vụ cũ.
            state=self._advance(path,state)
            self._write(target,record)
            removed=self._prune(path,profile)
            return record,state,removed

    def _prune(self,path,profile):
        rows,_=self._list(path,profile,expired=True,for_removal=True)
        alive=sorted((r for r in rows if r['expires_at']>self.now()),key=lambda r:r['updated_at'],reverse=True)
        ids={r['id'] for r in rows if r['expires_at']<=self.now()}|{r['id'] for r in alive[self.policy.max_notes:]}
        for rid in ids:
            target=path/(rid+'.json');target.unlink()
            if target.exists() or target.is_symlink(): raise MemoryError('delete_failed')
        if ids:
            directory=os.open(path,os.O_DIRECTORY|os.O_NOFOLLOW)
            try: os.fsync(directory)
            finally: os.close(directory)
        return len(ids)

    def cleanup(self):
        removed={}
        with self._locked():
            for profile in PROFILES:
                path=self._profile(profile);rows,_=self._list(path,profile,expired=True,for_removal=True)
                if any(r['expires_at']<=self.now() for r in rows) or len(rows)>self.policy.max_notes:
                    self._advance(path,self._state(path))
                    removed[profile]=self._prune(path,profile)
        return removed

    def delete(self,profile,ids,*,epoch,confirmed):
        if confirmed is not True: raise MemoryError('confirmation_required')
        for rid in ids: identifier(rid)
        with self._locked():
            path=self._profile(profile);state=self._state(path)
            if type(epoch) is not int or state['epoch']!=epoch: raise MemoryError('stale_epoch')
            for rid in ids: self._record(path/(rid+'.json'),profile,for_removal=True)
            state=self._advance(path,state)
            for rid in ids:
                target=path/(rid+'.json');target.unlink()
                if target.exists() or target.is_symlink(): raise MemoryError('delete_failed')
            directory=os.open(path,os.O_DIRECTORY|os.O_NOFOLLOW)
            try: os.fsync(directory)
            finally: os.close(directory)
            return state
