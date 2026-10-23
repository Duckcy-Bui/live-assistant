"""T5.75: CUDA_VISIBLE_DEVICES rỗng hoặc -1 thì không chạy test GPU, không gọi nvidia-smi, không nạp model."""
import subprocess

import pytest
from conftest import gpu_hidden, has_gpu


@pytest.mark.parametrize('value,hidden', [('', True), (' ', True), ('-1', True), ('0', False), ('1,0', False),
                                          (None, False)])
def test_gpu_hidden(value, hidden):
    env = {} if value is None else {'CUDA_VISIBLE_DEVICES': value}
    assert gpu_hidden(env) is hidden


@pytest.mark.parametrize('value', ['', '-1'])
def test_has_gpu_false_without_calling_nvidia_smi(monkeypatch, value):
    monkeypatch.setenv('CUDA_VISIBLE_DEVICES', value)

    def no_run(*a, **k):
        raise AssertionError('không được gọi nvidia-smi khi GPU bị giấu')
    monkeypatch.setattr(subprocess, 'run', no_run)
    assert has_gpu() is False
