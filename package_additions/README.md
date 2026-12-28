# Limits, simulations and unregistered memecoin checks

Run the commands from this folder. Each script writes its results next to itself.

## No data needed

```
python limits.py ../results/aggregates
python check_theorem.py
python check_theorem2.py
python check_skewed_null.py
python fig_concentration.py ../python fig_concentration.pdf
python fig1_journal.py ../results/aggregates fig1_rtp.pdf
python sim_tests.py 300 4
python sim_leader.py 2000 4
```

The last number is the count of processes. `sim_tests.py` is the slow one, at about a minute and a half per design.

## From the table of positions

`s2_positions.parquet` is built from the full corpus by `python/s2_positions.py` and is too large for the repository. `<tmp>` is a
folder for temporary files.

```
python leader_test.py <s2_positions.parquet> <tmp>
python meme_checks.py <s2_positions.parquet> ../python <tmp>
```

## Tables and numbers

```
python leader_table.py
python sim_table.py
python journal_numbers.py
```

These read the JSON files in this folder and in `results/aggregates`, and write the two LaTeX tables and `journal_numbers.csv`.
