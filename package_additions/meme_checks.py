"""Unregistered robustness checks on the memecoin retail positions (same retail rules, days and halves as s3_analyze.py).

Reads s2_positions.parquet. Writes meme_checks.json next to this file, after every step.
  base      pooled RTP, share ahead, concentration of stake, wallet-weighted return
  daily     cash in and out by first-buy day and by launch day; moving-block bootstrap; RTP without the outage launches
  h2        stake-matched gamblers for all retail wallets, wallets staking 0.1 SOL or more, and without dust (50 replays)
  icc       correlation of a wallet's cell-normalised outcomes, for pairs of positions on the same day and on different days
  leader    later gain of first-half leaders above their cells' means, every decile, clustered by day, by 3-day block and by token
  h4/h5     the registered null (200 permutations)
Usage: python meme_checks.py <s2_positions.parquet> <package python folder> <temp folder>
"""
import json, os, sys, time
import duckdb, numpy as np
from scipy.stats import rankdata, spearmanr
SRC, PKG, TMP = sys.argv[1:4]; sys.path.insert(0, PKG)
from casino_games import baccarat, craps_pass, plinko_16_high, roulette
from sweet_bonanza_law import sb_law
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = f"{HERE}/meme_checks.json"; res = {}; T0 = time.time()
def save(k, v):
    res[k] = v; json.dump(res, open(OUT, "w"), indent=1, default=float); print(f"[{time.time()-T0:.0f}s]", k, json.dumps(v, default=float)[:1500], flush=True)
W0 = 1786147200  # 2026-08-08 00:00 UTC
c = duckdb.connect(); c.sql(f"set threads=2; set memory_limit='8GB'; set temp_directory='{TMP}'; set TimeZone='UTC'")
assert c.sql("select epoch(timestamptz '2026-08-08 00:00:00+00')").fetchone()[0] == W0
base = ("not is_creator and not is_launch_block and not is_distributed and not is_protocol and not is_atomic_bot and max_hour <= 200 "
        "and not oversold and cash_in > 0 and isfinite(cash_out)")
a = c.sql(f"""with b as (select hash(w) wh, epoch(first_t) t, epoch(last_t) t2, epoch(t_create) tc, cash_in, cash_out, hash(mint) mh, (coalesce(n_buy_pool, 0) > 0 and coalesce(cost_buy_curve, 0) = 0) pool from read_parquet('{SRC}') where {base}),
     m as (select ({W0} + max(t)) / 2 mid from b)
     select (dense_rank() over (order by wh) - 1)::int wid, floor((t - {W0}) / 86400)::smallint d, floor((tc - {W0}) / 86400)::smallint ld,
            (t >= m.mid)::tinyint half, (t - tc)::float age, (t2 - t)::float held, (dense_rank() over (order by mh) - 1)::int tok, pool::tinyint pool, cash_in, cash_out from b, m order by wid, t, cash_in, cash_out""").fetchnumpy()
c.close()
a = {k: np.asarray(v) for k, v in a.items()}
wid, day, ld, half, age, hold, tok, pool, cin, cout = (a[k] for k in ("wid", "d", "ld", "half", "age", "held", "tok", "pool", "cash_in", "cash_out")); pool = pool.astype(np.int64)
cin = cin.astype(float); cout = cout.astype(float); day = day.astype(np.int64); half = half.astype(np.int8); X = cout / cin
n = len(cin); W = int(wid[-1]) + 1; starts = np.r_[0, np.flatnonzero(np.diff(wid)) + 1]; npos = np.bincount(wid)
tot = np.add.reduceat(cin, starts); out_w = np.add.reduceat(cout, starts); roi = out_w / tot; ahead = out_w > tot
o = np.argsort(cin, kind="stable"); cs = np.cumsum(cin[o]); q = lambda f: int(n * f)
def trim(f): k = q(1 - f); return dict(rtp=float(cout[o[:k]].sum() / cs[k - 1]), stake_share_removed=float(1 - cs[k - 1] / cs[-1]))
save("base", dict(positions=n, wallets=W, rtp=cout.sum() / cin.sum(), share_ahead=ahead.mean(), stake_share_by_decile=[float((cs[q((i + 1) / 10) - 1] - (cs[q(i / 10) - 1] if i else 0)) / cs[-1]) for i in range(10)],
     without_top_1pct=trim(.01), without_top_10pct=trim(.1), wallet_mean_roi=roi.mean(), wallet_median_roi=np.median(roi),
     wallet_mean_roi_01sol=roi[tot >= 1e8].mean(), wallet_median_roi_01sol=np.median(roi[tot >= 1e8]), negative_age=int((age < 0).sum())))
big10 = cin > 1e10
save("large", dict(share_of_positions_above_10sol=float(big10.mean()), share_of_stake_above_10sol=float(cin[big10].sum() / cin.sum()), rtp_above=float(cout[big10].sum() / cin[big10].sum()), rtp_below=float(cout[~big10].sum() / cin[~big10].sum()), share_of_net_loss_above=float((cin - cout)[big10].sum() / (cin - cout).sum()), bought_in_pool_share=float(pool.mean()), rtp_pool=float(cout[pool == 1].sum() / cin[pool == 1].sum()), rtp_curve=float(cout[pool == 0].sum() / cin[pool == 0].sum())))
# daily totals and block bootstrap
R = np.random.default_rng(20261224); dd = {}
for name, d in (("first_buy_day", day), ("launch_day", ld.astype(np.int64))):
    lo = d.min(); I = np.bincount(d - lo, cin); O = np.bincount(d - lo, cout); k = len(I); r = O / I; e = O - (O.sum() / I.sum()) * I
    e0 = e - e.mean(); cis = {}
    for b in (1, 3, 5, 7):
        m = int(np.ceil(k / b)); s = R.integers(0, k, (10000, m)); ix = ((s[:, :, None] + np.arange(b)) % k).reshape(10000, -1)[:, :k]
        cis[b] = [float(z) for z in np.percentile(O[ix].sum(1) / I[ix].sum(1), [2.5, 97.5])]
    dd[name] = dict(first=int(lo), cash_in=(I / 1e9).tolist(), cash_out=(O / 1e9).tolist(), rtp=r.tolist(), autocorr1=float((e0[1:] * e0[:-1]).sum() / (e0**2).sum()), circular_block_ci=cis)
g = (ld >= 26) & (ld <= 31)  # launches 3 to 8 September
dd["without_launches_3_8_sep"] = float(cout[~g].sum() / cin[~g].sum()); dd["launches_3_8_sep"] = float(cout[g].sum() / cin[g].sum())
save("daily", dd)
# H2 by subset
games = {"European roulette": roulette(37)["even-money"], "American roulette": roulette(38)["even-money"], "Craps": craps_pass(), "Baccarat": baccarat()["banker"], "Plinko": plinko_16_high(), "Sweet Bonanza": sb_law()}
dust = cin < 1e6; tot_nd = np.add.reduceat(np.where(dust, 0, cin), starts); out_nd = np.add.reduceat(np.where(dust, 0, cout), starts)
big = tot >= 1e8; nd = tot_nd > 0; fday = day[starts]; D2 = 50
h2 = dict(retail=dict(all=ahead.mean(), sol01=ahead[big].mean(), nodust=(out_nd > tot_nd)[nd].mean()), wallets=dict(all=W, sol01=int(big.sum()), nodust=int(nd.sum())), games={})
for gname, law in games.items():
    v = np.array([float(z) for z in law]); p = np.array([float(z) for z in law.values()]); cdf = np.cumsum(p / p.sum()); A = np.zeros(W); B = np.zeros(W)
    for _ in range(D2):
        z = v[np.searchsorted(cdf, R.random(n), side="right").clip(0, len(v) - 1)] * cin
        A += np.add.reduceat(z, starts) > tot; B += np.add.reduceat(np.where(dust, 0, z), starts) > tot_nd
    A /= D2; B /= D2; rec = dict(all=A.mean(), sol01=A[big].mean(), nodust=B[nd].mean())
    # interval of the gap, wallets clustered by the day of their first position
    for nm, mask in (("all", np.ones(W, bool)), ("sol01", big)):
        s = np.bincount(fday[mask], (ahead - A)[mask], 42); m = np.bincount(fday[mask], minlength=42); ix = R.integers(0, 42, (4000, 42))
        rec["gap_ci_" + nm] = [float(z) for z in np.percentile(s[ix].sum(1) / m[ix].sum(1), [2.5, 97.5])]
    h2["games"][gname] = {k: (float(z) if not isinstance(z, list) else z) for k, z in rec.items()}
save("h2", h2)
# cells
dec = np.empty(n, np.int64); dec[o] = np.arange(n) * 10 // n
ab = np.digitize(age, [10, 60, 300, 3600, 86400]); hb = np.digitize(hold, [10, 60, 300, 1800, 86400])
cells = {"registered": day * 10 + dec, "entry_age": (day * 10 + dec) * 6 + ab, "holding_time": (day * 10 + dec) * 6 + hb, "entry_age_phase": ((day * 10 + dec) * 6 + ab) * 2 + pool, "both": ((day * 10 + dec) * 6 + ab) * 6 + hb}
# leader test: ranking and eligibility on the first half only; later gain above the stake-weighted mean of the cell; clustered by day, 3-day blocks and token
from scipy.stats import t as student
def leader(cell, elig2=1):
    k = np.unique(cell, return_inverse=True)[1]; sw = np.bincount(k, cin); e = cout - cin * (np.bincount(k, cout) / sw)[k]; h2 = half == 1
    n1 = np.bincount(wid[~h2], minlength=W); n2_ = np.bincount(wid[h2], minlength=W); I1 = np.bincount(wid[~h2], cin[~h2], W); r1 = np.bincount(wid[~h2], cout[~h2], W) / np.maximum(I1, 1); g1 = np.bincount(wid[~h2], e[~h2], W) / np.maximum(I1, 1)
    out = {}
    for nm, sc in (("by_roi", r1), ("by_excess", g1)):
        ok = (n1 >= 5) & (n2_ >= elig2); qs = np.quantile(sc[ok], np.arange(.1, 1, .1)); dc = np.where(ok, np.searchsorted(qs, sc, side="right"), -1); rows = []
        for j in range(10):
            m = h2 & (dc[wid] == j); Q = np.bincount(day[m], cin[m], 42); G = np.bincount(day[m], e[m], 42); u = Q > 0; D = int(u.sum()); lead = G.sum() / Q.sum(); z = G - lead * Q
            se = np.sqrt((z[u]**2).sum() * D / (D - 1)) / Q.sum(); b3 = np.bincount(np.arange(42) // 3, z); se3 = np.sqrt((b3**2).sum() * (D / 3) / (D / 3 - 1)) / Q.sum(); zt = np.bincount(tok[m], e[m] - lead * cin[m]); set_ = np.sqrt((zt**2).sum()) / Q.sum()
            xc = np.minimum(cout[m], 10 * cin[m]); rows.append(dict(decile=j + 1, wallets=int((ok & (dc == j)).sum()), positions=int(m.sum()), days=D, later_rtp=float(cout[m].sum() / Q.sum()), cell_mean=float(cout[m].sum() / Q.sum() - lead), lead=float(lead), se_day=float(se), se_3day=float(se3), se_token=float(set_), p_day=float(2 * student.sf(abs(lead / se), D - 1)), later_rtp_capped10=float(xc.sum() / Q.sum()), days_positive=int((G[u] > 0).sum())))
        out[nm] = rows
    return out
for name, cell in cells.items(): save("leader_" + name, leader(cell))
save("leader_registered_both_halves5", leader(cells["registered"], 5))
# correlation of normal scores within the registered cells
from scipy.special import ndtri
idx = np.lexsort((R.random(n), X, cells["registered"])); s = cells["registered"][idx]; b0 = np.r_[0, np.flatnonzero(np.diff(s)) + 1, n]; sz = np.diff(b0)
u = np.empty(n); u[idx] = ndtri((np.arange(n) - np.repeat(b0[:-1], sz) + .5) / np.repeat(sz, sz))
key = np.r_[True, (np.diff(wid) != 0) | (np.diff(day) != 0)]; wd = np.cumsum(key) - 1; first = np.flatnonzero(key); wwd = wid[first]
S = np.bincount(wd, u); Q = np.bincount(wd, u * u); m = np.bincount(wd)
same = np.bincount(wwd, S * S - Q, W); nsame = np.bincount(wwd, m * (m - 1.), W); diff = np.bincount(wwd, S, W)**2 - np.bincount(wwd, S * S, W); ndiff = npos.astype(float)**2 - np.bincount(wwd, m * 1. * m, W)
e10 = npos >= 10
Uw = np.bincount(wid, u, W); own = np.bincount(wid, u * u, W) / npos; tot2 = Uw**2 / npos; e_ = npos >= 10; adj = np.average(own, weights=npos)
save("variance_ratio_normal_scores", dict(own_risk=float((own / adj)[e_].mean()), total=float((tot2 / adj)[e_].mean()), own_risk_sd=float((own / adj)[e_].std()), mean_score_adjusted=float(((tot2 - npos * (Uw / npos).mean()**2) / adj)[e_].mean()), share_above_normal=float((Uw / np.sqrt(npos) > 1.6448536)[e_].mean())))
f = lambda num, den: dict(pair_weighted=float(num[e10].sum() / den[e10].sum()), wallet_weighted=float((num[e10 & (den > 0)] / den[e10 & (den > 0)]).mean()))
save("icc", dict(same_day=f(same, nsame), different_days=f(diff, ndiff), mean_positions=float(npos[e10].mean()), median_positions=float(np.median(npos[e10]))))
del u, S, Q, idx, s
# H4 and H5
elig = npos >= 10; h = half == 1; n2 = np.bincount(wid, h, W); both = (npos - n2 >= 5) & (n2 >= 5); den2 = np.bincount(wid, cin * h, W); den1 = tot - den2
def stats(co):
    tw = np.add.reduceat(co, starts); o2 = np.bincount(wid, co * h, W); r1 = ((tw - o2)[both] / den1[both]); r2 = o2[both] / den2[both]
    top = r1 >= np.quantile(r1, .9); return (tw / tot)[elig], np.corrcoef(rankdata(r1), rankdata(r2))[0, 1], o2[both][top].sum() / den2[both][top].sum(), o2[both][~top].sum() / den2[both][~top].sum(), r1, r2
obs = stats(cout); B = 200
for name, cell in [("registered", cells["registered"])]:  # any other entry of cells can be added; about 17 minutes each
    ix = np.argsort(cell, kind="stable"); s = cell[ix]; b0 = np.r_[0, np.flatnonzero(np.diff(s)) + 1, n]; xs = X[ix].copy()
    nr = np.empty((B, int(elig.sum())), np.float32); rho = np.empty(B); top = np.empty(B); rest = np.empty(B); Xp = np.empty(n); m1 = m2 = q1 = q2 = 0.
    for b in range(B):
        for i, j in zip(b0[:-1], b0[1:]): R.shuffle(xs[i:j])
        Xp[ix] = xs; nr[b], rho[b], top[b], rest[b], y1, y2 = stats(cin * Xp); m1 = m1 + y1 / B; m2 = m2 + y2 / B; q1 = q1 + y1**2 / B; q2 = q2 + y2**2 / B
        if b == 0: print("one permutation done", round(time.time() - T0), flush=True)
    p95 = np.empty(nr.shape[1])
    for i in range(0, nr.shape[1], 50000): p95[i:i + 50000] = np.percentile(nr[:, i:i + 50000].astype(np.float32), 95, axis=0)
    sh = (nr > p95).mean(1)  # share of wallets above the threshold in each permutation: spread caused by dependence between wallets
    zz = (obs[0] - nr.mean(0)) / nr.std(0); zc = float(np.mean(np.minimum(zz**2, 25)))
    npe = npos[elig]; bins = {f'{lo}-{hi}': (float((obs[0] > p95)[(npe >= lo) & (npe <= hi)].mean()), int(((npe >= lo) & (npe <= hi)).sum()), float(np.median(((p95 - nr.mean(0)) / nr.std(0))[(npe >= lo) & (npe <= hi)])), float(np.mean(np.minimum(zz, 1e9)[(npe >= lo) & (npe <= hi)]**2))) for lo, hi in ((10, 19), (20, 49), (50, 99), (100, 10**9))}
    ab_ = obs[0] > p95; s1, s2 = np.sqrt(np.maximum(q1 - m1**2, 1e-18)), np.sqrt(np.maximum(q2 - m2**2, 1e-18)); z1, z2 = (obs[4] - m1) / s1, (obs[5] - m2) / s2
    fb = fday[np.flatnonzero(both)]; two = {}   # product of a wallet's standardized returns in the two halves
    for nm, v in (("raw", z1 * z2), ("capped5", np.clip(z1, -5, 5) * np.clip(z2, -5, 5))):
        sd_, m_ = np.bincount(fb, v, 42), np.bincount(fb, minlength=42); ix_ = R.integers(0, 42, (4000, 42)); two[nm] = dict(mean=float(v.mean()), wallet_se=float(v.std() / np.sqrt(len(v))), day_ci=[float(k) for k in np.nanpercentile(sd_[ix_].sum(1) / np.maximum(m_[ix_].sum(1), 1), [2.5, 97.5])])
    two.update(z1_mean=float(z1.mean()), z2_mean=float(z2.mean()), z1_sq=float((z1**2).mean()), z2_sq=float((z2**2).mean()))
    save("null_" + name, dict(cells=len(b0) - 1, z2_capped25=zc, z_mean=float(zz.mean()), z2_raw=float((zz**2).mean()), z2_capped100=float(np.minimum(zz**2, 100).mean()), two_halves=two, by_positions_share_n_threshold_z2=bins, z_quantiles=[float(k) for k in np.percentile(zz, [1, 5, 10, 25, 50, 75, 90, 95, 99])], share_bottom=float((obs[0] < np.percentile(nr[:, :], 5, axis=0)).mean()) if len(p95) < 1e6 else None, h4_share=float(ab_.mean()), h4_wallet_se=float(ab_.std() / np.sqrt(len(ab_))), perm_share_mean=float(sh.mean()), perm_share_sd=float(sh.std()), perm_share_max=float(sh.max()),
         rho=float(obs[1]), rho_null_mean=float(rho.mean()), rho_null975=float(np.percentile(rho, 97.5)), top=float(obs[2]), others=float(obs[3]), top_null_mean=float(top.mean()), top_null975=float(np.percentile(top, 97.5)), others_null_mean=float(rest.mean())))
    del nr
print("DONE", round(time.time() - T0))
