import numpy as np

from app.sequence import H, initialize, objective


def test_gru_mask_and_gradients():
    rng = np.random.default_rng(12)
    params = initialize(rng)
    x = rng.random((3, 6, 4))
    y = rng.random((3, H))
    y[0] = np.nan
    loss, grad = objective(x, y, params)
    assert np.isclose(objective(x[1:], y[1:], params)[0], loss)
    for p, g in zip(params, grad):
        for i in [(0, 0), (-1, -1), (6, 2)]:
            step = 1e-5
            p[i] += step
            plus = objective(x, y, params)[0]
            p[i] -= 2 * step
            minus = objective(x, y, params)[0]
            p[i] += step
            assert np.isclose((plus - minus) / (2 * step), g[i], atol=1e-8)
