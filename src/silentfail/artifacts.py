"""Bounded file access. A bundle supplies data only, never code."""
import hashlib
import json
import os
import stat
from contextlib import contextmanager
from pathlib import Path, PureWindowsPath

import yaml

from .models import Check, Evidence, Intent

DOCUMENT_LIMIT = 1 << 20
ARTIFACT_LIMIT = 256 << 20


class AuditError(ValueError):
    """The audit could not be performed safely."""


def _unique(pairs):
    values = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in values:
            raise AuditError("duplicate key or non-string mapping key")
        values[key] = value
    return values


class IntentLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        return _unique(self.construct_pairs(node, deep=deep))

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise AuditError("aliases are unsupported in intent")
        return super().compose_node(parent, index)


def _reject_constant(_):
    raise AuditError("invalid JSON numeric constant")


@contextmanager
def _regular(parent: int | None, name: str):
    # O_NONBLOCK avoids hanging on a FIFO before the regular-file check.
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise AuditError("expected a regular file")
        yield stream


def _read_document(stream):
    raw = stream.read(DOCUMENT_LIMIT + 1)
    if len(raw) > DOCUMENT_LIMIT:
        raise AuditError("document exceeds 1 MiB")
    return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest()


def read_intent(path: Path):
    with _regular(None, str(path)) as stream:
        data, digest = _read_document(stream)
    return Intent.model_validate(yaml.load(data, Loader=IntentLoader)), digest


@contextmanager
def directory(path: str | Path, parent: int | None = None):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def _hash(stream):
    digest = hashlib.sha256()
    total = 0
    while chunk := stream.read(1 << 16):
        total += len(chunk)
        if total > ARTIFACT_LIMIT:
            raise AuditError("artifact exceeds 256 MiB")
        digest.update(chunk)
    return digest.hexdigest()


def _verify(root: int, item, role: str) -> Check:
    path = item.path
    parts = path.split("/")
    if (any(p in ("", ".", "..") for p in parts) or "\\" in path
            or PureWindowsPath(path).drive or "\x00" in path):
        raise AuditError("unsafe artifact path")
    parent = os.dup(root)
    try:
        # Resolve each component relative to an open directory, refusing symlinks.
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            os.close(parent)
            parent = child
        with _regular(parent, parts[-1]) as stream:
            actual = _hash(stream)
        status = "MATCHED" if actual == item.sha256.lower() else "DIGEST_MISMATCH"
    except FileNotFoundError:
        actual, status = None, "MISSING"
    finally:
        os.close(parent)
    return Check(role=role, path=path, expected_sha256=item.sha256,
                 actual_sha256=actual, status=status)


def read_bundle(path: Path) -> tuple[Evidence | None, str | None, list[Check]]:
    with directory(path) as root:
        try:
            with _regular(root, "evidence.json") as stream:
                data, digest = _read_document(stream)
        except FileNotFoundError:
            return None, None, []
        obj = json.loads(data, object_pairs_hook=_unique, parse_constant=_reject_constant)
        evidence = Evidence.model_validate(obj)
        checks = [_verify(root, evidence.result_artifact, "result")]
        checks.extend(_verify(root, item, item.role) for item in evidence.supporting_artifacts)
        return evidence, digest, checks
