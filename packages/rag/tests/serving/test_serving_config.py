"""`config/serving.yaml` loader and the cross-file budget checks
(Spec 013 R5-R10; the two R2 checks, Spec 014 R2; schema 1.2, Spec 018 R8)."""

import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO_ROOT
from generation.support import generation_config
from pydantic import ValidationError
from way2australia_rag.retrieval.strategy import load_retrieval_config
from way2australia_rag.serving.config import (
    ServingConfig,
    ServingConfigurationError,
    load_serving_config,
)

COMMITTED = REPO_ROOT / "config/serving.yaml"


def _load(path: Path, provider: str | None = None) -> ServingConfig:
    return load_serving_config(
        path,
        generation_config=generation_config(),
        retrieval_config=load_retrieval_config(REPO_ROOT / "config/retrieval.yaml"),
        generator_provider=provider,
    )


def _write(tmp_path: Path, **changes: str) -> Path:
    text = COMMITTED.read_text(encoding="utf-8")
    for old, new in changes.items():
        assert old in text
        text = text.replace(old, new)
    path = tmp_path / "serving.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _raw() -> dict[str, Any]:
    data = yaml.safe_load(COMMITTED.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _dump(tmp_path: Path, data: dict[str, Any]) -> Path:
    path = tmp_path / "serving.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def test_committed_file_loads_and_passes_both_checks() -> None:
    config = _load(COMMITTED)
    assert config.schema_version == "1.2"
    assert config.concurrency.max_in_flight == 4
    assert config.budget.request_s == 50
    assert config.budget.min_generation_s == 2
    assert config.budget.retrieval_s == 14
    assert config.budget.embed_cap_s == 4.5
    assert config.budget.rerank_cap_s == 6.0
    assert config.warmup.idle_interval_s == 600


def test_unknown_key_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "s.yaml"
    path.write_text(COMMITTED.read_text() + "extra: 1\n", encoding="utf-8")
    with pytest.raises(ServingConfigurationError, match="extra"):
        _load(path)


def test_a_missing_key_is_refused(tmp_path: Path) -> None:
    data = _raw()
    del data["warmup"]["idle_interval_s"]
    with pytest.raises(ServingConfigurationError, match="idle_interval_s"):
        _load(_dump(tmp_path, data))


@pytest.mark.parametrize("version", ["1.0", "1.1"])
def test_older_schemas_are_refused(tmp_path: Path, version: str) -> None:
    path = _write(tmp_path, **{'schema_version: "1.2"': f'schema_version: "{version}"'})
    with pytest.raises(ServingConfigurationError, match="schema_version"):
        _load(path)


def test_committed_limits_are_off_with_the_r8_values() -> None:
    assert _load(COMMITTED).limits.model_dump() == {
        "enabled": False,
        "per_visitor_per_minute": 5,
        "daily_cap": 200,
        "daily_reset_timezone": "Asia/Kolkata",
        "store_path": ".local/rate-limit.sqlite",
    }


def test_a_missing_limits_block_is_refused(tmp_path: Path) -> None:
    data = _raw()
    del data["limits"]
    with pytest.raises(ServingConfigurationError, match="limits"):
        _load(_dump(tmp_path, data))


@pytest.mark.parametrize(
    ("field", "value", "ok"),
    [
        ("enabled", True, True),
        ("enabled", "true", False),
        ("per_visitor_per_minute", 0, False),
        ("per_visitor_per_minute", 1, True),
        ("per_visitor_per_minute", 60, True),
        ("per_visitor_per_minute", 61, False),
        ("daily_cap", 0, False),
        ("daily_cap", 1, True),
        ("daily_cap", 10000, True),
        ("daily_cap", 10001, False),
        ("daily_reset_timezone", "Australia/Sydney", True),
        ("daily_reset_timezone", "Mars/Olympus", False),
        ("daily_reset_timezone", "", False),
        ("daily_reset_timezone", "Asia", False),
        ("daily_reset_timezone", "../etc/passwd", False),
        ("store_path", "", False),
        ("store_path", ":memory:", False),
    ],
)
def test_limits_values(field: str, value: Any, ok: bool) -> None:
    data = _raw()
    data["limits"][field] = value
    if ok:
        assert getattr(ServingConfig.model_validate(data).limits, field) == value
    else:
        with pytest.raises(ValidationError, match=field):
            ServingConfig.model_validate(data)


def test_tzdata_is_a_declared_dependency() -> None:
    """`tzdata` serves zones in images with no system zone files."""
    text = (REPO_ROOT / "packages/rag/pyproject.toml").read_text("utf-8")
    dependencies = tomllib.loads(text)["project"]["dependencies"]
    assert any(d.startswith("tzdata") for d in dependencies)


@pytest.mark.parametrize(
    ("field", "value", "ok"),
    [
        ("retrieval_s", 0, False),
        ("retrieval_s", 0.5, True),
        ("retrieval_s", 120, True),
        ("retrieval_s", 120.5, False),
        ("embed_cap_s", 0, False),
        ("embed_cap_s", 0.5, True),
        ("embed_cap_s", 30, True),
        ("embed_cap_s", 30.5, False),
        ("rerank_cap_s", 0, False),
        ("rerank_cap_s", 0.5, True),
        ("rerank_cap_s", 60, True),
        ("rerank_cap_s", 60.5, False),
    ],
)
def test_new_budget_ranges_at_both_edges(field: str, value: float, ok: bool) -> None:
    data = _raw()
    data["budget"][field] = value
    if ok:
        assert getattr(ServingConfig.model_validate(data).budget, field) == value
    else:
        with pytest.raises(ValidationError, match=field):
            ServingConfig.model_validate(data)


@pytest.mark.parametrize(
    ("value", "ok"),
    [
        (0, True),
        (0.5, False),
        (29, False),
        (30, True),
        (86400, True),
        (86401, False),
        (-1, False),
    ],
)
def test_idle_interval_is_zero_or_a_real_interval(value: float, ok: bool) -> None:
    data = _raw()
    data["warmup"]["idle_interval_s"] = value
    if ok:
        assert ServingConfig.model_validate(data).warmup.idle_interval_s == value
    else:
        with pytest.raises(ValidationError):
            ServingConfig.model_validate(data)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("max_query_chars: 1000", "max_query_chars: 0"),
        ("max_body_bytes: 16384", "max_body_bytes: 10"),
        ("max_in_flight: 4", "max_in_flight: 65"),
        ("failure_threshold: 3", "failure_threshold: 21"),
        ("cooldown_s: 30", "cooldown_s: 0"),
        ("max_in_flight: 4", "max_in_flight: true"),
    ],
)
def test_out_of_range_values_are_refused(tmp_path: Path, old: str, new: str) -> None:
    with pytest.raises(ServingConfigurationError, match="check"):
        _load(_write(tmp_path, **{old: new}))


def test_out_of_range_new_field_message_names_only_the_field(
    tmp_path: Path,
) -> None:
    path = _write(tmp_path, **{"embed_cap_s: 4.5": "embed_cap_s: 31"})
    with pytest.raises(ServingConfigurationError, match="embed_cap_s") as raised:
        _load(path)
    message = str(raised.value)
    assert str(tmp_path) not in message
    assert "31" not in message


def test_retrieval_share_below_query_timeout_and_stage_caps_is_refused(
    tmp_path: Path,
) -> None:
    """R2 check 1: `retrieval_s` must cover `qdrant.query_timeout_s` plus the
    embed and rerank caps."""
    # 3 + 4.5 + 6.0 = 13.5 > 13.25
    path = _write(tmp_path, **{"retrieval_s: 14": "retrieval_s: 13.25"})
    with pytest.raises(ServingConfigurationError, match="budget.retrieval_s") as raised:
        _load(path)
    message = str(raised.value)
    assert str(tmp_path) not in message
    assert "13.25" not in message


def test_request_budget_below_share_deadline_and_minimum_is_refused(
    tmp_path: Path,
) -> None:
    """R2 check 2: `request_s` must cover `retrieval_s` plus the generator
    `deadline_s` plus `min_generation_s`."""
    # 14 + 30 + 2 = 46 > 45.5
    path = _write(tmp_path, **{"request_s: 50": "request_s: 45.5"})
    with pytest.raises(ServingConfigurationError, match="budget.request_s") as raised:
        _load(path)
    message = str(raised.value)
    assert str(tmp_path) not in message
    assert "45.5" not in message


def test_budget_at_the_minimum_is_accepted_and_fake_needs_no_deadline(
    tmp_path: Path,
) -> None:
    assert _load(_write(tmp_path, **{"request_s: 50": "request_s: 46"}))
    assert _load(_write(tmp_path, **{"request_s: 50": "request_s: 16"}), "fake")


def test_unreadable_and_non_mapping_files(tmp_path: Path) -> None:
    with pytest.raises(ServingConfigurationError, match="cannot read"):
        _load(tmp_path / "missing.yaml")
    bad = tmp_path / "list.yaml"
    bad.write_text("- 1\n", encoding="utf-8")
    with pytest.raises(ServingConfigurationError, match="mapping"):
        _load(bad)
