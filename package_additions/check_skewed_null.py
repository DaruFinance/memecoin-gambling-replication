"""No useful limit survives a skewed pool: half the traders hold positions that pay exactly 1, half hold positions that pay 500 with probability 1/500.
Ten equal positions each, one cell, nobody has skill, average variance ratio one. Writes skewed_null.json."""
import json, os
import numpy as np
r = np.random.default_rng(20261227); W, n, B = 4000, 10, 200; X = np.ones((W, n)); X[W // 2:] = 500. * (r.random((W // 2, n)) < 1 / 500); p = X.ravel()
P = np.array([r.permutation(p).reshape(W, n).mean(1) for _ in range(B)]); t = np.percentile(P, 95, axis=0); o = X.mean(1)
out = dict(share_above=float((o > t).mean()), median_threshold=float(np.median(t)), threshold_in_null_sd=float(np.median((t - P.mean(0)) / P.std(0)))); print(out); json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "skewed_null.json"), "w"), indent=1)
