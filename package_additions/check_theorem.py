"""Numerical checks of Theorem 1 and of the examples in Section 3. Writes theorem_checks.json. Runs in seconds."""
import json, os
import numpy as np
from scipy.optimize import linprog
from scipy.stats import norm, rankdata
out = {}; r = np.random.default_rng(20261225)
v = np.r_[0, np.linspace(.001, 60, 60000)]
for a in (.10, .05, .01):
    z = norm.isf(a); g = np.r_[0, norm.sf(z / np.sqrt(v[1:]))]
    for m in (.5, 1., 1.7):
        s = linprog(-g, A_eq=np.vstack([np.ones_like(v), v]), b_eq=[1, m], method="highs")  # best law of V on the grid with mean m
        k = max(u * u * norm.sf(u) for u in np.linspace(1.1, 1.3, 20001)); w = s.x > 1e-6
        out[f"alpha={a}, E[V]={m}"] = dict(lp_maximum=-s.fun, bound=k * m / z**2, support=v[w].tolist(), weights=s.x[w].tolist(), sharp_up_to=(z / 1.190637)**2)
for a in (.05, .01):  # part (ii): V = 1 +/- 0.1 with equal chance
    z = norm.isf(a); out[f"mild spread, alpha={a}"] = float((norm.sf(z / np.sqrt(1.1)) + norm.sf(z / np.sqrt(.9))) / 2)
# part of the bound by simulation: normal ROI with the least favourable law
z = norm.isf(.05); V = np.where(r.random(4_000_000) < (1.190637 / z)**2, (z / 1.190637)**2, 0); out["simulated share, least favourable law"] = float((r.normal(size=V.size) * np.sqrt(V) > z).mean())
# Proposition 1: favourite (win 90%) and longshot (win 2%) traders at fair prices, n equal positions per half
W = 200000; p = np.where(np.arange(W) % 2 == 0, .9, .02)
for n in (5, 10, 20, 40):
    h = r.binomial(n, p[:, None], (W, 2)) / n / p[:, None]; top = h[:, 0] >= np.quantile(h[:, 0], .9)
    out[f"styles with equal means, n={n}"] = dict(rank_correlation=float(np.corrcoef(rankdata(h[:, 0]), rankdata(h[:, 1]))[0, 1]), leaders=float(top.mean()), leaders_second_half=float(h[top, 1].mean()), others_second_half=float(h[~top, 1].mean()))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "theorem_checks.json"), "w"), indent=1); print(json.dumps(out, indent=1))
