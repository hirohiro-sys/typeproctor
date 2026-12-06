"""app/inference.py: 저장된 모델(models/)로 NumPy 추론."""
import numpy as np
from helpers import person_rows
from inference import Verifier


def test_embedding_is_unit_length():
    v = Verifier()
    Z = v.embed(person_rows(seed=1, n=5))
    assert Z.shape == (5, 32)
    assert np.allclose(np.linalg.norm(Z, axis=1), 1, atol=1e-6)


def test_same_person_is_closer_than_very_different_person():
    v = Verifier()
    tmpl = v.make_template(person_rows(seed=10, n=10))
    genuine = [v.distance(tmpl, r) for r in person_rows(seed=10, n=20)]
    impostor = [v.distance(tmpl, r) for r in person_rows(seed=99, n=20, speed=2.5)]
    assert np.mean(genuine) < np.mean(impostor)


def test_rates_move_in_opposite_directions():
    v = Verifier()
    low, high = v.rates_at(0.5), v.rates_at(1.5)
    assert low["frr"] >= high["frr"] and low["far"] <= high["far"]
