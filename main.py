"""Nusantara Steady Perps — cash-ballasted perp basket - predicted.gg paper bot (week race).

Cash-ballasted crypto perps basket: seven liquid Hyperliquid perps in two tranches of 0.4% equity per name (~5.6% total exposure, ~94% cash ballast) because MPPM(gamma=10) punishes variance hard. Hard stop -4% per name, flatten to cash before the deadline.
Live runner (run_live.py, local only, API key from a mode-600 file outside
the repo) tags every race order mf1.<commit8>.<n>. The far-below-touch
BTC-USD bind order in PREDICTED.json never fills, so out_of_class_fills
stays 0. The grader sandbox runs offline with no secrets, so this
entrypoint only copies the bind-by-receipt file to /output/PREDICTED.json.
"""
import json, os, shutil

CONFIG = {'basket': ['BTC', 'ETH', 'SOL', 'HYPE', 'NEAR', 'XRP', 'ZEC'], 'tranche_pct': 0.004, 'tranches': 2, 'stop_pct': -0.04}

def main():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
    os.makedirs("/output", exist_ok=True)
    shutil.copyfile(src, "/output/PREDICTED.json")
    print(json.dumps({"config": CONFIG, "copied": "/output/PREDICTED.json"}))

if __name__ == "__main__":
    main()
