from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from apps.api.params_loader import DEFAULT_PARAMS_PATH, load_params


def test_loads_appendix_a_values() -> None:
    params = load_params()
    assert params.g_max == 6
    assert params.beta == 0.4
    assert params.mu == 2.0


def test_params_are_frozen() -> None:
    with pytest.raises(ValidationError):
        load_params().g_max = 3  # type: ignore[misc]


def test_missing_key_is_rejected(tmp_path: Path) -> None:
    raw = yaml.safe_load(DEFAULT_PARAMS_PATH.read_text(encoding="utf-8"))
    del raw["theta"]
    broken = tmp_path / "params.yaml"
    broken.write_text(yaml.safe_dump(raw), encoding="utf-8")
    with pytest.raises(ValidationError):
        load_params(broken)
