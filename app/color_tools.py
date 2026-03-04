from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import numpy as np


RGB = Tuple[int, int, int]


@dataclass(slots=True)
class ColorLabel:
    name: str
    x: int
    y: int
    rgb: RGB
    tolerance_percent: float = 5.0


def color_distance_percent(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """RGB 거리(유클리드)를 0~100% 유사도 반대값으로 변환한다."""
    max_dist = np.sqrt(255**2 * 3)
    dist = np.linalg.norm(a.astype(np.float32) - b.astype(np.float32), axis=-1)
    return (dist / max_dist) * 100.0


def similarity_mask(image_rgb: np.ndarray, target_rgb: RGB, tolerance_percent: float) -> np.ndarray:
    """target_rgb와 tolerance_percent 이내인 픽셀 마스크 반환."""
    target = np.array(target_rgb, dtype=np.uint8)
    dist_percent = color_distance_percent(image_rgb, target)
    return dist_percent <= tolerance_percent
