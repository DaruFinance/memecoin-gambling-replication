"""Limits on the expected share of no-skill traders above the 95th percentile of B = 200 reshuffled values (Section 3). Writes limits.json.

Threshold: numpy's linear 95th percentile of 200 standard normal draws, T = .95 X(190) + .05 X(191), integrated by quadrature.
Shapes: largest probability of exceeding z null standard deviations at mean variance ratio one (concave envelope in the variance ratio) for
any law (Cantelli), unimodal laws (one-sided Vysochanskii-Petunin), symmetric unimodal laws (Gauss) and normal laws."""
import json, os
import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.stats import beta, norm
H = os.path.dirname(os.path.abspath(__file__)); z = norm.isf(.05); out = {}
x, w = np.polynomial.legendre.leggauss(300); x, w = (x + 1) / 2, w / 2
hi = beta.ppf(x, 191, 10); lo = hi[:, None] * x[None, :]**(1 / 190); T = .95 * norm.ppf(lo) + .05 * norm.ppf(hi)[:, None]; ww = w[:, None] * w[None, :]
p = lambda v: float((ww * norm.sf(T / np.sqrt(v))).sum())
o = minimize_scalar(lambda v: -p(v) / v, bounds=(.8, 4), method="bounded", options={"xatol": 1e-9})
out["B200"] = dict(size=p(1.), limit=-o.fun, v_star=float(o.x), share_at_v_star=float(1 / o.x))
r = np.random.default_rng(20261226); q = r.normal(size=400_000)
out["lognormal spread, mean 1"] = {str(s): float(np.mean([p(v) for v in np.exp(s * norm.ppf((np.arange(400) + .5) / 400) - s * s / 2)])) for s in (.25, .5, 1., 1.5, 2.)}
out["mixed law check"] = float(np.mean(q * np.sqrt(np.where(r.random(q.size) < 1 / o.x, o.x, 0)) > np.quantile(r.normal(size=(q.size // 10, 200)), .95, axis=1).repeat(10)))
V = np.linspace(0, 60, 60001)
L = dict(any=V / (V + z * z), unimodal=np.where(V <= .6 * z * z, 4 / 9 * V / (V + z * z), 4 / 3 * V / (V + z * z) - 1 / 3), symmetric_unimodal=np.where(V <= .75 * z * z, 2 * V / (9 * z * z), .5 * (1 - z / np.sqrt(3 * np.maximum(V, 1e-9)))), normal=norm.sf(z / np.sqrt(np.maximum(V, 1e-12))))
out["shapes"] = {k: float(minimize_scalar(lambda s: (f - s * (V - 1)).max(), bounds=(0, 1), method="bounded", options={"xatol": 1e-10}).fun) for k, f in L.items()}
import sys; A = sys.argv[1]
for k in ("meme", "hl", "pm"):
    s = json.load(open(f"{A}/s3_results_{k}.json"))["H4"]["share_above_null95"]; e = brentq(lambda v: p(v) - s, .1, 8)
    out[k] = dict(share=s, smallest_mean_variance_ratio=-s / o.fun, common_variance_ratio=e, correlation_ten_positions=(e - 1) / 9)
json.dump(out, open(f"{H}/limits.json", "w"), indent=1); print(json.dumps(out, indent=1))
