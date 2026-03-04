import pytest

np = pytest.importorskip("numpy")

from app.color_tools import similarity_mask


def test_similarity_mask_strict():
    img = np.array([[[10, 10, 10], [100, 100, 100]]], dtype=np.uint8)
    mask = similarity_mask(img, (10, 10, 10), tolerance_percent=0.0)
    assert mask.tolist() == [[True, False]]


def test_similarity_mask_loose():
    img = np.array([[[10, 10, 10], [20, 20, 20]]], dtype=np.uint8)
    mask = similarity_mask(img, (10, 10, 10), tolerance_percent=10.0)
    assert mask.tolist() == [[True, True]]
