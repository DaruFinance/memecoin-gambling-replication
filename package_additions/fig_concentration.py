"""Chance that a gambler ends ahead against the number of equal bets, for the six games (exact payout laws; Sweet Bonanza approximate).
Monte Carlo over multinomial counts, 400,000 sessions per point. Writes concentration.json and the figure.
Usage: python fig_concentration.py <package python folder> <output pdf>"""
import json, os, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
from casino_games import baccarat, craps_pass, plinko_16_high, roulette
from sweet_bonanza_law import sb_law
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
G = {"European roulette": roulette(37)["even-money"], "American roulette": roulette(38)["even-money"], "Craps (pass line)": craps_pass(),
     "Baccarat (banker)": baccarat()["banker"], "Plinko (16 rows, high)": plinko_16_high(), "Sweet Bonanza (approx.)": sb_law()}
N = [1, 2, 3, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000]; r = np.random.default_rng(20261223); out = {}
for g, law in G.items():
    v = np.array([float(a) for a in law]); p = np.array([float(a) for a in law.values()]); p = p / p.sum()
    mu = float((v * p).sum()); s2 = float((p * v**2).sum() - mu**2)
    out[g] = dict(mu=mu, sd=s2**.5, ahead={n: float((r.multinomial(n, p, 400000) @ v > n + 1e-9).mean()) for n in N})
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "concentration.json"), "w"), indent=1)
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(6.3, 3.1))
for (g, o), (c, m, l) in zip(out.items(), [("black", "o", "-"), ("black", "s", "--"), ("#6b7280", "^", "-"), ("#6b7280", "D", "--"), ("#c2410c", "o", "-"), ("#c2410c", "s", "--")]):
    ax.plot(N, [o["ahead"][n] for n in N], color=c, marker=m, ls=l, ms=3.5, lw=1.1, mfc="white", label=g)
ax.set_xscale("log"); ax.set_ylim(0, .55); ax.set_xlabel("Number of equal bets, 1/H"); ax.set_ylabel("Chance of ending ahead")
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:,.0f}")); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(.5, -.2), ncol=3); fig.savefig(sys.argv[2], bbox_inches="tight"); print(json.dumps(out, indent=1))
