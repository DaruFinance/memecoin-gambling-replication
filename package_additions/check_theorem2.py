"""Numerical check of Theorem 2 by simulation (4 million traders). Writes theorem2_checks.json."""
import json, os
import numpy as np
from scipy.stats import norm
r = np.random.default_rng(20261225); n = 4_000_000; z = norm.isf(.05); u = np.linspace(.5, 2, 15001); k = max(u * u * norm.sf(u)); out = {}
V = 1 + r.gamma(.5, 2, n); a = np.sqrt(V) * r.normal(size=n); b = r.normal(size=n) * np.sqrt(V - 1) + r.normal(size=n); q = [.01, .05, .25, .5, .75, .95, .99]
out["ii_quantiles_risk_only"] = np.quantile(a, q).round(3).tolist(); out["ii_quantiles_skill_only"] = np.quantile(b, q).round(3).tolist(); out["i"] = []
for nm, v in (("gamma", r.gamma(.5, 2, n)), ("pareto", r.pareto(2.5, n)), ("two_point", 3.8 * (r.random(n) < .4))):
    x = np.sqrt(v) * r.normal(size=n); out["i"].append(dict(law=nm, share=float((x > z).mean()), limit=float(k * (x**2).mean() / z**2)))
th = .3 * r.normal(size=n); z1 = th + np.sqrt(V) * r.normal(size=n); z2 = th + np.sqrt(V) * r.normal(size=n)
out["iii_product_with_skill_sd_0.3"] = float((z1 * z2).mean()); out["iii_expected"] = .09; out["iii_product_no_skill"] = float(((z1 - th) * (z2 - th)).mean())
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "theorem2_checks.json"), "w"), indent=1); print(json.dumps(out, indent=1))
