"""Simulation table of Section 3.5 and the numbers quoted from it, from sim_tests.json and sim_leader.json. Writes table_sims.tex and sim_numbers.csv (read by journal_numbers.py)."""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(f"{H}/sim_tests.json")); e = json.load(open(f"{H}/sim_leader.json")); P = lambda x: f"{100 * x:.1f}"
rows = [("No skill", None), ("Independent, equal risk", "iid"), ("Same-day correlation 0.05", "shock05"), ("Same-day correlation 0.15", "shock15"), ("Same-day correlation 0.40", "shock40"), ("Two risk classes (Theorem~\\ref{thm:bound})", "mix"), ("Lognormal spread of risk", "spread"),
        ("Favourites and longshots", "style"), ("\\quad four times as many positions", "style_many"), ("Small gains, rare large losses", "skew"), ("\\quad half as many positions", "skew_few"), ("\\quad four times as many positions", "skew_many"),
        ("Common market exposure", "factor"), ("Stopping after losses", "quit"), ("Return rises with stake", "gradient"), ("Adding to winners", "grow"), ("Skipping a session after a loss", "session"), ("With skill", None), ("Normal spread of skill, s.d.\\ 5\\%", "talent"), ("One trader in ten, edge 5\\%", "edge5"), ("One trader in ten, edge 15\\%", "edge15")]
b = "".join((f"\\multicolumn{{9}}{{@{{}}l}}{{\\emph{{{n}}}}} \\\\\n" if k is None else f"{n} & " + " & ".join([P(d[k][q]) if k in d else "--" for q in ("share", "h4", "share_student", "rho_rej", "top_rej")] + [P(e[k][q]["up"]) for q in ("cell", "day", "earlier")]) + " \\\\\n") for n, k in rows)
open(f"{H}/table_sims.tex", "w").write(r"""\begin{table}[t]
\centering\footnotesize
\caption{Simulated behaviour of the count and of three tests on later results (percent)}\label{tab:sims}
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{@{}lcccccccc@{}}
\toprule
 & \multicolumn{3}{c}{Count of winners} & \multicolumn{2}{c}{H5} & \multicolumn{3}{c}{Leader test, benchmark} \\
\cmidrule(lr){2-4}\cmidrule(lr){5-6}\cmidrule(l){7-9}
Design & Share & Rule & Student. & Rank & Top & Final & Same & Earlier \\
 & above & met & share & corr. & decile & stake & day & days \\
\midrule
""" + b + r"""\botrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item """ + f"{d['traders']:,} traders, 42 days, {d['permutations']} reshuffles, {d['replications']} replications" + r""". Share above: average share of traders above the 95th percentile of their own reshuffled ROI. Rule met: how often the registered rule for H4 finds skill. Student.\ share: the same share for ROI divided by its own standard error. The last five columns give rejection rates at a nominal 2.5\% for the two registered criteria of H5 and for the leader test of Section~\ref{sec:leader} with three benchmarks, the mean of the same day and decile of final stake, the mean of the same day and the mean of all earlier days. The leader test uses """ + f"{e['replications']:,}" + r""" replications. Traders have 16 to 40 positions before any stopping, half as many or four times as many where stated.
\end{tablenotes}
\end{table}
""")
ns = [k for _, k in rows if k and k not in ("talent", "edge5", "edge15", "grow", "session", "gradient")]; L = [e[k][q]["up"] for k in ns for q in ("day", "earlier")]; se = (.025 * .975 / e["replications"])**.5
N = dict(SimLeadLo=min(L), SimLeadHi=max(L), SimLeadSe=se, SimQuitH=d["quit"]["top_rej"], SimFactorH=d["factor"]["top_rej"], SimStyleRank=d["style"]["rho_rej"], SimSkewFew=d["skew_few"]["share"], SimSkew=d["skew"]["share"], SimSkewMany=d["skew_many"]["share"], SimSkewFewT=d["skew_few"]["share_student"],
         SimStyleT=d["style"]["share_student"], SimTalent=e["talent"]["day"]["up"], SimEdge=e["edge15"]["day"]["up"], SimGrad=e["gradient"]["day"]["up"], SimGradStake=e["gradient"]["cell"]["up"], SimGrow=e["grow"]["cell"]["up"], SimGrowDay=e["grow"]["day"]["up"], SimGrowPrev=e["grow"]["earlier"]["up"], SimSes=e["session"]["day"]["up"], SimSesDown=e["session"]["day"]["down"], SimSesPrev=e["session"]["earlier"]["up"], SimSesPrevDown=e["session"]["earlier"]["down"], SimEdgeCount=d["edge15"]["h4"], SimSpread=d["spread"]["share"], SimShockRule=d["shock15"]["h4"], SimIidRule=d["iid"]["h4"], SimSkewManyT=d["skew_many"]["share_student"])
w = csv.writer(open(f"{H}/sim_numbers.csv", "w", newline="")); [w.writerow([k, P(v) + "\\%", "sim_tests.json"]) for k, v in N.items()]; print(N)
