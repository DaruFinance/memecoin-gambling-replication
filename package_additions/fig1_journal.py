"""Figure 2 of the paper, drawn only from results/aggregates: cash venues and games above, Hyperliquid below on its own scale.
Usage: python fig1_journal.py <aggregates folder> <output pdf>"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
agg, out = sys.argv[1:3]
V = {k: json.load(open(f"{agg}/s3_results_{k}.json"))["H1"] for k in ("meme", "hl", "pm")}
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
GAMES = [("European roulette", "European roulette"), ("American roulette", "American roulette"), ("Craps pass line", "Craps (pass line)"),
         ("Baccarat banker", "Baccarat (banker)"), ("Plinko 16 high", "Plinko (16 rows, high)"), ("Sweet Bonanza", "Sweet Bonanza")]
rows = [(l, V["meme"]["vs_games"][k]["rtp"], None, "#6b7280") for k, l in GAMES]
rows += [("pump.fun memecoins (retail)", V["meme"]["pooled_rtp"], V["meme"]["ci"], "#c2410c"), ("Polymarket (retail)", V["pm"]["pooled_rtp"], V["pm"]["ci"], "#047857")]
rows.sort(key=lambda r: r[1])
fig, (a, b) = plt.subplots(2, 1, figsize=(6.3, 3.9), height_ratios=[8, 1.3], layout="constrained")
def draw(ax, rows, fmt):
    for i, (l, v, ci, c) in enumerate(rows):
        if ci: ax.errorbar(v, i, xerr=[[v - ci[0]], [ci[1] - v]], fmt="o", color=c, ms=5, capsize=3, lw=1.2)
        else: ax.plot(v, i, "s", color=c, ms=4.5, mfc="white", mew=1.2)
        ax.annotate(fmt.format(v), (1.01, i), xycoords=("axes fraction", "data"), va="center", fontsize=8, color=c)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    for t, r in zip(ax.get_yticklabels(), rows): t.set_color(r[3])
    ax.axvline(1, color="black", lw=0.6, ls=":")
draw(a, rows, "{:.3f}"); a.set_xlim(0.70, 1.01); a.set_xlabel("RTP per unit of cash paid", fontsize=8.5)
draw(b, [("Hyperliquid perpetuals (retail)", V["hl"]["pooled_rtp"], V["hl"]["ci"], "#1d4ed8")], "{:.4f}")
b.set_xlim(0.998, 1.0015); b.set_ylim(-0.6, 0.6); b.ticklabel_format(axis="x", useOffset=False); b.set_xlabel("RTP per unit of peak notional exposure (different scale)", fontsize=8.5)
fig.savefig(out, bbox_inches="tight")
