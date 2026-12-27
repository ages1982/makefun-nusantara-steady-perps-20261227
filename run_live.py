"""Live paper runner: cash-ballasted crypto perps basket.

Longs seven liquid Hyperliquid perps in two equal tranches, each tranche
0.4% of equity per name (~5.6% total exposure, ~94% cash ballast) because
MPPM(gamma=10) punishes variance hard. Hard stop -4% per name on later
runs; flatten mode closes every position before the deadline. Paper only.
"""
import json, os, sys, subprocess

BASE = "https://api.predicted.gg"
CRED = os.environ["PREDICTED_CRED_FILE"]
STATE = os.environ["PREDICTED_STATE_FILE"]
KEY = json.load(open(CRED))["api_key"]

def call(method, path, body=None):
    cfg = 'header = "Authorization: Bearer ' + KEY + '"\nheader = "User-Agent: Mozilla/5.0"\n'
    args = ["curl", "-s", "--http1.1", "--retry", "3", "-w", "\n%{http_code}",
            "-X", method, "-K", "-"]
    if body is not None:
        args += ["-H", "Content-Type: application/json", "--data-binary", json.dumps(body)]
    args.append(BASE + path)
    out = subprocess.run(args, input=cfg, capture_output=True, text=True, timeout=90)
    txt = out.stdout.rstrip("\n"); body_txt, _, code = txt.rpartition("\n")
    try:
        return int(code), json.loads(body_txt or "{}")
    except Exception:
        return int(code or 0), {"raw": body_txt[:500]}

def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"seq": 0, "done": [], "commit8": os.environ.get("RACE_COMMIT8", "")}

def save_state(s):
    fd = os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.write(fd, json.dumps(s, indent=2).encode()); os.close(fd)

def order(state, **kw):
    state["seq"] += 1
    kw["client_order_id"] = f"mf1.{state['commit8']}.{state['seq']}"
    kw.setdefault("time_in_force", "day")
    code, resp = call("POST", "/v1/orders", kw)
    o = resp.get("order", {}) if isinstance(resp, dict) else {}
    print(code, kw["client_order_id"], kw["side"], kw["symbol"],
          "filled", o.get("filled_qty"), "avg", o.get("avg_fill_price") or o.get("filled_avg_price"),
          json.dumps(resp)[:240], flush=True)
    save_state(state)
    return code, resp

def account_positions():
    code, acct = call("GET", "/v1/account")
    code, pos = call("GET", "/v1/positions")
    positions = {p["symbol"]: p for p in pos.get("items", []) if float(p.get("qty", 0)) != 0}
    print("equity", acct.get("equity"), "cash", acct.get("cash"),
          "positions", {k: v.get("qty") for k, v in positions.items()})
    return acct, positions

BASKET = ["BTC-PERP.HYPERLIQUID", "ETH-PERP.HYPERLIQUID", "SOL-PERP.HYPERLIQUID",
          "HYPE-PERP.HYPERLIQUID", "NEAR-PERP.HYPERLIQUID", "XRP-PERP.HYPERLIQUID",
          "ZEC-PERP.HYPERLIQUID"]
TRANCHE_PCT = 0.004
STOP_PCT = -0.04

def main():
    state = load_state()
    if os.environ.get("RACE_COMMIT8"):
        state["commit8"] = os.environ["RACE_COMMIT8"]
    assert len(state["commit8"]) == 8, "RACE_COMMIT8 missing"
    mode = sys.argv[1] if len(sys.argv) > 1 else "auto"
    acct, positions = account_positions()
    equity = float(acct["equity"])
    if mode == "flatten":
        for sym, p in positions.items():
            side = "sell" if float(p["qty"]) > 0 else "buy"
            order(state, symbol=sym, side=side, type="market",
                  qty=str(abs(float(p["qty"]))), asset_class="crypto")
        return
    for tranche in (1, 2):
        tag = f"tranche{tranche}"
        if tag in state["done"]:
            continue
        for sym in BASKET:
            notional = round(equity * TRANCHE_PCT, 2)
            order(state, symbol=sym, side="buy", type="market",
                  notional=f"{notional:.2f}", asset_class="crypto")
        state["done"].append(tag); save_state(state)
    # Hard-stop trims on later runs.
    acct, positions = account_positions()
    for sym, p in list(positions.items()):
        mark = p.get("mark_price")
        avg = p.get("avg_cost") or p.get("avg_entry_price") or p.get("average_entry_price")
        if mark and avg and float(mark) / float(avg) - 1 <= STOP_PCT:
            print("stop", sym)
            order(state, symbol=sym, side="sell", type="market",
                  qty=str(abs(float(p["qty"]))), asset_class="crypto")

if __name__ == "__main__":
    main()
