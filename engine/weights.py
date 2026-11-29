import numpy as np
from numpy.typing import NDArray

from engine.models import Importance, Requirement
from engine.params import Params

FloatArray = NDArray[np.float64]


def base_weights(requirements: tuple[Requirement, ...], params: Params) -> FloatArray:
    """F-04: b_k = m_k * f_k."""
    return np.array(
        [
            (params.importance_must if r.importance is Importance.MUST else params.importance_nice)
            * (params.repetition_bonus if r.mentions >= params.repetition_min_mentions else 1.0)
            for r in requirements
        ],
        dtype=np.float64,
    )


def normalised_weights(base: FloatArray) -> FloatArray:
    """F-05: w_k = b_k / sum(b)."""
    return base / base.sum()
