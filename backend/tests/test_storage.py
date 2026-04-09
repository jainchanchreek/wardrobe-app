import importlib

import pytest


def test_default_storage_backend_is_local(monkeypatch):
    monkeypatch.delenv("STORAGE_BACKEND", raising=False)
    monkeypatch.delenv("S3_BUCKET", raising=False)

    settings_module = importlib.import_module("app.settings")
    importlib.reload(settings_module)
    storage_module = importlib.import_module("app.services.storage")
    importlib.reload(storage_module)

    backend = storage_module.get_storage_backend()
    assert isinstance(backend, storage_module.LocalStorageBackend)


def test_s3_storage_requires_bucket(monkeypatch):
    monkeypatch.setenv("STORAGE_BACKEND", "s3")
    monkeypatch.delenv("S3_BUCKET", raising=False)

    settings_module = importlib.import_module("app.settings")
    importlib.reload(settings_module)
    storage_module = importlib.import_module("app.services.storage")
    importlib.reload(storage_module)

    with pytest.raises(RuntimeError):
        storage_module.get_storage_backend()
