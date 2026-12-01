import numpy as np

from engineiq.evaluation.attribution import occlusion, permutation_importance


def _toy():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(400, 30, 4)).astype(np.float32)
    predict = lambda A: A[:, :, 0].mean(axis=1) * 10.0  # only feature 0 matters
    return X, predict(X), predict


def test_permutation_finds_the_used_feature():
    X, y, predict = _toy()
    base, mean, _ = permutation_importance(predict, X, y, repeats=5, seed=1)
    assert base < 1e-6
    assert mean[0] > 1.0 and np.all(mean[1:] < 1e-6)


def test_occlusion_top_feature_and_sign():
    X, _, predict = _toy()
    w = np.full((30, 4), 0.0, dtype=np.float32)
    w[:, 0] = 1.0
    base, delta, top = occlusion(predict, w, np.zeros(4), ["a", "b", "c", "d"], top_k=3)
    assert top[0][0] == "a"
    assert delta[0] < 0  # removing a feature that raised the prediction lowers it