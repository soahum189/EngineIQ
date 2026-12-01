"""Step 8 check: shapes, parameter counts, and MC-dropout behaviour."""
import torch

from engineiq.config import load_settings
from engineiq.models.factory import NEURAL_MODELS, build_model, count_params
from engineiq.seeding import set_all_seeds

cfg = load_settings()
set_all_seeds(cfg.seed)
x = torch.rand(4, cfg.data.window, 18)

for name in NEURAL_MODELS:
    m = build_model(name, 18, cfg.models)
    out = m(x)
    assert out.shape == (4,), f"{name}: bad output shape {out.shape}"

    m.eval()
    with torch.no_grad():
        a, b = m(x), m(x)
    same_eval = torch.allclose(a, b)

    # MC dropout: only Dropout modules in train mode
    for mod in m.modules():
        if isinstance(mod, torch.nn.Dropout):
            mod.train()
    with torch.no_grad():
        c, d = m(x), m(x)
    differ_mc = not torch.allclose(c, d)

    print(f"{name:9s} params={count_params(m):6d} out={tuple(out.shape)} "
          f"eval_identical={same_eval} mc_dropout_differs={differ_mc}")
    assert same_eval and differ_mc, f"{name}: dropout behaviour wrong"

print("ALL MODEL CHECKS PASSED")