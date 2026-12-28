"""Size of the leader test under different cells and benchmarks: the designs of sim_tests.py plus two in which its conditions fail.

  grow      half of the traders add to a position after it has doubled, the others never do; every purchase is fair, so nobody has skill
  session   two sessions a day, each with a fair market shock; half of the traders skip the second session after a losing first one
Tests: cells = day x stake decile with the same-day mean (cell), day only with the same-day mean (day), day only with the mean of all earlier days (earlier).
Usage: python sim_leader.py [replications] [processes]     Writes sim_leader.json
"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import t as student
import sim_tests as S
W, DAYS, MU = S.W, S.DAYS, S.MU; R = int(sys.argv[1]) if len(sys.argv) > 1 else 300; NP = int(sys.argv[2]) if len(sys.argv) > 2 else 1
DESIGNS = S.DESIGNS + ["grow", "session"]
def draw(r, design):
    if design in S.DESIGNS: return S.draw(r, design)
    wid, day, s, _ = S.draw(r, "iid"); n = len(wid); odd = (np.arange(W) % 2 == 0)[wid]
    if design == "grow":
        up = r.random(n) < .5; s = np.where(odd, np.where(up, 2., 1.), 2.) * (1 + 1e-3 * r.random(n)); x = np.where(odd, np.where(up, 1.5, 0.), 1 + .05 * r.normal(size=n)); return wid, day, s, x
    ses = np.arange(n) % 2; f = .3 * r.normal(size=(DAYS, 2)); x = 1 + f[day, ses] + .1 * r.normal(size=n); s = 1 + 1e-6 * r.random(n)
    keep = ~(odd & (ses == 1) & (f[day, 0] < 0)); return wid[keep], day[keep], s[keep], x[keep]
def test(x, s, day, m, mu):
    e = s * (x - mu); G = np.bincount(day[m], e[m], DAYS)[DAYS // 2:]; Q = np.bincount(day[m], s[m], DAYS)[DAYS // 2:]; k = Q > 0; D = k.sum(); lead = G.sum() / Q.sum()
    t = G.sum() / np.sqrt((((G - lead * Q)[k])**2).sum() * D / (D - 1)); c = student.ppf(.975, D - 1); return lead, t > c, t < -c
def one(a):
    k, rep = a; r = np.random.default_rng([20261222, k, rep]); wid, day, s, x = draw(r, DESIGNS[k]); h1 = day < DAYS // 2
    n1 = np.bincount(wid[h1], minlength=W); r1 = np.bincount(wid[h1], (s * x)[h1], W) / np.maximum(np.bincount(wid[h1], s[h1], W), 1e-12); ok = n1 >= 5; r1 = r1 + 1e-9 * r.random(W); m = (ok & (r1 >= np.quantile(r1[ok], .9)))[wid] & ~h1
    dec = np.minimum((np.argsort(np.argsort(s)) * 10) // len(s), 9); cell = day * 10 + dec; mean = lambda q: (np.bincount(q, s * x) / np.maximum(np.bincount(q, s), 1e-12))[q]
    O, I = np.bincount(day, s * x, DAYS), np.bincount(day, s, DAYS); prev = np.r_[np.nan, np.cumsum(O)[:-1] / np.cumsum(I)[:-1]][day]
    return [test(x, s, day, m, mu) for mu in (mean(cell), mean(day), prev)]
if __name__ == "__main__":
    out = {"replications": R}
    with ProcessPoolExecutor(NP) as p:
        for k, d in enumerate(DESIGNS):
            t = time.time(); L = np.array(list(p.map(one, [(k, i) for i in range(R)], chunksize=4, timeout=1200)), float).mean(0)
            out[d] = {n: dict(lead=L[i, 0], up=L[i, 1], down=L[i, 2]) for i, n in enumerate(("cell", "day", "earlier"))}; print(d, {n: [round(float(v), 4) for v in L[i]] for i, n in enumerate(("cell", "day", "earlier"))}, round(time.time() - t, 1), flush=True)
            json.dump(out, open(f"{S.HERE}/sim_leader.json", "w"), indent=1)
