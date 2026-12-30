"""The tests the agent wrote for its own change. Both groups always have the same size."""
from effect import cohen_d


def test_known_value():
    assert abs(cohen_d([1, 2, 3], [4, 6, 8]) - -2.5298) < 0.001


def test_no_difference():
    assert cohen_d([1, 2, 3], [3, 1, 2]) == 0


def test_sign():
    assert cohen_d([5, 6, 7], [1, 2, 3]) > 0
