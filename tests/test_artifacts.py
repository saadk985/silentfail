import hashlib
import os

import pytest
import yaml

from silentfail import artifacts
from silentfail.models import Artifact


def verify(root, path):
    artifact = Artifact(path=path, sha256=hashlib.sha256(b"example").hexdigest())
    with artifacts.directory(root) as fd:
        return artifacts._verify(fd, artifact, "result")


@pytest.mark.parametrize("path", ["/etc/passwd", "../secret", "sub/../a", "C:/file", "a\\b", "./a", "a//b"])
def test_unsafe_path(tmp_path, path):
    with pytest.raises(artifacts.AuditError):
        verify(tmp_path, path)


def test_all_links_refused(tmp_path):
    root = tmp_path / "bundle"
    root.mkdir()
    (root / "sub").symlink_to(tmp_path)
    (tmp_path / "secret").write_bytes(b"example")
    (root / "link").symlink_to(tmp_path / "secret")
    for name in ["sub/secret", "link"]:
        with pytest.raises(OSError):
            verify(root, name)
    (root / "evidence.json").symlink_to(tmp_path / "secret")
    with pytest.raises(OSError):
        artifacts.read_bundle(root)


def test_streamed_hash(tmp_path, monkeypatch):
    folder = tmp_path / "sub"
    folder.mkdir()
    file = folder / "file"
    assert verify(tmp_path, "sub/file").status == "MISSING"
    file.write_bytes(b"example")
    assert verify(tmp_path, "sub/file").status == "MATCHED"
    file.write_bytes(b"x" * 70000)
    assert verify(tmp_path, "sub/file").status == "DIGEST_MISMATCH"
    monkeypatch.setattr(artifacts, "ARTIFACT_LIMIT", 65536)
    with pytest.raises(artifacts.AuditError):
        verify(tmp_path, "sub/file")


def test_fifo(tmp_path):
    os.mkfifo(tmp_path / "pipe")
    with pytest.raises(artifacts.AuditError):
        verify(tmp_path, "pipe")


@pytest.mark.parametrize("data", ["a: 1\na: 2", "a: &a [1]\nb: *a", "!!python/object:builtins.list {}"])
def test_unsafe_yaml(tmp_path, data):
    path = tmp_path / "intent"
    path.write_text(data)
    with pytest.raises((artifacts.AuditError, yaml.YAMLError)):
        artifacts.read_intent(path)
