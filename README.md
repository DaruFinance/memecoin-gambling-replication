# Is Retail Crypto Trading Better Than Gambling? Replication code

Code and aggregated results for the paper *Is Retail Crypto Trading Better Than Gambling? Memecoins, Perpetual Futures
and Prediction Markets Against Casino Odds* by Daniel Gatto (December 2026).

The paper measures what retail traders get back per unit staked on pump.fun memecoins, Hyperliquid perpetual futures and
Polymarket from 8 August to 18 September 2026, compares that return with six casino games, and asks what the share of traders
who beat a reshuffled null can show about skill. Studies 1 and 2 rest on a local registration of 23 September 2026 that no third
party can verify; on memecoins H4 and H5 were registered after H1 and H2 were known (see `registration/README.md`).
Retail memecoin traders get back 0.754 per unit staked, below every game in the set. Only 14.1% of their wallets end the
window ahead. Polymarket retail gets back 0.984, within the range of the games. Hyperliquid retail gets back 0.9999 per unit of
peak notional exposure, which cannot be compared with a casino game because the margin is not observed.

## Contents

```
README.md
LICENSE                 MIT
requirements.txt        packages; requirements-lock.txt has the exact versions this package was checked with
python/                 every script: data pulls, position building, tests, paper numbers and figures
results/aggregates/     JSON results behind the numbers in paper_numbers.csv (no raw data)
results/tables/         paper_numbers.csv: the 315 numbers this code writes for the paper, by name
results/figures/        Figures 1 to 5 as PDF
package_additions/      limits, simulations, memecoin checks including the leader test, two figures
registration/           registrations, hash record and OpenTimestamps proofs (see registration/README.md)
data/                   empty; raw inputs go here (see data/README.md)
```

The repository holds no raw data. `results/aggregates` contains only summary statistics: pooled returns, test outcomes,
counts and binned distributions.

## Requirements

Python 3.10 or newer. DuckDB must be a 1.x release (1.5 or later), because the scripts use calls that DuckDB 2 removed;
`requirements.txt` sets this. `requirements-lock.txt` pins every package to the exact version used to check this package and
installs on Python 3.10 to 3.13. Prefer it for a full run: a few seeded draws order wallets by DuckDB's hash.

The smoke test, `paper_numbers.py` and `paper_figures.py` run on Linux and Windows. The full run needs Linux: `hl_pull.py`
uses `fcntl` and `assemble_x.py` reads `/proc`.

## Smoke test (about a minute)

From the repository root, in PowerShell or any shell:

```
python -m pip install -r requirements-lock.txt
python python/smoke_test.py
```

The smoke test needs no data download. It checks three things and prints PASS or FAIL for each:

1. The casino payout laws (five exact, Sweet Bonanza approximate) are recomputed and match the shipped results.
2. Synthetic position tables with known properties (`python/synthetic_data.py`) go through the paper's registered tests
   (`python/s3_analyze.py`). A memecoin-like table with a planted group of skilled wallets must come out below every
   game with the skilled wallets detected, while the tables without planted skill must show none.
3. Every number in `paper_numbers.csv` is recomputed from `results/aggregates` and compared with `results/tables/paper_numbers.csv`.
   The package's figures are redrawn.

Output goes to a temporary folder, so the repository is left unchanged.

## Small run from raw data (6.4 GB download, no account needed)

The July 2026 replication and the token census can be rebuilt from public files alone, in a few minutes of computing:

```
cd python
python pull_binance.py
hf download Slinky21/Pumpfun_Memecoin_Corpus --repo-type dataset --revision 13bec2bf3089d56d50c35e602616d1b993bb37f5 --include tokens.parquet --include postgard_snapshots.parquet --include "trades/*" --local-dir <data>/hf_pumpfun_v1
python july_replication.py
python pull_corpus.py 1
python sample_bets.py
```

`july_replication.py` rewrites `results/aggregates/s1_replication_july.json`. `sample_bets.py` rebuilds the 5,732,085 bets of
the random-bet study.

## Reproducing the paper from the source data

### What can be rebuilt

The code covers the path from the sources to the aggregates for pump.fun (with a Dune key) and Hyperliquid (with an AWS
account). These results cannot be rebuilt from this repository alone, because their inputs are not included:

- every Polymarket result: there is no script that pulls the Polymarket events (`pm_positions.py` describes the tables it expects);
- the 23 March to 4 May 2026 Polymarket replication, which reads an earlier position table;
- the listed-memecoin arm, which reads price records from the CoinGecko API.

`s3_hl_topdecile_profile.py` and the other Hyperliquid scripts use the vault list that `hl_inputs.py` downloads. That list is
today's, so counts can differ slightly from the paper's.

### Set-up

Set `MEMECOIN_PAPER_DATA` to a folder with enough space or use `data/`. `pull_corpus.py` and `pull_transfers.py` download
236 GB and keep about 60 GB. `hl_pull.py` downloads 38.8 GB from a requester-pays bucket, about $4.42 at the $0.114 per GB the
script assumes, billed to your AWS account.
Scripts that query Dune need `DUNE_API_KEY` (a free Dune account is enough). Run the scripts from `python/`.

### Sources

| Data | Source | Script |
|---|---|---|
| pump.fun trades, 2026 window | Hugging Face dataset `Slinky21/Pumpfun_v2_dataset`, revision `68276cd` | `pull_corpus.py`, `pull_transfers.py` |
| pump.fun trades, July 2026 replication | Hugging Face dataset `Slinky21/Pumpfun_Memecoin_Corpus`, revision `13bec2b` | `hf download Slinky21/Pumpfun_Memecoin_Corpus --repo-type dataset --revision 13bec2bf3089d56d50c35e602616d1b993bb37f5 --local-dir <data>/hf_pumpfun_v1` |
| PumpSwap pool states, second-source rebuild, 2024 windows, SOL prices | Dune decoded Solana tables | `dune_*.py`, `s2_final_pool_state.py`, `sol_price.py` |
| Spot minute prices (SOL, BTC, ETH) | data.binance.vision | `pull_binance.py` |
| Hyperliquid fills and hourly funding | Hyperliquid public S3 archives (requester pays) and stats endpoint | `hl_pull.py`, `hl_inputs.py` |
| Polymarket fills, conversions and resolutions | Polymarket exchange and conditional-token contract events on Polygon, Polymarket public market data | none; the expected tables are described in `pm_positions.py` |

Not included: the CoinGecko price pulls for the listed-memecoin arm (made with free access that CoinGecko gave as a research sponsorship) and the earlier Polymarket position
table used for the 23 March to 4 May 2026 replication. The scripts that read them (`listed_arm_analyze.py` and
`s3_analyze.py` with `pm_feb` and `pm_feb_nopairs`) are included, with their results in `results/aggregates`.

### Order

Each step lists the scripts in the order they run.

1. **Memecoin inputs:** `pull_corpus.py`, `pull_transfers.py`, `pull_binance.py`, `sample_bets.py`, `tsec_parts.py`,
   `tsec_merge.py`, `s2_slot_time.py`, `final_inputs.py`, then the Dune pulls `dune_pool_state_full.py all`,
   `dune_entry_fee_and_peak.py`, `dune_final_inputs.py`, `s2_final_pool_state.py` and `trade_coverage.py`. Then
   `s2_positions.py`, which writes the hourly transaction costs that step 2 needs as well as the positions for step 3.
   `gate_pool_pricing.py` reproduces the registered pool-pricing gate that failed and was replaced (Amendment 1).
2. **Random bets (Study 1):** `casino_games.py`, `price_curve.py`, `assemble_x.py`, `control_btc_eth.py`, `stats_and_ruling.py`,
   `july_replication.py`.
3. **Memecoin retail positions (Study 2):** `s2_funding_sample.py`, `s2_analyze.py`,
   `s2_transfer_sensitivity.py`.
4. **Three venues (Study 3):** `hl_pull.py`, `hl_inputs.py`, `hl_episodes.py`, `pm_positions.py`, then
   `s3_analyze.py` with `meme`, `hl`, `pm`, `pm_noconv` and `meme_bot50`, then `s3_secondary.py`, `s3_explore_cuts.py`,
   `s3_meme_topdecile_profile.py`, `s3_hl_topdecile_profile.py` and `listed_arm_analyze.py`.
5. **Unregistered checks:** `dune_s2_full_pools.py`; `dune_s2_full.py` three times (plain, with `POOLS_EXTRA=1`, with
   `OTHER_VENUES=1`); `s2_dune_full_compare.py`; `s2_dune_allvenues_compare.py`; `s3_wfo_costs.py` with `costs`, `meme`,
   `hl` and `pm`; `s3_class_ci.py`; `pool_split.py`; `retail_shape_stats.py`; `sol_price.py`; `dune_2024.py aug24`; `dune_2024.py nov24`;
   `dune_2024_summary.py`.
6. **Paper outputs:** `paper_numbers.py` and `paper_figures.py`.

`s3_secondary.py`, `s3_explore_cuts.py` and `retail_shape_stats.py` cover several venues. Name the venues you have inputs for
(for example `s3_secondary.py meme hl`); the others keep the values already in `results/aggregates`.

`config.py` holds every path. `s2_analyze.py` leaves a DuckDB file in the temporary folder that `dune_s2_full.py` reads,
so keep it until step 5 is done.

### Where each result comes from

Table and figure numbers below are those of the December 2026 version of the paper.

| Paper item | Aggregate | Producer |
|---|---|---|
| Limits in Section 3 and Table 6 | `package_additions/limits.json`, `theorem_checks.json`, `theorem2_checks.json` | `limits.py`, `check_theorem.py`, `check_theorem2.py` |
| Flows in Table 8, stake deciles, eligibility shares | several of the files below | `package_additions/journal_numbers.py` |
| Table 2 (simulations) | `package_additions/sim_tests.json` | `package_additions/sim_tests.py`, `sim_table.py` |
| Figure 1 (chance of ending ahead) | `package_additions/concentration.json` | `package_additions/fig_concentration.py` |
| Table 4 (casino games) | `casino_games.json` | `casino_games.py` |
| Table 5 (three venues), Figures 2 and 4 | `s3_results_meme.json`, `s3_results_hl.json`, `s3_results_pm.json` | `s3_analyze.py`; figure 2 by `package_additions/fig1_journal.py` |
| Figure 3 (stake deciles) and Appendix D | `s3_explore_cuts.json`, `s3_meme_topdecile_profile.json`, `s3_hl_topdecile_profile.json` | the scripts of the same name |
| Random bets and Figure 5 | `results.json`, `s1_replication_july.json`, `s2_results.json` | `stats_and_ruling.py`, `july_replication.py`, `s2_analyze.py` |
| Table 8 (cash flows) and its intervals | `s3_secondary.json`, `s3_class_ci.json` | `s3_secondary.py`, `s3_class_ci.py` |
| Table 7 (leader test on memecoins) | `package_additions/leader_test.json` | `package_additions/leader_test.py`, from `s2_positions.parquet` |
| Leader test designs in Table 2 that break its conditions | `package_additions/sim_leader.json` | `package_additions/sim_leader.py` |
| Skewed-pool example in Section 3.3 | `package_additions/skewed_null.json` | `package_additions/check_skewed_null.py` |
| Day dependence, measured variance, winners by wallet size (memecoins) | `package_additions/meme_checks.json` | `package_additions/meme_checks.py`, from `s2_positions.parquet` |
| Table 9 and Appendix B (sensitivity) | `s2_results.json`, `s2_dune_full.json`, `s2_dune_allvenues.json`, `s2_transfer_sensitivity.json`, `s3_wfo_costs.json`, `s3_results_meme_bot50.json`, `s3_results_pm_noconv.json`, `s3_results_pm_feb*.json`, `s3_results_listed.json` | the scripts of the same name |
| 2024 windows (Appendix C) | `dune_2024_summary.json`, `retail_shape_stats.json`, `sol_usd_window.json` | `dune_2024_summary.py`, `retail_shape_stats.py`, `sol_price.py` |
| Where the 2026 losses sit, dust, 0.1 SOL wallets | `pool_split.json` | `pool_split.py` |
| Graduations without a recorded event | `census_counts.json` | `final_inputs.py` |

`hl_classes_usd` in `s3_secondary.json` has a row for episodes opened before the window. Its RTP (0.930) is not meaningful:
`hl_episodes.py` does not see the entry price of a position carried into the window, so the closing trades enter its profit
without the opening ones. The paper leaves these episodes out and does not quote the figure.

`paper_numbers.py` turns these files into `results/tables/paper_numbers.csv`. `paper_figures.py` draws the figures not listed above under another script.

## Seeds

20260923 (random bets), 20260924 (memecoin retail study and 2024 windows), 20261010 (three-venue study), 20261021
(unregistered robustness checks and the synthetic smoke-test data).

## License

MIT. See `LICENSE`.
