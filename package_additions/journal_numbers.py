"""Numbers quoted in the paper beyond the 315 of paper_numbers.csv, computed from results/aggregates and the JSON files in this folder.

Writes journal_numbers.tex and journal_numbers.csv next to this file.
Run from this folder, or pass the aggregates folder: python journal_numbers.py <aggregates>
"""
import csv, json, math, os, sys
from scipy.optimize import minimize_scalar
from scipy.stats import norm
here = os.path.dirname(os.path.abspath(__file__))
agg = sys.argv[1] if len(sys.argv) > 1 else "../results/aggregates"
J = lambda f: json.load(open(f"{agg}/{f}.json"))
hl = J("s3_results_hl")["H1"]
rows = []
def m(name, val, src): rows.append((name, val, src))
loss, loss_lo = 1 - hl["pooled_rtp"], 1 - hl["ci"][0]
g = {k: v["rtp"] for k, v in hl["vs_games"].items()}
# average leverage at which pooled RTP per unit of margin would equal a game's RTP: (1 - RTP_G) / (1 - RTP_notional)
lev = {k: (1 - r) / loss for k, r in g.items()}
lev_lo = {k: (1 - r) / loss_lo for k, r in g.items()}
best = max(g, key=g.get); worst = min(g, key=g.get)
m("HlLossBp", f"{1e4 * loss:.1f}", "1 - pooled RTP, basis points")
m("HlLossBpHi", f"{1e4 * loss_lo:.0f}", "1 - lower bound of the RTP interval, basis points")
m("LevBest", f"{lev[best]:.0f}", f"break-even leverage against {best}")
m("LevWorst", f"{lev[worst]:.0f}", f"break-even leverage against {worst}")
m("LevBestLo", f"{lev_lo[best]:.0f}", f"same at the lower bound, {best}")
m("LevWorstLo", f"{lev_lo[worst]:.0f}", f"same at the lower bound, {worst}")
# strict exceedance of numpy's linear 95th percentile of B = 200 draws needs at least 190 draws strictly below
B = 200; k = math.floor(0.95 * (B - 1)) + 1
m("PermBound", f"{100 * (B + 1 - k) / (B + 1):.2f}\\%", f"(B+1-k)/(B+1), B={B}, k={k}")
# Theorem on unequal variances: P(exceed) <= kappa * E[V] / z^2, kappa = max u^2 (1 - Phi(u))
opt = minimize_scalar(lambda u: -u * u * norm.sf(u), bounds=(.5, 2), method="bounded"); us, kappa = opt.x, -opt.fun; z = norm.isf(.05)
m("Kappa", f"{kappa:.4f}", "max over u of u^2 (1 - Phi(u))"); m("UStar", f"{us:.3f}", "its argmax")
m("VStar", f"{(z / us) ** 2:.2f}", "variance ratio of the least favourable law at the 5% level"); m("VShare", f"{100 * (us / z) ** 2:.0f}\\%", "share of wallets at that variance when E[V] = 1")
m("BoundFive", f"{100 * kappa / z**2:.2f}\\%", "kappa / z^2 at the 5% level"); m("BoundOne", f"{100 * kappa / norm.isf(.01)**2:.2f}\\%", "same at the 1% level")
m("AlphaFlip", f"{100 * norm.sf(3 ** .5):.2f}\\%", "level at which z^2 = 3")
LIM = json.load(open(f"{here}/limits.json")); pc = lambda x, k=2: f"{100 * x:.{k}f}\\%"
m("BoundB", pc(LIM["B200"]["limit"]), "limits.json"); m("SizeB", pc(LIM["B200"]["size"]), "limits.json"); m("LogSpread", pc(LIM["lognormal spread, mean 1"]["1.0"], 1), "limits.json")
m("ShapeAny", pc(LIM["shapes"]["any"], 0), "limits.json"); m("ShapeUni", pc(LIM["shapes"]["unimodal"], 1), "limits.json"); m("ShapeSym", pc(LIM["shapes"]["symmetric_unimodal"], 1), "limits.json")
for v, n in (("meme", "Meme"), ("hl", "Hl"), ("pm", "Pm")):
    h = J(f"s3_results_{v}")["H4"]; q = h["share_above_null95"]
    l = LIM[v]; m(n + "VMin", f"{l['smallest_mean_variance_ratio']:.2f}", "limits.json"); m(n + "VEqual", f"{l['common_variance_ratio']:.2f}", "limits.json")
    if v != "pm": m(n + "RhoTen", f"{l['correlation_ten_positions']:.3f}", "limits.json")
    m(n + "HfourTwo", f"{100 * q:.2f}\\%", "H4 share, two decimals"); m(n + "HfourLoTwo", f"{100 * h['ci'][0]:.2f}\\%", ""); m(n + "HfourHiTwo", f"{100 * h['ci'][1]:.2f}\\%", "")
# flows by class
sec = J("s3_secondary"); cl = {r["cls"][0]: r for r in sec["meme_classes_sol"]}
names = {"0": "Retail", "1": "Creator", "2": "Launch", "4": "Protocol", "5": "Atomic", "6": "Hour", "7": "NoBasis"}
for k, n in names.items():
    r = cl[k]; m("Flow" + n + "N", f"{r['n']:,}", "s3_secondary meme_classes_sol"); m("Flow" + n + "In", f"{r['cash_in']/1e6:.2f}", "million SOL"); m("Flow" + n + "Out", f"{r['cash_out']/1e6:.2f}", "million SOL"); m("Flow" + n + "Net", f"{r['net']/1e6:+.2f}".replace("-", "$-$").replace("+", "$+$"), "million SOL")
al = list(cl.values()); I, O = sum(r["cash_in"] for r in al), sum(r["cash_out"] for r in al)
m("FlowAllN", f"{sum(r['n'] for r in al):,}", "all classes"); m("FlowAllIn", f"{I/1e6:.2f}", ""); m("FlowAllOut", f"{O/1e6:.2f}", ""); m("FlowAllNet", f"$-${(I-O)/1e6:.2f}", ""); m("FlowAllRTP", f"{O/I:.3f}", "")
ins = cl["1"]["net"] + cl["2"]["net"]; m("InsiderNet", f"{ins/1e6:.2f}", "creators plus launch-block buyers, million SOL"); m("InsiderShare", f"{-100*ins/cl['0']['net']:.0f}\\%", "relative to the retail net loss")
m("FlowRetailLoss", f"{-cl['0']['net']/1e6:.2f}", ""); m("FlowNoBasisGain", f"{cl['7']['net']/1e6:.2f}", ""); b = [cl["0"], cl["7"]]; m("BoundNoBasis", f"{sum(r['cash_out'] for r in b)/sum(r['cash_in'] for r in b):.3f}", "retail pooled with positions without a cost basis")
b = [cl[k] for k in "0567"]; m("BoundOutsiders", f"{sum(r['cash_out'] for r in b)/sum(r['cash_in'] for r in b):.3f}", "retail, bots, high-frequency wallets and positions without a cost basis")
h = {r["cls"][0]: r for r in sec["hl_classes_usd"]}; m("HlPreN", f"{h['1']['n']:,}", "episodes open at the window start"); m("HlPreShare", f"{100*h['1']['n']/(h['1']['n']+h['0']['n']):.1f}\\%", "relative to retail plus carried-over episodes")
# slot tail share, wallets eligible for the tests, stake deciles
from pathlib import Path; sys.path.insert(0, str(Path(agg).resolve().parents[1] / "python"))
from sweet_bonanza_law import sb_law
law = {float(a): float(b) for a, b in sb_law().items()}; m("SbJack", f"{100*sum(a*b for a, b in law.items() if a >= 100)/sum(a*b for a, b in law.items()):.0f}\\%", "Sweet Bonanza, share of payout from 100x or more (approximate law)")
for v, n in (("meme", "Meme"), ("hl", "Hl"), ("pm", "Pm")):
    r = J(f"s3_results_{v}"); w = {"meme": 6693737, "hl": h["0"]["wallets"], "pm": sec["pm_classes_usd"][0]["wallets"]}[v]; assert v != "meme" or cl["0"]["wallets"] == w
    m(n + "HfourElig", f"{100*r['H4']['wallets_ge10']/w:.1f}\\%", "share of retail wallets in H4"); m(n + "HfiveElig", f"{100*r['H5']['wallets_both_halves']/w:.1f}\\%", "share of retail wallets in H5")
d = J("s3_explore_cuts")
m("MemeDecTwo", f"{d['meme_by_stake_decile'][1]['rtp']:.3f}", ""); m("MemeDecTenLo", f"{d['meme_by_stake_decile'][9]['lo']/1e9:.0f}", "SOL"); m("MemeDecOneHi", f"{d['meme_by_stake_decile'][0]['hi']/1e9:.4f}", "SOL")
m("PmDecOne", f"{d['pm_by_stake_decile'][0]['rtp']:.3f}", ""); m("PmDecOneHi", f"{d['pm_by_stake_decile'][0]['hi']:.2f}", "US$")
m("RobNoLiq", f"{J('s2_results')['robustness_pooled_rtp']['no liquidation value']:.3f}", "s2_results robustness_pooled_rtp")
cc = {g: o["ahead"] for g, o in json.load(open(f"{here}/concentration.json")).items()}
m("ConcPlinkoOne", f"{100*cc['Plinko (16 rows, high)']['1']:.0f}\\%", "concentration.json"); m("ConcPlinkoTwo", f"{100*cc['Plinko (16 rows, high)']['2']:.0f}\\%", ""); m("ConcRouOne", f"{100*cc['European roulette']['1']:.0f}\\%", ""); m("ConcRouTwo", f"{100*cc['European roulette']['2']:.0f}\\%", "")
tc = json.load(open(f"{here}/theorem_checks.json"))
for n, w in ((5, "Five"), (10, "Ten"), (40, "Forty")): m("StyleRho" + w, f"{tc[f'styles with equal means, n={n}']['rank_correlation']:.2f}", "theorem_checks.json")
m("AllWal", f"{sum(x['wallets'] for x in (cl['0'], h['0'], sec['pm_classes_usd'][0]))/1e6:.1f}", "retail wallets over the three venues, million")
c = J("results")["counts"]; m("SoneAllBets", f"{c['bets']:,}", ""); m("SoneExcl", f"{c['excluded']:,}", ""); m("CensusGap", f"{100*(1-1108160/J('s2_dune_full')['dune_census']['sol_curve_tokens']):.0f}\\%", "launches in the second source missing from the main data")
for r in csv.reader(open(f"{here}/sim_numbers.csv")): m(*r)
m("SkewNull", pc(json.load(open(f"{here}/skewed_null.json"))["share_above"], 0), "skewed_null.json")
M = json.load(open(f"{here}/meme_checks.json")); mc = lambda n, v: m(n, v, "meme_checks.json"); f3 = lambda x: f"{x:.3f}"
assert abs(M["base"]["rtp"] - J("s3_results_meme")["H1"]["pooled_rtp"]) < 1e-6
mc("StakeTopDec", pc(M["base"]["stake_share_by_decile"][9], 0)); mc("RtpNoTopDec", f3(M["base"]["without_top_10pct"]["rtp"]))
g = M["large"]; mc("BigPos", pc(g["share_of_positions_above_10sol"], 1)); mc("BigStake", pc(g["share_of_stake_above_10sol"], 0)); mc("BigRtp", f3(g["rtp_above"])); mc("BigRest", f3(g["rtp_below"])); mc("BigLoss", pc(g["share_of_net_loss_above"], 0)); mc("BuyPool", f3(g["rtp_pool"])); mc("BuyCurve", f3(g["rtp_curve"]))
mc("MedWal", f"{M['base']['wallet_median_roi']:.2f}"); mc("MedWalTenth", f"{M['base']['wallet_median_roi_01sol']:.2f}")
g = M["daily"]; b = g["first_buy_day"]["circular_block_ci"]["7"]; mc("DayAuto", f"{g['first_buy_day']['autocorr1']:.2f}"); mc("BlockLo", f3(b[0])); mc("BlockHi", f3(b[1])); mc("NoSepRtp", f3(g["without_launches_3_8_sep"])); mc("SepRtp", f3(g["launches_3_8_sep"]))
g = M["h2"]["games"]; o = [x["sol01"] for k, x in g.items() if k != "Sweet Bonanza"]; mc("TenthLo", pc(min(o), 1)); mc("TenthHi", pc(max(o), 1)); x = g["Sweet Bonanza"]; mc("TenthSB", pc(x["sol01"], 1)); mc("TenthSBLo", f"{100*x['gap_ci_sol01'][0]:.1f}".replace("-", "$-$")); mc("TenthSBHi", f"{100*x['gap_ci_sol01'][1]:.1f}")
n0 = M["null_registered"]; mc("ZsqCap", f"{n0['z2_capped25']:.2f}"); mc("LimitMeas", pc(LIM["B200"]["limit"] * n0["z2_capped25"], 1)); mc("ShareBottom", pc(n0["share_bottom"], 1)); b = n0["by_positions_share_n_threshold_z2"]; mc("CountFew", pc(b["10-19"][0], 1)); mc("CountMany", pc(b["100-1000000000"][0], 1))
mc("IccSame", f"{M['icc']['same_day']['wallet_weighted']:.2f}"); mc("IccDiff", f"{M['icc']['different_days']['wallet_weighted']:.2f}")
for r in csv.reader(open(f"{here}/leader_numbers.csv")): m(*r)
open(f"{here}/journal_numbers.tex", "w").write("".join(f"\\newcommand{{\\{a}}}{{{b}}}\n" for a, b, _ in rows))
w = csv.writer(open(f"{here}/journal_numbers.csv", "w", newline="")); w.writerow(["name", "value", "source"]); w.writerows(rows)
print(open(f"{here}/journal_numbers.tex").read())
