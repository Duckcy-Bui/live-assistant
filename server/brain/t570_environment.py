"""Cổng CPU/GPU của harness. Import không chạy lệnh; test inject probe giả."""
import asyncio
import os
from pathlib import Path
import socket
import subprocess


def probe_environment(port=8770):
    # Cùng mục đích other_gpu_users trong bargein_bench, nhưng lấy PID compute
    # trực tiếp; không thu/ghi argv hay tên tiến trình của người khác.
    out = subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],
                         capture_output=True,text=True,timeout=5,check=True)
    pids = []
    for line in out.stdout.splitlines():
        if not line.strip(): continue
        if not line.strip().isdigit() or int(line.strip()) <= 0:
            raise ValueError('gpu_process_query_invalid')
        pids.append(int(line.strip()))
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.settimeout(.3)
        listening = sock.connect_ex(('127.0.0.1',port)) == 0
    return {'compute_pids':sorted(set(pids)), 'port':port, 'listening':listening}


class EnvironmentGuard:
    def __init__(self, probe=probe_environment, *, server_pid=None):
        self.probe = probe
        self.server_pid = server_pid or os.getpid()
        self.worker_pids = set()
        self.checks = []

    async def check(self, phase, health=None, *, runtime_dir=None, port=8770):
        try:
            snapshot = await asyncio.to_thread(self.probe,port)
            pids = snapshot['compute_pids']
            if (not isinstance(pids,list) or any(type(p) is not int or p<=0 for p in pids)
                    or type(snapshot['listening']) is not bool or snapshot['port']!=port):
                raise ValueError('environment_invalid')
        except Exception:
            self.checks.append({'phase':phase,'ok':False,'reason':'environment_probe_failed'})
            raise ValueError('environment_probe_failed') from None
        if health is not None:
            pid = (health.get('vieneu') or {}).get('pid')
            if type(pid) is not int or pid<=0:
                raise ValueError('vieneu_pid_invalid')
            self.worker_pids.add(pid)
        allowed = {self.server_pid, *self.worker_pids} if phase=='before_pair' else set()
        # Chỉ PID worker hiện tại được chạy; PID worker cũ còn GPU là bất thường.
        if phase=='before_pair': allowed = {self.server_pid, health['vieneu']['pid']}
        clean = set(pids) <= allowed and not snapshot['listening']
        socket_gone = None
        if runtime_dir is not None:
            socket_path = Path(runtime_dir)/'vieneu.sock'
            socket_gone = not socket_path.exists() and not socket_path.is_symlink()
            clean = clean and socket_gone
        record = {'phase':phase, **snapshot, 'allowed_pids':sorted(allowed), 'socket_gone':socket_gone,
                  'worker_pids':sorted(self.worker_pids),'ok':clean}
        self.checks.append(record)
        if not clean: raise ValueError('environment_not_clean')
        return record
