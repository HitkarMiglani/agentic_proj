from pathlib import Path

import yaml

from engine.params import Params

DEFAULT_PARAMS_PATH = Path(__file__).resolve().parents[2] / "config" / "params.yaml"


def load_params(path: Path = DEFAULT_PARAMS_PATH) -> Params:
    return Params.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
