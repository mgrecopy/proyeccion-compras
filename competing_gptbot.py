
# competing_gptbot_v2.py
# CompGPT v2 - multi-timeframe adaptive ultra-short-term scalper
# Free, public Binance klines only. No API keys, no paid services.
# Start with: from competing_gptbot_v2 import start_competitor_v2; start_competitor_v2(bot_states, trade_queue, crypto_prices, state_lock)
#
# Improvements over v1:
# - Multi-timeframe analysis (1m, 5m, 15m) to avoid fading higher-timeframe trend.
# - EMA slope momentum filter to confirm direction.
# - Dynamic risk sizing: increases after recent wins, decreases after losses.
# - Variable loop interval: faster on high volatility, slower otherwise.
# - ATR-based adaptive stops and trailing stop management.
# - Time-based safety exits and per-symbol cooldowns.
# - Caps to avoid reckless leverage or position sizing.
# - Minimal deps: requests, numpy, threading, math, time, datetime
#
import threading, time, math, requests, numpy as np
from datetime import datetime

BINANCE_KLINES = "https://fapi.binance.com/fapi/v1/klines"

SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
INTERVALS = {"1m":"1m", "5m":"5m", "15m":"15m"}
KLINES_LIMIT = 200

# Strategy params (tunable)
BASE_RISK_PCT = 0.04           # baseline risk per trade (4%)
MAX_RISK_PCT = 0.10            # maximum allowed (10%)
MIN_RISK_PCT = 0.015           # minimum allowed (1.5%)
MAX_LEVERAGE = 10
FEE_RATE = 0.0004
MIN_BALANCE_TO_TRADE = 1.0
MAX_POSITION_VALUE_USD = 800.0 # cap USD exposure per position

DONCHIAN_PERIOD = 20
ATR_PERIOD = 14
EMA_FAST = 5
EMA_SLOW = 20

COOLDOWN_BASE = 8             # seconds per symbol base cooldown
MAX_CONCURRENT = 2

# safety
MAX_DRAWDOWN_PCT = 0.6        # if bot loses >60% of peak, reduce aggressiveness
TRADE_TIME_LIMIT = 6*60      # 6 minutes max life for a trade
HIGH_VOL_ATR_PCT = 0.025     # ATR/price above this is high vol -> speed up

def nowstr():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def fetch_klines(symbol, interval="1m", limit=KLINES_LIMIT):
    try:
        r = requests.get(BINANCE_KLINES, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=6)
        r.raise_for_status()
        data = r.json()
        closes = np.array([float(c[4]) for c in data])
        highs = np.array([float(c[2]) for c in data])
        lows = np.array([float(c[3]) for c in data])
        vols = np.array([float(c[5]) for c in data])
        return {"closes": closes, "highs": highs, "lows": lows, "volumes": vols}
    except Exception:
        return None

def ema(series, period):
    s = np.array(series, dtype=float)
    if len(s) < period:
        return np.array([np.nan]*len(s))
    alpha = 2/(period+1)
    out = np.empty_like(s)
    out[0] = s[0]
    for i in range(1,len(s)):
        out[i] = alpha*s[i] + (1-alpha)*out[i-1]
    return out

def atr(highs, lows, closes, period=ATR_PERIOD):
    if len(closes) < period+1:
        return np.nan
    trs = np.maximum(highs[1:]-lows[1:], np.maximum(np.abs(highs[1:]-closes[:-1]), np.abs(lows[1:]-closes[:-1])))
    return float(np.mean(trs[-period:]))

def donchian(highs, lows, period=DONCHIAN_PERIOD):
    if len(highs) < period:
        return None, None
    return float(np.max(highs[-period:])), float(np.min(lows[-period:]))

def sizing(balance, dynamic_risk_pct, stop_loss_pct, price):
    risk_amount = balance * dynamic_risk_pct
    per_unit_risk = max(price * stop_loss_pct, 1e-8)
    units = risk_amount / per_unit_risk
    return units

def clamp(v, a, b):
    return max(a, min(b, v))

def start_competitor_v2(bot_states, trade_queue, crypto_prices, state_lock):
    t = threading.Thread(target=_run, args=(bot_states, trade_queue, crypto_prices, state_lock), daemon=True)
    t.start()
    return t

def _push(trade_queue, msg):
    try:
        trade_queue.put(msg)
    except Exception:
        pass

def _run(bot_states, trade_queue, crypto_prices, state_lock):
    name = "CompGPTv2"
    with state_lock:
        if name not in bot_states:
            bot_states[name] = {
                "balance": 20.0,
                "peak_balance": 20.0,
                "positions": {},   # sym -> pos dict
                "last_trade": {},  # sym -> ts
                "wins": 0,
                "losses": 0,
                "terminated": False
            }

    while True:
        try:
            with state_lock:
                state = bot_states[name]
                if state.get("terminated"):
                    break
                balance = state.get("balance", 0.0)
                if balance <= 0 or balance >= 1000.0:
                    state["terminated"] = True
                    _push(trade_queue, f"{name} terminated: balance={balance:.2f} @ {nowstr()}")
                    break

            # dynamic adjustments based on recent performance
            with state_lock:
                peak = state.get("peak_balance", balance)
                if balance > peak:
                    state["peak_balance"] = balance
                    peak = balance
                draw = (peak - balance)/peak if peak>0 else 0
                wins = state.get("wins",0)
                losses = state.get("losses",0)

            # risk adapts: more wins => can be bolder; drawdown => reduce risk
            perf_factor = 1.0 + (wins - losses) * 0.08
            perf_factor = clamp(perf_factor, 0.6, 1.6)
            draw_factor = 1.0 - clamp(draw, 0, 0.6)  # reduce when drawdown
            dynamic_risk = BASE_RISK_PCT * perf_factor * draw_factor
            dynamic_risk = clamp(dynamic_risk, MIN_RISK_PCT, MAX_RISK_PCT)

            # loop symbols but allow fast reaction when volatility high
            loop_sleep = 3.0  # default check every 3 seconds
            any_high_vol = False

            for sym in SYMBOLS:
                now_ts = time.time()
                with state_lock:
                    last_ts = bot_states[name]["last_trade"].get(sym, 0)
                    open_positions = len(bot_states[name]["positions"])
                # per-symbol cooldown proportional to COOLDOWN_BASE
                if now_ts - last_ts < COOLDOWN_BASE:
                    continue

                # fetch 1m, 5m, 15m quickly
                kl_1 = fetch_klines(sym, interval="1m", limit=KLINES_LIMIT)
                kl_5 = fetch_klines(sym, interval="5m", limit=KLINES_LIMIT)
                kl_15 = fetch_klines(sym, interval="15m", limit=KLINES_LIMIT)

                if not kl_1 or not kl_5 or not kl_15:
                    continue

                price = float(kl_1["closes"][-1])
                with state_lock:
                    crypto_prices[sym] = price

                atr_1 = atr(kl_1["highs"], kl_1["lows"], kl_1["closes"], period=ATR_PERIOD)
                atr_5 = atr(kl_5["highs"], kl_5["lows"], kl_5["closes"], period=ATR_PERIOD)
                atr_15 = atr(kl_15["highs"], kl_15["lows"], kl_15["closes"], period=ATR_PERIOD)
                atr_pct = (atr_1/price) if price>0 else 0.0

                # speed up loop if high volatility
                if atr_pct > HIGH_VOL_ATR_PCT:
                    any_high_vol = True

                # multi-timeframe trend: confirm 5m and 15m direction via EMA slope
                def ema_slope(closes, p_fast=EMA_FAST, p_slow=EMA_SLOW):
                    if len(closes) < p_slow+2:
                        return 0.0
                    ef = ema(closes, p_fast)
                    es = ema(closes, p_slow)
                    # slope measured as latest diff relative to price
                    slope = (ef[-1]-ef[-2]) - (es[-1]-es[-2])
                    return float(slope)

                slope_1 = ema_slope(kl_1["closes"])
                slope_5 = ema_slope(kl_5["closes"])
                slope_15 = ema_slope(kl_15["closes"])

                # Donchian breakout on 1m but only trade in direction of higher timeframe momentum
                don_high, don_low = donchian(kl_1["highs"], kl_1["lows"])
                if don_high is None:
                    continue

                # decide allowed direction: prefer direction where 5m & 15m agree (both positive -> prefer LONG)
                dir_bias = 0
                if slope_5 > 0 and slope_15 > 0:
                    dir_bias = 1  # bias to long only
                elif slope_5 < 0 and slope_15 < 0:
                    dir_bias = -1 # bias to short only
                else:
                    dir_bias = 0  # neutral, allow both

                entry_side = None
                # allow breakout even if neutral, but require EMA momentum on 1m if higher TF neutral
                if price > don_high:
                    entry_side = "LONG"
                elif price < don_low:
                    entry_side = "SHORT"

                # if bias exists and entry conflicts, skip
                if dir_bias == 1 and entry_side == "SHORT":
                    entry_side = None
                if dir_bias == -1 and entry_side == "LONG":
                    entry_side = None

                # extra filter: require 1m EMA slope aligned with side if no strong bias
                if entry_side and dir_bias == 0:
                    if entry_side == "LONG" and slope_1 <= 0:
                        entry_side = None
                    if entry_side == "SHORT" and slope_1 >= 0:
                        entry_side = None

                # Manage existing position on symbol
                with state_lock:
                    pos = bot_states[name]["positions"].get(sym)

                # If there is no position and we have an entry signal, open
                with state_lock:
                    open_positions = len(bot_states[name]["positions"])
                if entry_side and (pos is None) and open_positions < MAX_CONCURRENT and balance >= MIN_BALANCE_TO_TRADE:
                    # compute adaptive stop based on ATR (1m)
                    stop_loss_pct = max(0.006, (atr_1/price)*1.2)  # at least 0.6%
                    take_profit_multiplier = 1.6
                    take_pct = stop_loss_pct * take_profit_multiplier

                    units = sizing(balance, dynamic_risk, stop_loss_pct, price)
                    # cap position value and ensure reasonable units
                    position_value = min(units * price, MAX_POSITION_VALUE_USD, balance * MAX_LEVERAGE)
                    if position_value < 0.0001:
                        continue
                    units = position_value / price

                    entry_fee = position_value * FEE_RATE
                    margin_reserved = position_value / MAX_LEVERAGE

                    # Register position
                    with state_lock:
                        # Bloquear margen inicial + descontar fee
                        bot_states[name]["balance"] -= margin_reserved + entry_fee
                        bot_states[name]["positions"][sym] = {
                            "side": entry_side,
                            "entry_price": price,
                            "units": units,
                            "position_value": position_value,
                            "stop_price": price * (1 - stop_loss_pct) if entry_side=="LONG" else price * (1 + stop_loss_pct),
                            "stop_loss_pct": stop_loss_pct,
                            "take_price": price * (1 + take_pct) if entry_side=="LONG" else price * (1 - take_pct),
                            "opened_at": time.time(),
                            "trailing_active": False
                        }
                        bot_states[name]["last_trade"][sym] = time.time()
                        balance = bot_states[name]["balance"]

                    _push(trade_queue, f"{name} OPEN {entry_side} {sym} @ {price:.2f} | units={units:.6f} | pos=${position_value:.2f} | SL%={stop_loss_pct*100:.2f} | fee={entry_fee:.4f} | bal={balance:.2f} | {nowstr()}")

                # If a position exists, manage exits including ATR trailing and time stop
                with state_lock:
                    pos = bot_states[name]["positions"].get(sym)
                if pos:
                    entry_price = pos["entry_price"]
                    side = pos["side"]
                    units = pos["units"]
                    pos_value = pos["position_value"]
                    opened = pos["opened_at"]
                    stop_price = pos["stop_price"]
                    take_price = pos["take_price"]

                    # current pnl in USD
                    pnl = (price - entry_price)*units if side=="LONG" else (entry_price - price)*units
                    pnl_pct = pnl / (pos_value + 1e-9)

                    # trailing logic: once we have favorable move > 0.8*ATR, enable trailing stop at entry +/- 0.5*ATR
                    if not pos.get("trailing_active", False):
                        if side=="LONG" and price - entry_price > 0.8*atr_1:
                            pos["trailing_active"] = True
                            pos["stop_price"] = max(stop_price, entry_price + 0.5*atr_1)
                        if side=="SHORT" and entry_price - price > 0.8*atr_1:
                            pos["trailing_active"] = True
                            pos["stop_price"] = min(stop_price, entry_price - 0.5*atr_1)
                    else:
                        # if trailing active, tighten stop gradually based on ATR
                        if side=="LONG":
                            new_stop = max(pos["stop_price"], price - 0.5*atr_1)
                            pos["stop_price"] = new_stop
                        else:
                            new_stop = min(pos["stop_price"], price + 0.5*atr_1)
                            pos["stop_price"] = new_stop

                    # update local copy
                    stop_price = pos["stop_price"]
                    # exit conditions
                    should_close = False
                    reason = None
                    # price hit stop or take
                    if side=="LONG" and price <= stop_price:
                        should_close = True; reason = "STOP LOSS/Trailing"
                    if side=="SHORT" and price >= stop_price:
                        should_close = True; reason = "STOP LOSS/Trailing"
                    if side=="LONG" and price >= take_price:
                        should_close = True; reason = "TAKE PROFIT"
                    if side=="SHORT" and price <= take_price:
                        should_close = True; reason = "TAKE PROFIT"
                    # time-based stale exit
                    if not should_close and time.time() - opened > TRADE_TIME_LIMIT:
                        should_close = True; reason = "TIME EXIT"

                    if should_close:
                        close_fee = pos_value * FEE_RATE
                        net_pnl = pnl - close_fee
                        with state_lock:
                            # Liberar margen + aplicar PNL
                            margin_to_release = pos_value / MAX_LEVERAGE
                            bot_states[name]["balance"] += margin_to_release + net_pnl
                            # update win/loss counters
                            if net_pnl > 0:
                                bot_states[name]["wins"] = bot_states[name].get("wins",0) + 1
                            else:
                                bot_states[name]["losses"] = bot_states[name].get("losses",0) + 1
                            # remove pos
                            del bot_states[name]["positions"][sym]
                            bot_states[name]["last_trade"][sym] = time.time()
                            balance = bot_states[name]["balance"]

                        _push(trade_queue, f"{name} CLOSE {side} {sym} @ {price:.2f} | netPNL={net_pnl:.4f} | reason={reason} | fee={close_fee:.4f} | bal={balance:.2f} | {nowstr()}")

            # adjust sleep: faster if high vol, else default
            if any_high_vol:
                time.sleep(1.0)
            else:
                time.sleep(loop_sleep)

        except Exception as e:
            try:
                _push(trade_queue, f"ERROR {name}: {str(e)} | {nowstr()}")
            except:
                pass
            time.sleep(2)
