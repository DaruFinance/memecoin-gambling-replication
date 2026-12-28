"""Monte Carlo study of the count of winners (H4), the persistence tests (H5) and the day-clustered leader test, with and without skill.

2,000 traders, 42 days split into two halves, B = 200 permutations of multiples within day x stake-decile cells (as in s3_analyze.py).
No trader has skill except in the 'talent' and 'edge' designs.
  iid       lognormal multiples, independent, same law for every trader
  shock     positions of a trader on the same day share a common shock (intraclass correlation .05, .15, .40)
  mix       the least favourable law of Theorem 1 (variance 0 or 1.91 times the pool's)
  spread    lognormal spread of variances across traders (log standard deviation 1)
  style     half of the traders buy favourites (win 90% of the time), half longshots (win 2%); equal means
  skew      half of the traders take nearly riskless positions, half collect small gains and take a large loss one time in twenty; equal means
  factor    every trader is habitually long or short one market factor whose expected return is zero
  quit      fair even-money bets; half of the traders stop for the rest of a half once two units down
  gradient  the expected multiple rises with the stake, also inside a stake decile, for every trader alike
  talent    every trader has its own expected multiple, spread normally around the pool's (standard deviation 5%)
  edge      10% of the traders have a higher expected multiple (by 5% or 15%)
Traders have two positions per active day; _few means one and _many eight.
Writes sim_tests.json.   Usage: python sim_tests.py [replications] [processes]
"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np
from scipy.stats import norm, rankdata, t as student
R = int(sys.argv[1]) if len(sys.argv) > 1 else 200
NP = int(sys.argv[2]) if len(sys.argv) > 2 else 1
B, W, DAYS, MU = 200, 2000, 42, 0.98
KAPPA = max(u * u * norm.sf(u) for u in np.linspace(.5, 2, 15001)); Z95 = norm.isf(.05)
HERE = os.path.dirname(os.path.abspath(__file__))
DESIGNS = ["iid", "shock05", "shock15", "shock40", "mix", "spread", "style", "style_many", "skew_few", "skew", "skew_many", "factor", "quit", "gradient", "talent", "edge5", "edge15"]

def draw(r, design):
    per = 8 if design.endswith("_many") else 1 if design.endswith("_few") else 2; design = design.split("_")[0]
    active = r.integers(8, 21, W); wid, day = [], []
    for w in range(W):
        d = np.sort(r.choice(DAYS, active[w], replace=False)); wid.append(np.full(per * active[w], w)); day.append(np.repeat(d, per))
    wid, day = np.concatenate(wid), np.concatenate(day); n = len(wid); odd = (np.arange(W) % 2 == 0)[wid]
    s = np.exp(r.normal(0, .5, n) + r.normal(0, .5, W)[wid])
    if design == "style":
        p = np.where(odd, .9, .02); x = MU * (r.random(n) < p) / p
    elif design == "skew":
        a = .05; x = MU * np.where(odd, 1 + .002 * r.normal(size=n), np.where(r.random(n) < .95, 1 + a, 1 - 19 * a))
    elif design == "factor":
        x = MU * (1 + .1 * np.where(odd, 1, -1) * r.normal(size=DAYS)[day] + .1 * r.normal(size=n))
    elif design == "quit":
        s = 1 + 1e-6 * r.random(n); x = 2. * (r.random(n) < .5); g = wid * 2 + (day >= DAYS // 2); cum = np.cumsum(x - 1)
        first = np.r_[True, np.diff(g) != 0]; base = np.maximum.accumulate(np.where(first, np.arange(n), 0)); level = cum - (cum[base] - (x[base] - 1))
        hit = (level <= -2) & odd; k = np.cumsum(hit) - hit; keep = (k - k[base]) == 0   # drop everything after the first time two units down
        wid, day, s, x = wid[keep], day[keep], s[keep], x[keep]
    elif design in ("mix", "spread"):
        v = .25 * (1.9086 * (r.random(W) < 1 / 1.9086) if design == "mix" else np.exp(r.normal(size=W) - .5))[wid]; sg = np.sqrt(np.log1p(v)); x = MU * np.exp(sg * r.normal(size=n) - sg**2 / 2)
    else:
        rho = {"shock05": .05, "shock15": .15, "shock40": .40}.get(design, 0.); sig = .8
        z = r.normal(size=(W, DAYS))[wid, day] * np.sqrt(rho) + r.normal(size=n) * np.sqrt(1 - rho); x = MU * np.exp(sig * z - sig**2 / 2)
        if design.startswith("edge"): x = x * np.where((np.arange(W) % 10 == 0)[wid], 1 + int(design[4:]) / 100, 1.)
        if design == "talent": x = x * np.maximum(1 + .05 * r.normal(size=W), 0)[wid]
        if design == "gradient": x = x * (np.argsort(np.argsort(s)) / n * .4 + .8)
    return wid, day, s, x

def stats(x, s, wid, half, S, elig, both, S1, S2, mu):
    c = s * x; roi = np.bincount(wid, c, W) / S; c2 = np.bincount(wid, c * half, W); c1 = np.bincount(wid, c, W) - c2
    a, b = (c1 / S1)[both], (c2 / S2)[both]; top = a >= np.quantile(a, .9); n2, d2 = c2[both], S2[both]
    e = s * (x - mu); T = np.bincount(wid, e, W) / np.sqrt(np.maximum(np.bincount(wid, e * e, W), 1e-12))
    return roi[elig], np.corrcoef(rankdata(a), rankdata(b))[0, 1], n2[top].sum() / d2[top].sum(), a, b, T[elig]

def leader(x, s, wid, day, half, cell):
    """Later gain of the leaders above their cells' stake-weighted means, t statistic over days. Eligibility and ranking use the first half only."""
    e = s * (x - (np.bincount(cell, s * x) / np.maximum(np.bincount(cell, s), 1e-12))[cell]); h1 = half == 0
    n1 = np.bincount(wid[h1], minlength=W); r1 = np.bincount(wid[h1], (s * x)[h1], W) / np.maximum(np.bincount(wid[h1], s[h1], W), 1e-12)
    ok = n1 >= 5; top = ok & (r1 >= np.quantile(r1[ok], .9)); m = top[wid] & ~h1
    G = np.bincount(day[m], e[m], DAYS)[DAYS // 2:]; Q = np.bincount(day[m], s[m], DAYS)[DAYS // 2:]; k = Q > 0; lead = G.sum() / Q.sum()
    t = G.sum() / np.sqrt((((G - lead * Q)[k])**2).sum() * k.sum() / (k.sum() - 1)); return lead, t > student.ppf(.975, k.sum() - 1)

def one(a):
    k, rep = a; design = DESIGNS[k]; r = np.random.default_rng([20261222, k, rep]); wid, day, s, x = draw(r, design); half = (day >= DAYS // 2).astype(float)
    cnt = np.bincount(wid, minlength=W); h2 = np.bincount(wid, half, W); elig = cnt >= 10; both = (h2 >= 5) & (cnt - h2 >= 5)
    S = np.bincount(wid, s, W); S2 = np.bincount(wid, s * half, W); S1 = S - S2; S1[S1 <= 0] = np.nan; S2[S2 <= 0] = np.nan
    dec = np.minimum((np.argsort(np.argsort(s)) * 10) // len(s), 9); cell = day * 10 + dec; idx = np.argsort(cell, kind="stable")
    mu = (np.bincount(cell, x) / np.maximum(np.bincount(cell), 1))[cell]; args = (s, wid, half, S, elig, both, S1, S2, mu)
    roi, rho, top, a1, a2, T = stats(x, *args); nr = np.empty((B, elig.sum())); nT = np.empty_like(nr); n_rho = np.empty(B); n_top = np.empty(B); m1 = m2 = q1 = q2 = 0.
    for b in range(B):
        xp = np.empty_like(x); xp[idx] = x[np.argsort(cell + r.random(len(x)), kind="stable")]
        nr[b], n_rho[b], n_top[b], y1, y2, nT[b] = stats(xp, *args); m1 = m1 + y1 / B; m2 = m2 + y2 / B; q1 = q1 + y1**2 / B; q2 = q2 + y2**2 / B
    f = lambda o, n: (o > np.percentile(n, 95, axis=0) + 1e-12); above, ab_t = f(roi, nr), f(T, nT); se = above.std() / np.sqrt(len(above)); Z = (roi - nr.mean(0)) / nr.std(0)
    prod = (a1 - m1) / np.sqrt(q1 - m1**2) * (a2 - m2) / np.sqrt(q2 - m2**2); lead, lrej = leader(x, s, wid, day, half, cell)
    return dict(share=above.mean(), h4=above.mean() - 1.96 * se > .05, above_limit=above.mean() - 1.96 * se > .0638, share_student=ab_t.mean(), z2=(Z**2).mean(), share_minus_limit=above.mean() - KAPPA * (Z**2).mean() / Z95**2,
                rho=rho, rho_rej=rho > np.percentile(n_rho, 97.5), top_minus_null=top - n_top.mean(), top_rej=top > np.percentile(n_top, 97.5), prod=prod.mean(), prod_rej=prod.mean() / prod.std() * np.sqrt(len(prod)) > 1.96, lead=lead, lead_rej=lrej)

if __name__ == "__main__":
    out = {"replications": R, "permutations": B, "traders": W}
    with Pool(NP) as pool:
        for k, design in enumerate(DESIGNS):
            t0 = time.time(); L = pool.map(one, [(k, i) for i in range(R)], chunksize=2)
            m = {q: float(np.mean([l[q] for l in L])) for q in L[0]}; m["share_sd"] = float(np.std([l["share"] for l in L]))
            out[design] = m; print(design, {a: round(b, 4) for a, b in m.items()}, round(time.time() - t0), "s", flush=True); json.dump(out, open(f"{HERE}/sim_tests.json", "w"), indent=1)
