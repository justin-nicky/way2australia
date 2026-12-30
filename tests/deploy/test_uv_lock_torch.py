"""`uv.lock` resolves Linux `torch` from the PyTorch CPU index (Spec 018 T1)."""

from __future__ import annotations

from pathlib import Path

LOCK = Path(__file__).resolve().parents[2] / "uv.lock"
ROOT = Path(__file__).resolve().parents[2] / "pyproject.toml"
RAG = Path(__file__).resolve().parents[2] / "packages" / "rag" / "pyproject.toml"


def test_extras_list_torch() -> None:
    text = RAG.read_text(encoding="utf-8")
    assert "bge-m3 = [" in text
    assert '"torch==2.14.1"' in text


def test_root_sources_linux_torch_from_cpu_index() -> None:
    text = ROOT.read_text(encoding="utf-8")
    assert 'name = "pytorch-cpu"' in text
    assert "https://download.pytorch.org/whl/cpu" in text
    assert "sys_platform == 'linux'" in text


def test_lock_linux_torch_is_cpu_and_macos_stays_pypi() -> None:
    text = LOCK.read_text(encoding="utf-8")
    assert 'version = "2.14.1+cpu"' in text
    assert 'registry = "https://download.pytorch.org/whl/cpu"' in text
    assert 'version = "2.14.1"' in text
    assert "files.pythonhosted.org" in text
    assert "nvidia-cublas" not in text
    assert "sys_platform == 'linux'" in text
    assert "sys_platform != 'linux'" in text
