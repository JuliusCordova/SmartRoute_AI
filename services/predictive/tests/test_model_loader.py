import hashlib
from unittest.mock import Mock

import pytest

from app import model_loader as loader


def test_contract():
    assert len(loader.FEATURES) == len(set(loader.FEATURES)) == 37
    assert len(loader.ARTIFACTS) == 3


@pytest.mark.parametrize("missing", [True, False])
def test_no_deserialization_on_missing_or_corrupt_artifact(tmp_path, monkeypatch, missing):
    for key, (name, _) in loader.ARTIFACTS.items():
        if key != "service" or not missing:
            (tmp_path / name).write_bytes(b"invalid")
    # Make first two files pass verification, so the last file fails.
    expected = hashlib.sha256(b"invalid").hexdigest()
    monkeypatch.setattr(loader, "ARTIFACTS", {
        key: (name, expected if key != "service" else digest)
        for key, (name, digest) in loader.ARTIFACTS.items()
    })
    deserialize = Mock()
    monkeypatch.setattr(loader.joblib, "load", deserialize)
    with pytest.raises(loader.ModelIntegrityError):
        loader.load_models(tmp_path)
    deserialize.assert_not_called()


def test_verified_bytes_and_bundle_validation(tmp_path, monkeypatch):
    data = b"synthetic-test-bytes"
    digest = hashlib.sha256(data).hexdigest()
    monkeypatch.setattr(loader, "ARTIFACTS", {
        key: (name, digest) for key, (name, _) in loader.ARTIFACTS.items()
    })
    for name, _ in loader.ARTIFACTS.values():
        (tmp_path / name).write_bytes(data)
    bundles = [
        dict(features=loader.FEATURES, synthetic_only=True, target_version="completion_v1",
             model=Mock(), calibrator=Mock(), threshold=0.8, target_budget=0.4),
        *[dict(features=loader.FEATURES, synthetic_only=True, target_version="completion_v1",
               model=Mock(), target=target, interval_radius_min=2.0)
          for target in loader.TARGETS.values()],
    ]
    deserialize = Mock(side_effect=bundles)
    monkeypatch.setattr(loader.joblib, "load", deserialize)
    assert list(loader.load_models(tmp_path)) == ["late", "completion", "service"]
    assert deserialize.call_count == 3
    bundles[0]["features"] = list(reversed(loader.FEATURES))
    deserialize.side_effect = bundles
    with pytest.raises(loader.ModelIntegrityError):
        loader.load_models(tmp_path)
