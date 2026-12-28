"""Leader-test table of Section 6.5 and the numbers quoted from it, from leader_test.json. Writes table_leader.tex and leader_numbers.csv (read by journal_numbers.py)."""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(f"{H}/leader_test.json")); g = d["groups"]; f = lambda x: f"{x:.3f}" if x >= 0 else f"$-${-x:.3f}"; pc = lambda x, k=0: f"{100 * x:.{k}f}\\%"
rows = [("Fixed when the position opens", None, None), ("Day", "stake_free", "same_day"), ("\\quad leaders left out of the benchmark", "stake_free", "without_leaders"), ("\\quad benchmark from three earlier days", "stake_free", "earlier_days"),
        ("Day, token age, curve or pool", "stage", "same_day"), ("\\quad leaders left out of the benchmark", "stage", "without_leaders"), ("\\quad benchmark from three earlier days", "stage", "earlier_days"),
        ("With the final stake", None, None), ("Day, stake decile", "stake10", "same_day"), ("Day, stake percentile", "stake100", "same_day"), ("Day, token age, curve or pool, stake percentile", "stage_stake100", "same_day"),
        ("\\quad benchmark from three earlier days", "stage_stake100", "earlier_days"),
        ("\\quad positions up to 10 SOL", "stage_stake100", "same_day_up_to_10_sol"), ("\\quad positions with a single purchase", "stage_stake100", "same_day_one_buy")]
body = ""; V = []
for n, k, b in rows:
    if k is None: body += f"\\multicolumn{{8}}{{@{{}}l}}{{\\emph{{{n}}}}} \\\\\n"; continue
    r = d[k][b]; V.append(r); body += f"{n} & " + " & ".join(f(r[x]) for x in ("rtp", "benchmark", "lead", "se_day", "se_3day", "se_token")) + f" & {r['days_positive']} of {r['days']} \\\\\n"
open(f"{H}/table_leader.tex", "w").write(r"""\begin{table}[t]
\centering\footnotesize
\caption{Leader test on memecoins: later return of the first half's top decile}\label{tab:leader}
\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lccccccc@{}}
\toprule
 & Leaders' & Bench- & & \multicolumn{3}{c}{Standard error by} & Days \\
\cmidrule(lr){5-7}
Cells & RTP & mark & Lead & day & 3 days & token & ahead \\
\midrule
""" + body + r"""\botrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item """ + f"{g['leaders']:,} leaders, chosen among {g['eligible']:,} wallets with at least five first-half positions; {g['leaders_with_later_position']:,} of them opened {g['leader_positions']:,} positions later" + r""". The benchmark is the stake-weighted mean multiple of retail positions in the same cell, with the leaders included and on the same day unless stated. Token age has six classes. The top stake percentile is split in two. Differences are computed before rounding. Not registered.
\end{tablenotes}
\end{table}
""")
s, t, u, w = d["stake_free"]["same_day"], d["stage"]["same_day"], d["stage_stake100"]["same_day"], d["stake10"]["same_day"]; z = lambda r: abs(r["lead"]) / max(r["se_day"], r["se_3day"], r["se_token"])
N = dict(LeadAll=f"{g['leaders']:,}", LeadElig=f"{g['eligible']:,}", LeadPos=f"{g['leader_positions']:,}", LeadRtp=f(s["rtp"]), LeadBench=f(s["benchmark"]), Lead=f(s["lead"]), LeadT=f"{s['lead'] / s['se_day']:.0f}", LeadPosDays=str(s["days_positive"]), LeadDays=str(s["days"]),
         LeadStage=f(t["lead"]), LeadStageBench=f(t["benchmark"]), LeadExplained=pc(1 - t["lead"] / s["lead"]), LeadFine=f(u["lead"]), LeadFineBench=f(u["benchmark"]), LeadFineExplained=pc(1 - u["lead"] / s["lead"]), LeadSmallRtp=f(d["stage_stake100"]["same_day_up_to_10_sol"]["rtp"]), LeadStageSe=f(max(t["se_day"], t["se_3day"], t["se_token"])), LeadTen=f(w["lead"]), LeadPrev=f(d["stake_free"]["earlier_days"]["lead"]), LeadPrevStage=f(d["stage"]["earlier_days"]["lead"]),
         LeadLo=f(min(r["lead"] for r in V)), LeadHi=f(max(r["lead"] for r in V)), LeadTmin=f"{min(map(z, V)):.1f}", LeadOpen=pc(g["stake_open_after_entry_day"], 1), LeadOne=pc(g["one_buy_stake"]), LeadLooLo=f(min(min(r["leave_one_day_out"]) for r in V)), LeadMaxDay=pc(s["largest_day_stake_share"]), LeadAuto=f"{t['autocorr1']:.2f}".replace("-", "$-$"), LagRtp=f(d["stake_free"]["same_day_deciles"][0]["rtp"]), LagLead=f(d["stage"]["same_day_deciles"][0]["lead"]))
csv.writer(open(f"{H}/leader_numbers.csv", "w", newline="")).writerows([k, v, "leader_test.json"] for k, v in N.items()); print(N); print("min z", [round(z(r), 1) for r in V])
