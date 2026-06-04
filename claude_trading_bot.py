# import time
# import threading
# import requests
# import numpy as np
# import pandas as pd
# from datetime import datetime, timedelta
# from textblob import TextBlob
# import re
# from collections import deque
# import json

# # ClaudeBot Configuration
# class ClaudeBotConfig:
#     """Advanced configuration for ClaudeBot"""
#     def __init__(self):
#         self.name = "ClaudeBot"
#         self.initial_balance = 20.0
#         self.leverage = 20
#         self.base_risk_per_trade = 0.08  # More aggressive than others
#         self.dynamic_risk = True
#         self.stop_loss_pct = 0.015  # Tighter stop loss
#         self.take_profit_pct = 0.06  # Higher take profit
#         self.fee = 0.0004
#         self.symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']
#         self.analysis_interval = 30  # Faster analysis (30s vs 60s)
        
#         # Advanced features
#         self.use_multi_timeframe = True
#         self.use_sentiment = True
#         self.use_volume_analysis = True
#         self.use_momentum_score = True
#         self.confidence_threshold = 60  # Minimum confidence to trade

# class ClaudeBot:
#     """
#     ClaudeBot - The most advanced trading bot in the competition
#     Combines multiple strategies, sentiment analysis, and adaptive risk management
#     """
    
#     def __init__(self, bot_states, trade_queue, crypto_prices, state_lock):
#         self.config = ClaudeBotConfig()
#         self.bot_states = bot_states
#         self.trade_queue = trade_queue
#         self.crypto_prices = crypto_prices
#         self.state_lock = state_lock
        
#         # Initialize bot state
#         with self.state_lock:
#             self.bot_states[self.config.name] = {
#                 "balance": self.config.initial_balance,
#                 "in_position": False,
#                 "entry_price": 0,
#                 "position_side": '',
#                 "position_value": 0,
#                 "initial_margin": 0,
#                 "terminated": False,
#                 "current_symbol": None,
#                 "trades_count": 0,
#                 "winning_trades": 0,
#                 "total_pnl": 0
#             }
        
#         # Performance tracking
#         self.price_history = {symbol: deque(maxlen=500) for symbol in self.config.symbols}
#         self.sentiment_cache = {symbol: {"score": 0, "timestamp": 0} for symbol in self.config.symbols}
#         self.last_analysis = {symbol: 0 for symbol in self.config.symbols}
        
#     def get_multi_timeframe_data(self, symbol):
#         """Fetch data from multiple timeframes for better analysis"""
#         timeframes = {
#             '1m': 100,   # Short term
#             '5m': 50,    # Medium term
#             '15m': 30    # Longer term trend
#         }
        
#         data = {}
#         for interval, limit in timeframes.items():
#             url = f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={limit}"
#             try:
#                 response = requests.get(url, timeout=5)
#                 if response.status_code == 200:
#                     klines = response.json()
#                     data[interval] = {
#                         'closes': [float(k[4]) for k in klines],
#                         'volumes': [float(k[5]) for k in klines],
#                         'highs': [float(k[2]) for k in klines],
#                         'lows': [float(k[3]) for k in klines]
#                     }
#             except Exception as e:
#                 print(f"Error fetching {interval} data for {symbol}: {e}")
        
#         return data
    
#     def get_crypto_sentiment(self, symbol):
#         """
#         Get sentiment analysis from crypto news and social media
#         Uses cached results to avoid rate limiting
#         """
#         current_time = time.time()
#         cache_duration = 300  # 5 minutes cache
        
#         # Check cache
#         if current_time - self.sentiment_cache[symbol]["timestamp"] < cache_duration:
#             return self.sentiment_cache[symbol]["score"]
        
#         try:
#             # Extract base currency (BTC, ETH, BNB)
#             base = symbol.replace('USDT', '')
            
#             # Multiple sentiment sources
#             sentiment_scores = []
            
#             # Source 1: CryptoPanic API (free tier)
#             try:
#                 url = f"https://cryptopanic.com/api/v1/posts/?auth_token=free&currencies={base}&filter=hot"
#                 response = requests.get(url, timeout=3)
#                 if response.status_code == 200:
#                     data = response.json()
#                     if 'results' in data:
#                         for post in data['results'][:5]:
#                             title = post.get('title', '')
#                             blob = TextBlob(title)
#                             sentiment_scores.append(blob.sentiment.polarity)
#             except:
#                 pass
            
#             # Source 2: Analyze recent price action as sentiment proxy
#             if symbol in self.price_history and len(self.price_history[symbol]) > 10:
#                 recent_prices = list(self.price_history[symbol])[-10:]
#                 price_momentum = (recent_prices[-1] - recent_prices[0]) / recent_prices[0]
#                 sentiment_scores.append(np.tanh(price_momentum * 100))  # Normalize
            
#             # Source 3: Volume-based sentiment
#             klines = self.get_klines(symbol, limit=20)
#             if klines:
#                 volumes = [float(k[5]) for k in klines]
#                 avg_volume = np.mean(volumes[:-1])
#                 current_volume = volumes[-1]
#                 volume_sentiment = np.tanh((current_volume - avg_volume) / avg_volume)
#                 sentiment_scores.append(volume_sentiment * 0.5)
            
#             # Aggregate sentiment
#             if sentiment_scores:
#                 final_sentiment = np.mean(sentiment_scores)
#             else:
#                 final_sentiment = 0
            
#             # Cache result
#             self.sentiment_cache[symbol] = {
#                 "score": final_sentiment,
#                 "timestamp": current_time
#             }
            
#             return final_sentiment
            
#         except Exception as e:
#             print(f"Sentiment analysis error for {symbol}: {e}")
#             return 0
    
#     def get_klines(self, symbol, interval='1m', limit=100):
#         """Fetch klines with error handling"""
#         url = f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={limit}"
#         try:
#             response = requests.get(url, timeout=5)
#             if response.status_code == 200:
#                 return response.json()
#         except:
#             pass
#         return None
    
#     def calculate_advanced_indicators(self, data):
#         """Calculate comprehensive technical indicators"""
#         closes = np.array(data['closes'])
#         volumes = np.array(data.get('volumes', []))
        
#         indicators = {}
        
#         # EMAs with multiple periods
#         indicators['ema_9'] = self.calculate_ema(closes, 9)
#         indicators['ema_21'] = self.calculate_ema(closes, 21)
#         indicators['ema_50'] = self.calculate_ema(closes, 50)
        
#         # RSI
#         indicators['rsi'] = self.calculate_rsi(closes)
        
#         # MACD
#         indicators['macd'], indicators['macd_signal'] = self.calculate_macd(closes)
        
#         # Bollinger Bands
#         indicators['bb_upper'], indicators['bb_lower'], indicators['bb_middle'] = self.calculate_bollinger_bands(closes)
        
#         # ATR for volatility
#         indicators['atr'] = self.calculate_atr(closes)
        
#         # Volume analysis
#         if len(volumes) > 0:
#             indicators['volume_sma'] = np.mean(volumes[-20:]) if len(volumes) >= 20 else np.mean(volumes)
#             indicators['current_volume'] = volumes[-1] if len(volumes) > 0 else 0
        
#         # Momentum
#         if len(closes) >= 14:
#             indicators['momentum'] = closes[-1] - closes[-14]
        
#         return indicators
    
#     def calculate_ema(self, prices, period):
#         """Exponential Moving Average"""
#         alpha = 2 / (period + 1)
#         ema = np.zeros_like(prices)
#         ema[0] = prices[0]
#         for i in range(1, len(prices)):
#             ema[i] = alpha * prices[i] + (1 - alpha) * ema[i-1]
#         return ema
    
#     def calculate_rsi(self, prices, period=14):
#         """Relative Strength Index"""
#         deltas = np.diff(prices)
#         gains = np.where(deltas > 0, deltas, 0)
#         losses = np.where(deltas < 0, -deltas, 0)
        
#         avg_gain = np.zeros(len(prices))
#         avg_loss = np.zeros(len(prices))
        
#         if len(gains) >= period:
#             avg_gain[period] = np.mean(gains[:period])
#             avg_loss[period] = np.mean(losses[:period])
            
#             for i in range(period + 1, len(prices)):
#                 avg_gain[i] = (avg_gain[i-1] * (period - 1) + gains[i-1]) / period
#                 avg_loss[i] = (avg_loss[i-1] * (period - 1) + losses[i-1]) / period
        
#         rs = avg_gain / (avg_loss + 1e-10)
#         rsi = 100 - (100 / (1 + rs))
#         return rsi
    
#     def calculate_macd(self, prices, fast=12, slow=26, signal=9):
#         """MACD Indicator"""
#         ema_fast = self.calculate_ema(prices, fast)
#         ema_slow = self.calculate_ema(prices, slow)
#         macd = ema_fast - ema_slow
#         macd_signal = self.calculate_ema(macd, signal)
#         return macd, macd_signal
    
#     def calculate_bollinger_bands(self, prices, period=20, std_dev=2):
#         """Bollinger Bands"""
#         sma = pd.Series(prices).rolling(period).mean().values
#         std = pd.Series(prices).rolling(period).std().values
#         upper = sma + (std * std_dev)
#         lower = sma - (std * std_dev)
#         return upper, lower, sma
    
#     def calculate_atr(self, prices, period=14):
#         """Average True Range"""
#         tr = np.abs(np.diff(prices))
#         atr = pd.Series(tr).rolling(period).mean().iloc[-1]
#         return atr if not np.isnan(atr) else 0
    
#     def calculate_confidence_score(self, symbol, indicators, multi_tf_data, sentiment):
#         """
#         Calculate overall confidence score for trading signal
#         Returns: (signal, confidence_score)
#         """
#         scores = []
#         signals = []
        
#         # Current price analysis
#         current_price = indicators['closes'][-1]
#         ema_9 = indicators['ema_9'][-1]
#         ema_21 = indicators['ema_21'][-1]
#         ema_50 = indicators['ema_50'][-1]
#         rsi = indicators['rsi'][-1]
#         macd = indicators['macd'][-1]
#         macd_signal = indicators['macd_signal'][-1]
#         bb_upper = indicators['bb_upper'][-1]
#         bb_lower = indicators['bb_lower'][-1]
        
#         # 1. EMA Trend Analysis (30 points)
#         if ema_9 > ema_21 > ema_50:
#             scores.append(30)
#             signals.append('LONG')
#         elif ema_9 < ema_21 < ema_50:
#             scores.append(30)
#             signals.append('SHORT')
#         elif ema_9 > ema_21:
#             scores.append(15)
#             signals.append('LONG')
#         elif ema_9 < ema_21:
#             scores.append(15)
#             signals.append('SHORT')
        
#         # 2. RSI Analysis (20 points)
#         if rsi < 30:
#             scores.append(20)
#             signals.append('LONG')
#         elif rsi > 70:
#             scores.append(20)
#             signals.append('SHORT')
#         elif rsi < 40:
#             scores.append(10)
#             signals.append('LONG')
#         elif rsi > 60:
#             scores.append(10)
#             signals.append('SHORT')
        
#         # 3. MACD Analysis (20 points)
#         if macd > macd_signal and macd > 0:
#             scores.append(20)
#             signals.append('LONG')
#         elif macd < macd_signal and macd < 0:
#             scores.append(20)
#             signals.append('SHORT')
        
#         # 4. Bollinger Bands (15 points)
#         if current_price < bb_lower:
#             scores.append(15)
#             signals.append('LONG')
#         elif current_price > bb_upper:
#             scores.append(15)
#             signals.append('SHORT')
        
#         # 5. Sentiment Analysis (15 points)
#         if sentiment > 0.3:
#             scores.append(15)
#             signals.append('LONG')
#         elif sentiment < -0.3:
#             scores.append(15)
#             signals.append('SHORT')
#         elif sentiment > 0.1:
#             scores.append(8)
#             signals.append('LONG')
#         elif sentiment < -0.1:
#             scores.append(8)
#             signals.append('SHORT')
        
#         # Determine consensus signal
#         long_signals = signals.count('LONG')
#         short_signals = signals.count('SHORT')
        
#         if long_signals > short_signals:
#             final_signal = 'LONG'
#             confidence = sum(scores) * (long_signals / len(signals)) if signals else 0
#         elif short_signals > long_signals:
#             final_signal = 'SHORT'
#             confidence = sum(scores) * (short_signals / len(signals)) if signals else 0
#         else:
#             final_signal = None
#             confidence = 0
        
#         return final_signal, confidence
    
#     def analyze_and_trade(self):
#         """Main trading loop with advanced analysis"""
#         print(f"🤖 {self.config.name} initialized and ready to dominate!")
        
#         while True:
#             try:
#                 with self.state_lock:
#                     state = self.bot_states[self.config.name]
                    
#                     # Check termination conditions
#                     if state["terminated"]:
#                         break
                    
#                     balance = state["balance"]
#                     if balance <= 0:
#                         state["terminated"] = True
#                         self.trade_queue.put(f"💀 {self.config.name} terminated: Balance depleted")
#                         print(f"💀 {self.config.name} terminated with balance: ${balance:.2f}")
#                         break
                    
#                     if balance >= 1000.0:
#                         state["terminated"] = True
#                         self.trade_queue.put(f"🏆 {self.config.name} WINNER! Reached ${balance:.2f} in {state['trades_count']} trades!")
#                         print(f"🏆 {self.config.name} WON THE RACE! Final balance: ${balance:.2f}")
#                         break
                
#                 # Manage existing position
#                 if state["in_position"]:
#                     self.manage_position()
#                     time.sleep(5)  # Quick check for positions
#                     continue
                
#                 # Look for new trading opportunities
#                 best_opportunity = self.find_best_opportunity()
                
#                 if best_opportunity:
#                     self.execute_trade(best_opportunity)
                
#                 time.sleep(self.config.analysis_interval)
                
#             except Exception as e:
#                 print(f"❌ {self.config.name} error: {e}")
#                 time.sleep(10)
    
#     def find_best_opportunity(self):
#         """Scan all symbols and find the best trading opportunity"""
#         opportunities = []
        
#         for symbol in self.config.symbols:
#             try:
#                 # Get multi-timeframe data
#                 multi_tf_data = self.get_multi_timeframe_data(symbol)
#                 if not multi_tf_data or '1m' not in multi_tf_data:
#                     continue
                
#                 # Calculate indicators
#                 indicators = self.calculate_advanced_indicators(multi_tf_data['1m'])
#                 indicators['closes'] = multi_tf_data['1m']['closes']
                
#                 # Get sentiment
#                 sentiment = self.get_crypto_sentiment(symbol)
                
#                 # Calculate confidence score
#                 signal, confidence = self.calculate_confidence_score(
#                     symbol, indicators, multi_tf_data, sentiment
#                 )
                
#                 if signal and confidence >= self.config.confidence_threshold:
#                     opportunities.append({
#                         'symbol': symbol,
#                         'signal': signal,
#                         'confidence': confidence,
#                         'current_price': indicators['closes'][-1],
#                         'atr': indicators['atr'],
#                         'sentiment': sentiment
#                     })
#                     print(f"📊 {symbol}: {signal} signal with {confidence:.1f}% confidence (sentiment: {sentiment:.2f})")
            
#             except Exception as e:
#                 print(f"Error analyzing {symbol}: {e}")
        
#         # Return best opportunity
#         if opportunities:
#             return max(opportunities, key=lambda x: x['confidence'])
        
#         return None
    
#     def execute_trade(self, opportunity):
#         """Execute a trade based on the opportunity"""
#         with self.state_lock:
#             state = self.bot_states[self.config.name]
            
#             symbol = opportunity['symbol']
#             signal = opportunity['signal']
#             current_price = opportunity['current_price']
#             confidence = opportunity['confidence']
            
#             # Dynamic risk based on confidence
#             risk_multiplier = 1 + ((confidence - self.config.confidence_threshold) / 100)
#             risk_per_trade = self.config.base_risk_per_trade * risk_multiplier
#             risk_per_trade = min(risk_per_trade, 0.15)  # Cap at 15%
            
#             # Calculate position
#             max_risk = state["balance"] * risk_per_trade
#             position_value = max_risk * self.config.leverage
#             position_size = position_value / current_price
            
#             # Fees
#             entry_fee = position_value * self.config.fee
            
#             # Update state
#             state["balance"] -= entry_fee
#             state["in_position"] = True
#             state["entry_price"] = current_price
#             state["position_side"] = signal
#             state["position_value"] = position_value
#             state["current_symbol"] = symbol
#             state["initial_margin"] = max_risk
#             state["trades_count"] += 1
            
#             # Adaptive stop loss based on ATR
#             atr = opportunity['atr']
#             atr_multiplier = 1.5
#             state["dynamic_stop_loss"] = atr * atr_multiplier / current_price
#             state["dynamic_take_profit"] = atr * 3 / current_price  # 3x ATR for take profit
            
#             trade_msg = f"⚡ {self.config.name} OPEN {signal} {symbol} @ ${current_price:.2f} | " \
#                        f"Confidence: {confidence:.1f}% | Risk: {risk_per_trade*100:.1f}% | " \
#                        f"Size: {position_size:.6f} | Fee: ${entry_fee:.4f}"
            
#             self.trade_queue.put(trade_msg)
#             if self.trade_queue.full():
#                 self.trade_queue.get()
            
#             print(trade_msg)
    
#     def manage_position(self):
#         """Manage open position with dynamic stop loss and take profit"""
#         with self.state_lock:
#             state = self.bot_states[self.config.name]
            
#             current_symbol = state["current_symbol"]
#             current_price = self.crypto_prices.get(current_symbol, state["entry_price"])
#             entry_price = state["entry_price"]
#             position_side = state["position_side"]
#             position_value = state["position_value"]
#             initial_margin = state["initial_margin"]
            
#             # Calculate PnL
#             if position_side == 'LONG':
#                 pnl_pct = (current_price - entry_price) / entry_price
#             else:
#                 pnl_pct = (entry_price - current_price) / entry_price
            
#             # Use dynamic stops if available
#             stop_loss = state.get("dynamic_stop_loss", self.config.stop_loss_pct)
#             take_profit = state.get("dynamic_take_profit", self.config.take_profit_pct)
            
#             # Trailing stop: if profit > 3%, move stop loss to breakeven
#             if pnl_pct > 0.03:
#                 stop_loss = -0.005  # Allow 0.5% drawback from entry
            
#             should_close = False
#             close_reason = ""
            
#             # Check exit conditions
#             if pnl_pct <= -stop_loss:
#                 should_close = True
#                 close_reason = "STOP LOSS"
#             elif pnl_pct >= take_profit:
#                 should_close = True
#                 close_reason = "TAKE PROFIT"
            
#             # Liquidation check
#             liquidation_threshold = 1.0 / self.config.leverage
#             if abs(pnl_pct) >= liquidation_threshold * 0.9:  # Close before liquidation
#                 should_close = True
#                 close_reason = "NEAR LIQUIDATION"
            
#             if should_close:
#                 # Close position
#                 close_fee = position_value * self.config.fee
#                 gross_pnl = pnl_pct * position_value
#                 net_pnl = gross_pnl - close_fee
                
#                 state["balance"] += net_pnl + initial_margin
#                 state["total_pnl"] += net_pnl
                
#                 if net_pnl > 0:
#                     state["winning_trades"] += 1
                
#                 win_rate = (state["winning_trades"] / state["trades_count"] * 100) if state["trades_count"] > 0 else 0
                
#                 trade_msg = f"🎯 {self.config.name} CLOSE {position_side} {current_symbol} @ ${current_price:.2f} | " \
#                            f"{close_reason} | PNL: ${net_pnl:.2f} ({pnl_pct*100:.2f}%) | " \
#                            f"Balance: ${state['balance']:.2f} | WR: {win_rate:.1f}%"
                
#                 self.trade_queue.put(trade_msg)
#                 if self.trade_queue.full():
#                     self.trade_queue.get()
                
#                 print(trade_msg)
                
#                 # Reset position
#                 state["in_position"] = False
#                 state["current_symbol"] = None
#                 state["initial_margin"] = 0

# def start_claude_bot(bot_states, trade_queue, crypto_prices, state_lock):
#     """Initialize and start ClaudeBot"""
#     claude_bot = ClaudeBot(bot_states, trade_queue, crypto_prices, state_lock)
#     claude_bot.analyze_and_trade()

# To integrate into main app, add this to start_bots() function:
# t = threading.Thread(target=start_claude_bot, args=(bot_states, trade_queue, crypto_prices, state_lock))
# t.daemon = True
# t.start()
# threads.append(t)

import time
import threading
import requests
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from textblob import TextBlob
import re
from collections import deque
import json

# ClaudeBot Configuration
class ClaudeBotConfig:
    """Advanced configuration for ClaudeBot"""
    def __init__(self):
        self.name = "ClaudeBot"
        self.initial_balance = 20.0
        self.leverage = 20
        self.base_risk_per_trade = 0.08  # More aggressive than others
        self.dynamic_risk = True
        self.stop_loss_pct = 0.015  # Tighter stop loss
        self.take_profit_pct = 0.06  # Higher take profit
        self.fee = 0.0004
        self.symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']
        self.analysis_interval = 30  # Faster analysis (30s vs 60s)
        
        # Advanced features
        self.use_multi_timeframe = True
        self.use_sentiment = True
        self.use_volume_analysis = True
        self.use_momentum_score = True
        self.use_whale_detection = True  # NEW: Whale position tracking
        self.confidence_threshold = 60  # Minimum confidence to trade
        
        # Whale detection thresholds
        self.whale_threshold = 100_000_000  # $100M USD position
        self.whale_oi_change_threshold = 0.05  # 5% OI change is significant

class ClaudeBot:
    """
    ClaudeBot - The most advanced trading bot in the competition
    Now with WHALE DETECTION to predict major market moves!
    """
    
    def __init__(self, bot_states, trade_queue, crypto_prices, state_lock):
        self.config = ClaudeBotConfig()
        self.bot_states = bot_states
        self.trade_queue = trade_queue
        self.crypto_prices = crypto_prices
        self.state_lock = state_lock
        
        # Initialize bot state
        with self.state_lock:
            self.bot_states[self.config.name] = {
                "balance": self.config.initial_balance,
                "in_position": False,
                "entry_price": 0,
                "position_side": '',
                "position_value": 0,
                "initial_margin": 0,
                "terminated": False,
                "current_symbol": None,
                "trades_count": 0,
                "winning_trades": 0,
                "total_pnl": 0
            }
        
        # Performance tracking
        self.price_history = {symbol: deque(maxlen=500) for symbol in self.config.symbols}
        self.sentiment_cache = {symbol: {"score": 0, "timestamp": 0} for symbol in self.config.symbols}
        self.last_analysis = {symbol: 0 for symbol in self.config.symbols}
        
        # Whale tracking
        self.oi_history = {symbol: deque(maxlen=100) for symbol in self.config.symbols}
        self.whale_alerts = {symbol: [] for symbol in self.config.symbols}
        self.last_whale_check = 0
        
    def get_open_interest_data(self, symbol):
        """
        Fetch Open Interest data from Binance Futures
        Large OI changes indicate whale positions
        """
        try:
            # Get current Open Interest
            url = f"https://fapi.binance.com/fapi/v1/openInterest?symbol={symbol}"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                oi = float(data['openInterest'])
                # openInterestValue is not always in the response, use mark price to estimate
                oi_value = float(data.get('openInterestValue', 0))  # In USDT
                
                # If openInterestValue not available, fetch mark price and calculate
                if oi_value == 0:
                    try:
                        price_url = f"https://fapi.binance.com/fapi/v1/ticker/price?symbol={symbol}"
                        price_response = requests.get(price_url, timeout=5)
                        if price_response.status_code == 200:
                            price_data = price_response.json()
                            mark_price = float(price_data['price'])
                            oi_value = oi * mark_price
                    except:
                        oi_value = 0
                
                # Store in history
                self.oi_history[symbol].append({
                    'timestamp': time.time(),
                    'oi': oi,
                    'oi_value': oi_value
                })
                
                return oi, oi_value
        except Exception as e:
            print(f"Error fetching OI for {symbol}: {e}")
        
        return None, None
    
    def get_large_trades(self, symbol):
        """
        Fetch recent large trades (whale activity)
        Binance Futures API provides aggregate trades
        """
        try:
            url = f"https://fapi.binance.com/fapi/v1/aggTrades?symbol={symbol}&limit=500"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                trades = response.json()
                large_trades = []
                
                for trade in trades:
                    price = float(trade['p'])
                    quantity = float(trade['q'])
                    value = price * quantity
                    
                    # Detect trades over $1M (potential whale activity)
                    if value >= 1_000_000:
                        large_trades.append({
                            'price': price,
                            'quantity': quantity,
                            'value': value,
                            'is_buyer_maker': trade['m'],  # True if sell, False if buy
                            'timestamp': trade['T']
                        })
                
                return large_trades
        except Exception as e:
            print(f"Error fetching large trades for {symbol}: {e}")
        
        return []
    
    def get_liquidation_data(self, symbol):
        """
        Estimate liquidation levels based on funding rate and OI
        High liquidations can trigger cascading moves
        """
        try:
            # Get funding rate
            url = f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={symbol}&limit=1"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if data:
                    funding_rate = float(data[0]['fundingRate'])
                    
                    # Extreme funding rates indicate overleveraged positions
                    # Positive = longs pay shorts (too many longs)
                    # Negative = shorts pay longs (too many shorts)
                    
                    return funding_rate
        except Exception as e:
            print(f"Error fetching funding rate for {symbol}: {e}")
        
        return 0
    
    def detect_whale_activity(self, symbol):
        """
        Advanced whale detection algorithm
        Returns: (whale_signal, confidence_boost)
        """
        try:
            # 1. Check Open Interest changes
            oi, oi_value = self.get_open_interest_data(symbol)
            
            if oi and len(self.oi_history[symbol]) >= 2:
                prev_oi_value = self.oi_history[symbol][-2]['oi_value']
                oi_change_pct = (oi_value - prev_oi_value) / prev_oi_value
                
                # Detect significant OI changes (potential whale entry)
                if abs(oi_change_pct) >= self.config.whale_oi_change_threshold:
                    if oi_change_pct > 0:
                        # OI increased significantly
                        whale_signal = "LONG" if oi_change_pct > 0.10 else "BOTH"
                        confidence_boost = min(abs(oi_change_pct) * 200, 30)  # Up to 30 points
                        
                        print(f"🐋 WHALE ALERT {symbol}: OI increased {oi_change_pct*100:.2f}% (${oi_value/1e6:.1f}M)")
                        
                        return whale_signal, confidence_boost
            
            # 2. Check for large trades
            large_trades = self.get_large_trades(symbol)
            
            if large_trades:
                # Aggregate buy vs sell pressure from whales
                buy_volume = sum(t['value'] for t in large_trades if not t['is_buyer_maker'])
                sell_volume = sum(t['value'] for t in large_trades if t['is_buyer_maker'])
                total_volume = buy_volume + sell_volume
                
                if total_volume > 0:
                    buy_pressure = buy_volume / total_volume
                    
                    # Detect whale accumulation or distribution
                    if buy_pressure > 0.7:  # 70% buying
                        print(f"🐋 WHALE BUYING {symbol}: ${buy_volume/1e6:.1f}M in large orders")
                        return "LONG", 25
                    elif buy_pressure < 0.3:  # 70% selling
                        print(f"🐋 WHALE SELLING {symbol}: ${sell_volume/1e6:.1f}M in large orders")
                        return "SHORT", 25
            
            # 3. Check funding rate for liquidation cascade potential
            funding_rate = self.get_liquidation_data(symbol)
            
            if abs(funding_rate) > 0.001:  # 0.1% funding rate
                if funding_rate > 0.002:  # Very positive = too many longs
                    print(f"⚠️ {symbol}: High funding rate {funding_rate*100:.3f}% - LONG squeeze risk")
                    return "SHORT", 20  # Bet against overleveraged longs
                elif funding_rate < -0.002:  # Very negative = too many shorts
                    print(f"⚠️ {symbol}: Negative funding {funding_rate*100:.3f}% - SHORT squeeze risk")
                    return "LONG", 20  # Bet on short squeeze
            
        except Exception as e:
            print(f"Error in whale detection for {symbol}: {e}")
        
        return None, 0
    
    def get_long_short_ratio(self, symbol):
        """
        Get the long/short ratio from top traders
        Extreme ratios can indicate market positioning
        """
        try:
            url = f"https://fapi.binance.com/futures/data/globalLongShortAccountRatio?symbol={symbol}&period=5m&limit=1"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if data:
                    ratio = float(data[0]['longShortRatio'])
                    
                    # Extreme ratios are contrarian signals
                    if ratio > 2.5:  # Too many longs
                        print(f"📊 {symbol}: Long/Short ratio {ratio:.2f} - Overcrowded longs")
                        return "SHORT", 15
                    elif ratio < 0.4:  # Too many shorts
                        print(f"📊 {symbol}: Long/Short ratio {ratio:.2f} - Overcrowded shorts")
                        return "LONG", 15
                    
        except Exception as e:
            print(f"Error fetching L/S ratio for {symbol}: {e}")
        
        return None, 0
    
    def get_multi_timeframe_data(self, symbol):
        """Fetch data from multiple timeframes for better analysis"""
        timeframes = {
            '1m': 100,   # Short term
            '5m': 50,    # Medium term
            '15m': 30    # Longer term trend
        }
        
        data = {}
        for interval, limit in timeframes.items():
            url = f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={limit}"
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    klines = response.json()
                    data[interval] = {
                        'closes': [float(k[4]) for k in klines],
                        'volumes': [float(k[5]) for k in klines],
                        'highs': [float(k[2]) for k in klines],
                        'lows': [float(k[3]) for k in klines]
                    }
            except Exception as e:
                print(f"Error fetching {interval} data for {symbol}: {e}")
        
        return data
    
    def get_crypto_sentiment(self, symbol):
        """
        Get sentiment analysis from crypto news and social media
        Uses cached results to avoid rate limiting
        """
        current_time = time.time()
        cache_duration = 300  # 5 minutes cache
        
        # Check cache
        if current_time - self.sentiment_cache[symbol]["timestamp"] < cache_duration:
            return self.sentiment_cache[symbol]["score"]
        
        try:
            # Extract base currency (BTC, ETH, BNB)
            base = symbol.replace('USDT', '')
            
            # Multiple sentiment sources
            sentiment_scores = []
            
            # Source 1: CryptoPanic API (free tier)
            try:
                url = f"https://cryptopanic.com/api/v1/posts/?auth_token=free&currencies={base}&filter=hot"
                response = requests.get(url, timeout=3)
                if response.status_code == 200:
                    data = response.json()
                    if 'results' in data:
                        for post in data['results'][:5]:
                            title = post.get('title', '')
                            blob = TextBlob(title)
                            sentiment_scores.append(blob.sentiment.polarity)
            except:
                pass
            
            # Source 2: Analyze recent price action as sentiment proxy
            if symbol in self.price_history and len(self.price_history[symbol]) > 10:
                recent_prices = list(self.price_history[symbol])[-10:]
                price_momentum = (recent_prices[-1] - recent_prices[0]) / recent_prices[0]
                sentiment_scores.append(np.tanh(price_momentum * 100))  # Normalize
            
            # Source 3: Volume-based sentiment
            klines = self.get_klines(symbol, limit=20)
            if klines:
                volumes = [float(k[5]) for k in klines]
                avg_volume = np.mean(volumes[:-1])
                current_volume = volumes[-1]
                volume_sentiment = np.tanh((current_volume - avg_volume) / avg_volume)
                sentiment_scores.append(volume_sentiment * 0.5)
            
            # Aggregate sentiment
            if sentiment_scores:
                final_sentiment = np.mean(sentiment_scores)
            else:
                final_sentiment = 0
            
            # Cache result
            self.sentiment_cache[symbol] = {
                "score": final_sentiment,
                "timestamp": current_time
            }
            
            return final_sentiment
            
        except Exception as e:
            print(f"Sentiment analysis error for {symbol}: {e}")
            return 0
    
    def get_klines(self, symbol, interval='1m', limit=100):
        """Fetch klines with error handling"""
        url = f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={limit}"
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()
        except:
            pass
        return None
    
    def calculate_advanced_indicators(self, data):
        """Calculate comprehensive technical indicators"""
        closes = np.array(data['closes'])
        volumes = np.array(data.get('volumes', []))
        
        indicators = {}
        
        # EMAs with multiple periods
        indicators['ema_9'] = self.calculate_ema(closes, 9)
        indicators['ema_21'] = self.calculate_ema(closes, 21)
        indicators['ema_50'] = self.calculate_ema(closes, 50)
        
        # RSI
        indicators['rsi'] = self.calculate_rsi(closes)
        
        # MACD
        indicators['macd'], indicators['macd_signal'] = self.calculate_macd(closes)
        
        # Bollinger Bands
        indicators['bb_upper'], indicators['bb_lower'], indicators['bb_middle'] = self.calculate_bollinger_bands(closes)
        
        # ATR for volatility
        indicators['atr'] = self.calculate_atr(closes)
        
        # Volume analysis
        if len(volumes) > 0:
            indicators['volume_sma'] = np.mean(volumes[-20:]) if len(volumes) >= 20 else np.mean(volumes)
            indicators['current_volume'] = volumes[-1] if len(volumes) > 0 else 0
        
        # Momentum
        if len(closes) >= 14:
            indicators['momentum'] = closes[-1] - closes[-14]
        
        return indicators
    
    def calculate_ema(self, prices, period):
        """Exponential Moving Average"""
        alpha = 2 / (period + 1)
        ema = np.zeros_like(prices)
        ema[0] = prices[0]
        for i in range(1, len(prices)):
            ema[i] = alpha * prices[i] + (1 - alpha) * ema[i-1]
        return ema
    
    def calculate_rsi(self, prices, period=14):
        """Relative Strength Index"""
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.zeros(len(prices))
        avg_loss = np.zeros(len(prices))
        
        if len(gains) >= period:
            avg_gain[period] = np.mean(gains[:period])
            avg_loss[period] = np.mean(losses[:period])
            
            for i in range(period + 1, len(prices)):
                avg_gain[i] = (avg_gain[i-1] * (period - 1) + gains[i-1]) / period
                avg_loss[i] = (avg_loss[i-1] * (period - 1) + losses[i-1]) / period
        
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_macd(self, prices, fast=12, slow=26, signal=9):
        """MACD Indicator"""
        ema_fast = self.calculate_ema(prices, fast)
        ema_slow = self.calculate_ema(prices, slow)
        macd = ema_fast - ema_slow
        macd_signal = self.calculate_ema(macd, signal)
        return macd, macd_signal
    
    def calculate_bollinger_bands(self, prices, period=20, std_dev=2):
        """Bollinger Bands"""
        sma = pd.Series(prices).rolling(period).mean().values
        std = pd.Series(prices).rolling(period).std().values
        upper = sma + (std * std_dev)
        lower = sma - (std * std_dev)
        return upper, lower, sma
    
    def calculate_atr(self, prices, period=14):
        """Average True Range"""
        tr = np.abs(np.diff(prices))
        atr = pd.Series(tr).rolling(period).mean().iloc[-1]
        return atr if not np.isnan(atr) else 0
    
    def calculate_confidence_score(self, symbol, indicators, multi_tf_data, sentiment):
        """
        Calculate overall confidence score for trading signal
        NOW WITH WHALE DETECTION BOOST!
        Returns: (signal, confidence_score)
        """
        scores = []
        signals = []
        
        # Current price analysis
        current_price = indicators['closes'][-1]
        ema_9 = indicators['ema_9'][-1]
        ema_21 = indicators['ema_21'][-1]
        ema_50 = indicators['ema_50'][-1]
        rsi = indicators['rsi'][-1]
        macd = indicators['macd'][-1]
        macd_signal = indicators['macd_signal'][-1]
        bb_upper = indicators['bb_upper'][-1]
        bb_lower = indicators['bb_lower'][-1]
        
        # 1. EMA Trend Analysis (30 points)
        if ema_9 > ema_21 > ema_50:
            scores.append(30)
            signals.append('LONG')
        elif ema_9 < ema_21 < ema_50:
            scores.append(30)
            signals.append('SHORT')
        elif ema_9 > ema_21:
            scores.append(15)
            signals.append('LONG')
        elif ema_9 < ema_21:
            scores.append(15)
            signals.append('SHORT')
        
        # 2. RSI Analysis (20 points)
        if rsi < 30:
            scores.append(20)
            signals.append('LONG')
        elif rsi > 70:
            scores.append(20)
            signals.append('SHORT')
        elif rsi < 40:
            scores.append(10)
            signals.append('LONG')
        elif rsi > 60:
            scores.append(10)
            signals.append('SHORT')
        
        # 3. MACD Analysis (20 points)
        if macd > macd_signal and macd > 0:
            scores.append(20)
            signals.append('LONG')
        elif macd < macd_signal and macd < 0:
            scores.append(20)
            signals.append('SHORT')
        
        # 4. Bollinger Bands (15 points)
        if current_price < bb_lower:
            scores.append(15)
            signals.append('LONG')
        elif current_price > bb_upper:
            scores.append(15)
            signals.append('SHORT')
        
        # 5. Sentiment Analysis (15 points)
        if sentiment > 0.3:
            scores.append(15)
            signals.append('LONG')
        elif sentiment < -0.3:
            scores.append(15)
            signals.append('SHORT')
        elif sentiment > 0.1:
            scores.append(8)
            signals.append('LONG')
        elif sentiment < -0.1:
            scores.append(8)
            signals.append('SHORT')
        
        # 6. WHALE DETECTION (Up to 30 points!) 🐋
        if self.config.use_whale_detection:
            whale_signal, whale_boost = self.detect_whale_activity(symbol)
            
            if whale_signal and whale_boost > 0:
                scores.append(whale_boost)
                if whale_signal != "BOTH":
                    signals.append(whale_signal)
                else:
                    # If unclear, add to both
                    signals.append('LONG')
                    signals.append('SHORT')
            
            # Also check long/short ratio
            ls_signal, ls_boost = self.get_long_short_ratio(symbol)
            if ls_signal and ls_boost > 0:
                scores.append(ls_boost)
                signals.append(ls_signal)
        
        # Determine consensus signal
        long_signals = signals.count('LONG')
        short_signals = signals.count('SHORT')
        
        if long_signals > short_signals:
            final_signal = 'LONG'
            confidence = sum(scores) * (long_signals / len(signals)) if signals else 0
        elif short_signals > long_signals:
            final_signal = 'SHORT'
            confidence = sum(scores) * (short_signals / len(signals)) if signals else 0
        else:
            final_signal = None
            confidence = 0
        
        return final_signal, confidence
    
    def analyze_and_trade(self):
        """Main trading loop with advanced analysis"""
        print(f"🤖 {self.config.name} initialized with WHALE DETECTION!")
        print(f"🐋 Tracking positions > ${self.config.whale_threshold/1e6:.0f}M USD")
        
        while True:
            try:
                with self.state_lock:
                    state = self.bot_states[self.config.name]
                    
                    # Check termination conditions
                    if state["terminated"]:
                        break
                    
                    balance = state["balance"]
                    if balance <= 0:
                        state["terminated"] = True
                        self.trade_queue.put(f"💀 {self.config.name} terminated: Balance depleted")
                        print(f"💀 {self.config.name} terminated with balance: ${balance:.2f}")
                        break
                    
                    if balance >= 1000.0:
                        state["terminated"] = True
                        self.trade_queue.put(f"🏆 {self.config.name} WINNER! Reached ${balance:.2f} in {state['trades_count']} trades!")
                        print(f"🏆 {self.config.name} WON THE RACE! Final balance: ${balance:.2f}")
                        break
                
                # Manage existing position
                if state["in_position"]:
                    self.manage_position()
                    time.sleep(5)  # Quick check for positions
                    continue
                
                # Look for new trading opportunities
                best_opportunity = self.find_best_opportunity()
                
                if best_opportunity:
                    self.execute_trade(best_opportunity)
                
                time.sleep(self.config.analysis_interval)
                
            except Exception as e:
                print(f"❌ {self.config.name} error: {e}")
                time.sleep(10)
    
    def find_best_opportunity(self):
        """Scan all symbols and find the best trading opportunity"""
        opportunities = []
        
        for symbol in self.config.symbols:
            try:
                # Get multi-timeframe data
                multi_tf_data = self.get_multi_timeframe_data(symbol)
                if not multi_tf_data or '1m' not in multi_tf_data:
                    continue
                
                # Calculate indicators
                indicators = self.calculate_advanced_indicators(multi_tf_data['1m'])
                indicators['closes'] = multi_tf_data['1m']['closes']
                
                # Get sentiment
                sentiment = self.get_crypto_sentiment(symbol)
                
                # Calculate confidence score (includes whale detection)
                signal, confidence = self.calculate_confidence_score(
                    symbol, indicators, multi_tf_data, sentiment
                )
                
                if signal and confidence >= self.config.confidence_threshold:
                    opportunities.append({
                        'symbol': symbol,
                        'signal': signal,
                        'confidence': confidence,
                        'current_price': indicators['closes'][-1],
                        'atr': indicators['atr'],
                        'sentiment': sentiment
                    })
                    print(f"📊 {symbol}: {signal} signal with {confidence:.1f}% confidence (sentiment: {sentiment:.2f})")
            
            except Exception as e:
                print(f"Error analyzing {symbol}: {e}")
        
        # Return best opportunity
        if opportunities:
            return max(opportunities, key=lambda x: x['confidence'])
        
        return None
    
    def execute_trade(self, opportunity):
        """Execute a trade based on the opportunity"""
        with self.state_lock:
            state = self.bot_states[self.config.name]
            
            symbol = opportunity['symbol']
            signal = opportunity['signal']
            current_price = opportunity['current_price']
            confidence = opportunity['confidence']
            
            # Dynamic risk based on confidence
            risk_multiplier = 1 + ((confidence - self.config.confidence_threshold) / 100)
            risk_per_trade = self.config.base_risk_per_trade * risk_multiplier
            risk_per_trade = min(risk_per_trade, 0.15)  # Cap at 15%
            
            # Calculate position
            max_risk = state["balance"] * risk_per_trade
            position_value = max_risk * self.config.leverage
            position_size = position_value / current_price
            
            # Fees
            entry_fee = position_value * self.config.fee
            
            # Update state
            # Al abrir posición:
            state["balance"] -= entry_fee  # ✅ Solo descuenta el fee
            state["in_position"] = True
            state["entry_price"] = current_price
            state["position_side"] = signal
            state["position_value"] = position_value
            state["current_symbol"] = symbol
            state["initial_margin"] = max_risk
            state["trades_count"] += 1
            
            # Adaptive stop loss based on ATR
            atr = opportunity['atr']
            atr_multiplier = 1.5
            state["dynamic_stop_loss"] = atr * atr_multiplier / current_price
            state["dynamic_take_profit"] = atr * 3 / current_price  # 3x ATR for take profit
            
            trade_msg = f"⚡ {self.config.name} OPEN {signal} {symbol} @ ${current_price:.2f} | " \
                       f"Confidence: {confidence:.1f}% | Risk: {risk_per_trade*100:.1f}% | " \
                       f"Size: {position_size:.6f} | Fee: ${entry_fee:.4f}"
            
            self.trade_queue.put(trade_msg)
            if self.trade_queue.full():
                self.trade_queue.get()
            
            print(trade_msg)
    
    def manage_position(self):
        """Manage open position with dynamic stop loss and take profit"""
        with self.state_lock:
            state = self.bot_states[self.config.name]
            
            current_symbol = state["current_symbol"]
            current_price = self.crypto_prices.get(current_symbol, state["entry_price"])
            entry_price = state["entry_price"]
            position_side = state["position_side"]
            position_value = state["position_value"]
            initial_margin = state["initial_margin"]
            
            # Calculate PnL
            if position_side == 'LONG':
                pnl_pct = (current_price - entry_price) / entry_price
            else:
                pnl_pct = (entry_price - current_price) / entry_price
            
            # Use dynamic stops if available
            stop_loss = state.get("dynamic_stop_loss", self.config.stop_loss_pct)
            take_profit = state.get("dynamic_take_profit", self.config.take_profit_pct)
            
            # Trailing stop: if profit > 3%, move stop loss to breakeven
            if pnl_pct > 0.03:
                stop_loss = -0.005  # Allow 0.5% drawback from entry
            
            should_close = False
            close_reason = ""
            
            # Check exit conditions
            if pnl_pct <= -stop_loss:
                should_close = True
                close_reason = "STOP LOSS"
            elif pnl_pct >= take_profit:
                should_close = True
                close_reason = "TAKE PROFIT"
                # Inicializar variables para liquidación parcial si no existen
                if "partial_stops" not in state or not isinstance(state.get("partial_stops"), list):
                    state["partial_stops"] = [False, False, False]  # 50%, 25%, 25%
                    state["remaining_value"] = position_value
                    state["remaining_size"] = position_value / entry_price if entry_price else 0
            
            # Liquidation check
                    pnl_pct = (current_price - entry_price) / entry_price

                    pnl_pct = (entry_price - current_price) / entry_price
                should_close = True
                close_reason = "NEAR LIQUIDATION"
            
            if should_close:
                # Close position
                close_fee = position_value * self.config.fee
                # Liquidación parcial por niveles
                partial_levels = [(-0.015, 0.5, 0), (-0.03, 0.25, 1), (-0.04, 0.25, 2)]
                closed_any = False
                for lvl, pct, idx in partial_levels:
                    if pnl_pct <= lvl and not state["partial_stops"][idx] and state["remaining_value"] > 0:
                        close_value = state["remaining_value"] * pct
                        close_size = state["remaining_size"] * pct
                        close_fee = close_value * self.config.fee
                        gross_pnl = pnl_pct * close_value
                        net_pnl = gross_pnl - close_fee
                        state["balance"] += net_pnl + initial_margin * pct
                        state["total_pnl"] += net_pnl
                        if net_pnl > 0:
                            state["winning_trades"] += 1
                        win_rate = (state["winning_trades"] / state["trades_count"] * 100) if state["trades_count"] > 0 else 0
                        trade_msg = f"🎯 {self.config.name} PARTIAL CLOSE {int(pct*100)}% {position_side} {current_symbol} @ ${current_price:.2f} | STOP LOSS {lvl*100:.2f}% | PNL: ${net_pnl:.2f} ({pnl_pct*100:.2f}%) | Balance: ${state['balance']:.2f} | WR: {win_rate:.1f}%"
                        self.trade_queue.put(trade_msg)
                        if self.trade_queue.full():
                            self.trade_queue.get()
                        print(trade_msg)
                        # Reduce remaining position
                        state["remaining_value"] -= close_value
                        state["remaining_size"] -= close_size
                        state["partial_stops"][idx] = True
                        closed_any = True
                # Si take profit o último stop loss, cerrar todo lo que queda
                should_close = False
                close_reason = ""
                if pnl_pct >= take_profit:
                    should_close = True
                    close_reason = "TAKE PROFIT"
                elif pnl_pct <= partial_levels[-1][0] and not all(state["partial_stops"]):
                    should_close = True
                    close_reason = "FINAL STOP LOSS"
                # Liquidation check
                liquidation_threshold = 1.0 / self.config.leverage
                if abs(pnl_pct) >= liquidation_threshold * 0.9:
                    should_close = True
                    close_reason = "NEAR LIQUIDATION"
                if should_close and state["remaining_value"] > 0:
                    close_value = state["remaining_value"]
                    close_fee = close_value * self.config.fee
                    gross_pnl = pnl_pct * close_value
                    net_pnl = gross_pnl - close_fee
                    state["balance"] += net_pnl + initial_margin * (state["remaining_value"] / position_value)
                    state["total_pnl"] += net_pnl
                    if net_pnl > 0:
                        state["winning_trades"] += 1
                    win_rate = (state["winning_trades"] / state["trades_count"] * 100) if state["trades_count"] > 0 else 0
                    trade_msg = f"🎯 {self.config.name} FINAL CLOSE {position_side} {current_symbol} @ ${current_price:.2f} | {close_reason} | PNL: ${net_pnl:.2f} ({pnl_pct*100:.2f}%) | Balance: ${state['balance']:.2f} | WR: {win_rate:.1f}%"
                    self.trade_queue.put(trade_msg)
                    if self.trade_queue.full():
                        self.trade_queue.get()
                    print(trade_msg)
                    # Reset position
                    state["in_position"] = False
                    state["current_symbol"] = None
                    state["initial_margin"] = 0
                    state["partial_stops"] = [False, False, False]
                    state["remaining_value"] = 0
                    state["remaining_size"] = 0

def start_claude_bot(bot_states, trade_queue, crypto_prices, state_lock):
    """Initialize and start ClaudeBot"""
    claude_bot = ClaudeBot(bot_states, trade_queue, crypto_prices, state_lock)
    claude_bot.analyze_and_trade()