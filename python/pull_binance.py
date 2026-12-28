"""Download the Binance spot 1-minute klines used for SOL/USD prices (random-bet stakes and the July replication) and for
the BTC and ETH control bets, from Binance's public archive (data.binance.vision).
Writes DATA/binance/<SYMBOL>-1m-<YYYY-MM>.zip for July and August 2026 and the daily files for 1 to 22 September 2026.
Each file is written under a temporary name and renamed once it is complete, so an interrupted run can be repeated.
Run: python3 pull_binance.py"""
import os
import time
import zipfile

import requests

from config import DATA

BASE = "https://data.binance.vision/data/spot"
OUT = f"{DATA}/binance"
FILES = [("SOLUSDT", "monthly", "2026-07")] + [(s, "monthly", "2026-08") for s in ("SOLUSDT", "BTCUSDT", "ETHUSDT")] + \
        [(s, "daily", f"2026-09-{d:02d}") for s in ("SOLUSDT", "BTCUSDT", "ETHUSDT") for d in range(1, 23)]
TIMEOUT = (30, 60)  # seconds to connect, and between two blocks of data
TRIES = 5


def fetch(url, dest):
    for attempt in range(1, TRIES + 1):
        try:
            with requests.get(url, stream=True, timeout=TIMEOUT) as r:
                if 400 <= r.status_code < 500:
                    raise SystemExit(f"{url}: HTTP {r.status_code}")
                r.raise_for_status()
                with open(dest + ".part", "wb") as f:
                    for block in r.iter_content(1 << 20):
                        f.write(block)
            if zipfile.is_zipfile(dest + ".part"):
                os.replace(dest + ".part", dest)
                return
            error = "incomplete zip file"
        except requests.RequestException as e:
            error = e
        print(f"attempt {attempt} of {TRIES} failed for {url}: {error}", flush=True)
        if attempt < TRIES:
            time.sleep(5 * attempt)
    raise SystemExit(f"could not download {url}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for sym, freq, period in FILES:
        name = f"{sym}-1m-{period}.zip"
        if not os.path.exists(f"{OUT}/{name}"):
            fetch(f"{BASE}/{freq}/klines/{sym}/1m/{name}", f"{OUT}/{name}")
    print(f"{len(FILES)} files in {OUT}")
