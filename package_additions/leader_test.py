"""Leader test on the memecoin retail positions: eligibility and ranking use the first half only.

Cells (all include the day of the first buy):
  stake10          stake decile of the whole position (the registered cells)
  stake100         stake percentile, with the top percentile split at its median
  stake_free       day only: nothing about the position that is decided after it opens
  stage            token age at entry (six classes) and bonding curve or pool, no stake
  stage_stake100   token age, curve or pool, and stake percentile
Benchmarks: stake-weighted mean of the same cell (same_day), the same without the leaders' own positions (without_leaders), and the mean of the
same class over the three preceding days (earlier_days, known when the position opens).
Also: share of the leaders' stake still open after the day of entry, serial correlation of daily leads, largest day, leave-one-day-out range.
Usage: python leader_test.py <s2_positions.parquet> <temp folder>     Writes leader_test.json
"""
import json, os, sys, time
import duckdb, numpy as np
from scipy.stats import binom, t as student
SRC, TMP = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); W0 = 1786147200; T0 = time.time()  # 2026-08-08 00:00 UTC
c = duckdb.connect(); c.sql(f"set threads=2; set memory_limit='5GB'; set temp_directory='{TMP}'; set TimeZone='UTC'")
base = ("not is_creator and not is_launch_block and not is_distributed and not is_protocol and not is_atomic_bot and max_hour <= 200 "
        "and not oversold and cash_in > 0 and isfinite(cash_out)")
a = c.sql(f"""with b as (select hash(w) wh, hash(mint) mh, epoch(first_t) t, epoch(last_t) t2, epoch(t_create) tc, cash_in, cash_out, coalesce(n_buy, 0) nb,
       (coalesce(n_buy_pool, 0) > 0 and coalesce(cost_buy_curve, 0) = 0) pool from read_parquet('{SRC}') where {base}),
     m as (select ({W0} + max(t)) / 2 mid from b)
     select (dense_rank() over (order by wh) - 1)::int wid, (dense_rank() over (order by mh) - 1)::int tok, floor((t - {W0}) / 86400)::int d, floor((t2 - {W0}) / 86400)::int d2,
            (t >= m.mid) h2, (t - tc)::float age, nb::float nb, pool::int pool, cash_in, cash_out from b, m""").fetchnumpy(); c.close()
wid, tok, day, day2, h2, age, nb, pool, cin, cout = (np.asarray(a[k]) for k in ("wid", "tok", "d", "d2", "h2", "age", "nb", "pool", "cash_in", "cash_out")); del a
h2 = h2.astype(bool); day = day.astype(np.int32); day2 = day2.astype(np.int16); pool = pool.astype(np.int8); age = age.astype(np.float32); nb = nb.astype(np.float32); n = len(cin); W = int(wid.max()) + 1; res = dict(positions=n, rtp=float(cout.sum() / cin.sum()))
o = np.argsort(cin, kind="stable"); rank = np.empty(n, np.int64); rank[o] = np.arange(n); del o; dec = (rank * 10 // n).astype(np.int32); pct = (rank * 100 // n).astype(np.int32); pct[rank >= n - n // 200] = 100; ab = np.digitize(age, [10, 60, 300, 3600, 86400]).astype(np.int32); del rank, age
cls = {"stake10": dec, "stake100": pct, "stake_free": np.zeros(n, np.int32), "stage": ab * 2 + pool, "stage_stake100": (ab * 2 + pool) * 101 + pct}
n1 = np.bincount(wid[~h2], minlength=W); I1 = np.bincount(wid[~h2], cin[~h2], W); r1 = np.bincount(wid[~h2], cout[~h2], W) / np.maximum(I1, 1); ok = n1 >= 5; qs = np.quantile(r1[ok], np.arange(.1, 1, .1))
grp = np.where(ok, np.searchsorted(qs, r1, side="right"), -1); gp = grp[wid]
def summary(m, mu):
    m = m & np.isfinite(mu); x, y, d = cin[m], (cout - cin * mu)[m], day[m]; Q = np.bincount(d, x, 42); G = np.bincount(d, y, 42); u = Q > 0; D = int(u.sum()); lead = G.sum() / Q.sum(); z = G - lead * Q; f = lambda s, k: float(np.sqrt((s**2).sum() * k / (k - 1)) / Q.sum())
    ld = (G / np.maximum(Q, 1))[u]; e = z[u]; k = tok[m]; loo = (G.sum() - G[u]) / (Q.sum() - Q[u]); pos = int((G[u] > 0).sum()); b3 = np.bincount(np.arange(42) // 3, z)
    return dict(positions=int(m.sum()), days=D, rtp=float(cout[m].sum() / Q.sum()), benchmark=float((cin * np.nan_to_num(mu))[m].sum() / Q.sum()), lead=float(lead), se_day=f(e, D), se_3day=f(b3, int((np.bincount(np.arange(42) // 3, Q) > 0).sum())), se_token=f(np.bincount(k, y - lead * x), len(np.unique(k))), p_day=float(2 * student.sf(abs(lead) / f(e, D), D - 1)),
                days_positive=pos, sign_test_p=float(binom.sf(pos - 1, D, .5)), autocorr1=float((e[1:] * e[:-1]).sum() / (e**2).sum()), largest_day_stake_share=float(Q.max() / Q.sum()), leave_one_day_out=[float(loo.min()), float(loo.max())], equal_weight_daily_mean=float(ld.mean()), equal_weight_t=float(ld.mean() / ld.std(ddof=1) * np.sqrt(D)))
L = h2 & (gp == 9); res["groups"] = dict(eligible=int(ok.sum()), leaders=int((grp == 9).sum()), leaders_with_later_position=int(len(np.unique(wid[L]))), leader_positions=int(L.sum()), stake_open_after_entry_day=float(cin[L & (day2 > day)].sum() / cin[L].sum()), positions_open_after_entry_day=float((day2 > day)[L].mean()), one_buy_positions=float((nb[L] == 1).mean()), one_buy_stake=float(cin[L & (nb == 1)].sum() / cin[L].sum()), all_one_buy=float((nb[h2] == 1).mean()))
print(json.dumps(res), round(time.time() - T0), flush=True)
def save(k, v): res[k] = v; json.dump(res, open(f"{HERE}/leader_test.json", "w"), indent=1); print(f"[{time.time()-T0:.0f}s]", k, json.dumps(v)[:900], flush=True)
for name, q in cls.items():
    K = int(q.max()) + 1; cell = day * K + q; I = np.bincount(cell, cin, 42 * K); O = np.bincount(cell, cout, 42 * K); r = {}
    with np.errstate(all="ignore"):
        mu = (O / I)[cell]; r["same_day"] = summary(L, mu); r["same_day_deciles"] = [dict(decile=j + 1, **{x: y for x, y in summary(h2 & (gp == j), mu).items() if x in ("rtp", "benchmark", "lead", "se_day", "positions")}) for j in range(10)]
        IL, OL = np.bincount(cell[L], cin[L], 42 * K), np.bincount(cell[L], cout[L], 42 * K); r["without_leaders"] = summary(L, np.where(I - IL > 1, (O - OL) / (I - IL), np.nan)[cell])
        Im, Om = I.reshape(42, K), O.reshape(42, K); P = lambda A: np.stack([A[max(0, d - 3):d].sum(0) for d in range(42)]); r["earlier_days"] = summary(L, (P(Om) / P(Im)).ravel()[cell])
        for nm, m in (("up_to_10_sol", cin <= 1e10), ("one_buy", nb == 1)):  # restricted leaders and benchmark
            I2, O2 = np.bincount(cell[m], cin[m], 42 * K), np.bincount(cell[m], cout[m], 42 * K); r["same_day_" + nm] = summary(L & m, (O2 / I2)[cell])
    save(name, r)
print("DONE", round(time.time() - T0))
