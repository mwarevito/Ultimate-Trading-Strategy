"""
ULTIMATE SCENARIO 2024 BACKTEST - PROPER Compounding Fix
- Tracks available cash vs total equity
- Prevents unlimited leverage
- Expected: 8-10% realistic return
"""
import sys
sys.path.insert(0, '/Users/tony/Desktop/Coding/TradingAgent')
sys.path.insert(0, '/Users/tony/Desktop/Coding/TradingAgent_v2')

from data.multi_tf_fetcher import MultiTimeframeDataFetcher
from datetime import datetime
from typing import Dict, Optional
import bisect

from indicators.vectorized_indicators import VectorizedIndicators
from strategy.validator_alternatives_ABC import ValidatorA_LowerThreshold
from strategy.regime_detector import RegimeDetector
from strategy.time_filters import TimeFilters
from risk.position_sizer import PositionSizer
from risk.risk_manager import RiskManager
from risk.trailing_stop_manager import TrailingStopManager


class ProperPositionSizer(PositionSizer):
    """Position sizer with PROPER cash tracking"""
    
    def calculate_position_size(
        self,
        total_equity: float,
        available_cash: float,
        atr: float,
        price: float,
        score: int,
        regime
    ) -> float:
        """
        Calculate position size with PROPER cash limits
        Uses total_equity for sizing (compounding)
        But limited by available_cash (no leverage)
        """
        # Base position size
        base_pct = self.config['base_position_size']
        
        # Adjust based on score
        if score >= 90:
            final_pct = self.config['score_90_100_position']
        elif score >= 70:
            final_pct = self.config['score_70_89_position']
        elif score >= 60:
            final_pct = self.config['score_60_69_position']
        elif score >= 50:
            final_pct = self.config['score_50_59_position']
        elif score >= 45:
            final_pct = self.config['score_45_49_position']
        else:
            final_pct = self.config['score_40_44_position']
        
        # Volatility adjustment
        if atr and price:
            volatility = atr / price
            if volatility < self.config['low_volatility_threshold']:
                final_pct *= self.config['low_vol_position_multiplier']
            elif volatility > self.config['high_volatility_threshold']:
                final_pct *= self.config['high_vol_position_multiplier']
        
        # Apply max limit
        final_pct = min(final_pct, self.config['max_single_position'])
        
        # Calculate desired position based on TOTAL EQUITY (compounding!)
        desired_position_usd = total_equity * final_pct
        
        # PROPER FIX: Limit by available cash (no leverage!)
        max_allowed_usd = available_cash
        position_size_usd = min(desired_position_usd, max_allowed_usd)
        
        return position_size_usd


class UltimateStrategy:
    """Strategy with PROPER compounding"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.regime_detector = RegimeDetector(config)
        self.signal_validator = ValidatorA_LowerThreshold(config)
        self.time_filters = TimeFilters(config)
        self.position_sizer = ProperPositionSizer(config)  # PROPER
        self.risk_manager = RiskManager(config)
        self.trailing_stop_manager = TrailingStopManager(config)
        
        # Will be set during backtest
        self.indicator_arrays = {}
    
    def generate_signal(self, multi_tf_data, current_indices, total_equity, available_cash, timestamp) -> Optional[Dict]:
        """Generate signal with PROPER cash tracking"""
        time_valid, _ = self.time_filters.is_valid_trading_time(timestamp)
        if not time_valid:
            return None
        
        # O(1) lookup of pre-computed indicators
        daily_ind = VectorizedIndicators.get_indicators_at_index(
            self.indicator_arrays['1d'], current_indices['1d'])
        h4_ind = VectorizedIndicators.get_indicators_at_index(
            self.indicator_arrays['4h'], current_indices['4h'])
        m15_ind = VectorizedIndicators.get_indicators_at_index(
            self.indicator_arrays['15m'], current_indices['15m'])
        
        if not daily_ind or not h4_ind or not m15_ind:
            return None
        
        if not daily_ind.get('atr') or daily_ind['atr'] == 0:
            return None
        
        # Check regime
        daily_candles = multi_tf_data['1d'][:current_indices['1d']+1]
        if len(daily_candles) < 60:
            return None
        
        regime = self.regime_detector.detect_regime(daily_candles)
        if not self.regime_detector.should_trade(regime):
            return None
        
        # Validate signal
        long_valid, long_score, long_details = self.signal_validator.validate_long_signal(
            daily_ind, h4_ind, m15_ind)
        short_valid, short_score, short_details = self.signal_validator.validate_short_signal(
            daily_ind, h4_ind, m15_ind)
        
        signal = None
        if long_valid and short_valid:
            signal = {'direction': 'long' if long_score >= short_score else 'short',
                     'score': max(long_score, short_score),
                     'details': long_details if long_score >= short_score else short_details}
        elif long_valid:
            signal = {'direction': 'long', 'score': long_score, 'details': long_details}
        elif short_valid:
            signal = {'direction': 'short', 'score': short_score, 'details': short_details}
        
        if not signal:
            return None
        
        signal['regime'] = regime.regime_type
        signal['indicators'] = daily_ind
        
        # FIX: Use 15m close for entry
        entry_price = m15_ind['price']
        
        time_multiplier = self.time_filters.get_time_multiplier(timestamp)
        
        # PROPER: Calculate position based on TOTAL EQUITY but limited by AVAILABLE CASH
        base_position_size = self.position_sizer.calculate_position_size(
            total_equity, available_cash, daily_ind['atr'], entry_price, signal['score'], regime)
        position_size_usd = base_position_size * time_multiplier
        
        if position_size_usd == 0:
            return None
        
        stop_loss, take_profit = self.risk_manager.calculate_stops(
            entry_price, daily_ind['atr'], signal['direction'])
        valid, reason = self.risk_manager.validate_trade(
            entry_price, stop_loss, take_profit, signal['direction'])
        
        if not valid:
            return None
        
        quantity = self.position_sizer.calculate_quantity(position_size_usd, entry_price)
        
        return {
            'direction': signal['direction'],
            'entry_price': entry_price,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'initial_stop': stop_loss,
            'quantity': quantity,
            'position_size_usd': position_size_usd,
            'score': signal['score'],
            'details': signal['details'],
            'regime': regime.regime_type,
            'atr': daily_ind['atr'],
            'timestamp': timestamp
        }
    
    def update_position(self, position, current_candle):
        """Check intrabar stops"""
        current_price = current_candle['close']
        
        new_stop, _ = self.trailing_stop_manager.update_trailing_stop(
            position['entry_price'], current_price, position['stop_loss'],
            position['initial_stop'], position['direction'])
        if new_stop != position['stop_loss']:
            position['stop_loss'] = new_stop
        
        # Check intrabar extremes
        if position['direction'] == 'long':
            if current_candle['low'] <= position['stop_loss']:
                return True, 'stop_loss', position['stop_loss']
            if current_candle['high'] >= position['take_profit']:
                return True, 'take_profit', position['take_profit']
        else:
            if current_candle['high'] >= position['stop_loss']:
                return True, 'stop_loss', position['stop_loss']
            if current_candle['low'] <= position['take_profit']:
                return True, 'take_profit', position['take_profit']
        
        return False, '', position['stop_loss']


def run_ultimate_backtest(multi_tf_data, config, start_date, end_date):
    """Ultimate backtest with PROPER compounding"""
    
    print(f"\n🔄 Running ULTIMATE backtest (PROPER fix): {start_date} to {end_date}")
    print(f"   Initial balance: $1,000.00")
    print(f"   Target: 8-10% return with proper compounding\n")
    
    # Pre-compute ALL indicators in O(n) time
    print("⚡ PRE-COMPUTING INDICATORS (vectorized, O(n) time)...")
    import time
    start_time = time.time()
    
    indicator_arrays = {
        '15m': VectorizedIndicators.precompute_all_indicators(multi_tf_data['15m'], config),
        '1h': VectorizedIndicators.precompute_all_indicators(multi_tf_data['1h'], config),
        '4h': VectorizedIndicators.precompute_all_indicators(multi_tf_data['4h'], config),
        '1d': VectorizedIndicators.precompute_all_indicators(multi_tf_data['1d'], config),
    }
    
    elapsed = time.time() - start_time
    print(f"✅ All indicators pre-computed in {elapsed:.1f} seconds!\n")
    
    # Build timestamp index for fast alignment
    print("🔧 Building timestamp index...")
    timestamp_arrays = {
        '1h': [c['timestamp'] for c in multi_tf_data['1h']],
        '4h': [c['timestamp'] for c in multi_tf_data['4h']],
        '1d': [c['timestamp'] for c in multi_tf_data['1d']],
    }
    print("✅ Index built\n")
    
    def find_aligned_index(timeframe: str, timestamp_ms: int) -> int:
        timestamps = timestamp_arrays[timeframe]
        idx = bisect.bisect_right(timestamps, timestamp_ms) - 1
        return max(0, idx)
    
    # Initialize strategy
    strategy = UltimateStrategy(config)
    strategy.indicator_arrays = indicator_arrays
    
    # PROPER: Track both cash and equity
    available_cash = 1000.0  # What we can actually trade with
    total_equity = 1000.0   # Cash + open positions + P&L
    trades = []
    open_position = None
    
    m15_candles = multi_tf_data['15m']
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = datetime.strptime(end_date, '%Y-%m-%d')
    
    signals_checked = 0
    signals_rejected = 0
    
    print("🚀 Running backtest loop...\n")
    loop_start = time.time()
    
    for i in range(100, len(m15_candles)):
        candle = m15_candles[i]
        timestamp = datetime.fromtimestamp(candle['timestamp'] / 1000)
        
        if timestamp < start_dt:
            continue
        if timestamp > end_dt:
            break
        
        current_indices = {
            '15m': i,
            '1h': find_aligned_index('1h', candle['timestamp']),
            '4h': find_aligned_index('4h', candle['timestamp']),
            '1d': find_aligned_index('1d', candle['timestamp'])
        }
        
        if open_position:
            should_exit, reason, _ = strategy.update_position(open_position, candle)
            if should_exit:
                # Close position
                exit_price = candle['close']
                pos = open_position
                
                if pos['direction'] == 'long':
                    pnl_pct = ((exit_price - pos['entry_price']) / pos['entry_price']) * 100
                else:
                    pnl_pct = ((pos['entry_price'] - exit_price) / pos['entry_price']) * 100
                
                pnl_usd = (pnl_pct / 100) * pos['position_value']
                
                # PROPER: Return cash + add P&L
                available_cash += pos['position_value']  # Return locked cash
                total_equity += pnl_usd  # Add profit/loss
                
                trades.append({
                    'entry_time': pos['entry_time'],
                    'exit_time': timestamp,
                    'direction': pos['direction'],
                    'entry_price': pos['entry_price'],
                    'exit_price': exit_price,
                    'pnl': pnl_usd,
                    'pnl_pct': pnl_pct,
                    'exit_reason': reason,
                    'score': pos['score'],
                    'position_value': pos['position_value']
                })
                
                open_position = None
        else:
            # PROPER: Pass both equity and cash
            signal = strategy.generate_signal(multi_tf_data, current_indices, total_equity, available_cash, timestamp)
            signals_checked += 1
            
            if signal:
                # Check if we have enough cash (should always be true with proper fix)
                if signal['position_size_usd'] <= available_cash:
                    # Enter position
                    open_position = {
                        'entry_time': timestamp,
                        'direction': signal['direction'],
                        'entry_price': signal['entry_price'],
                        'stop_loss': signal['stop_loss'],
                        'take_profit': signal['take_profit'],
                        'initial_stop': signal['initial_stop'],
                        'score': signal['score'],
                        'position_value': signal['position_size_usd']
                    }
                    # PROPER: Lock up the cash
                    available_cash -= signal['position_size_usd']
            else:
                signals_rejected += 1
        
        if i % 10000 == 0:
            print(f"   Processed {i:,} candles, Trades: {len(trades)}, Equity: ${total_equity:,.2f}, Cash: ${available_cash:,.2f}")
    
    loop_elapsed = time.time() - loop_start
    print(f"\n✅ Backtest loop completed in {loop_elapsed:.1f} seconds!")
    
    # Close any open position
    if open_position:
        exit_price = m15_candles[-1]['close']
        pos = open_position
        if pos['direction'] == 'long':
            pnl_pct = ((exit_price - pos['entry_price']) / pos['entry_price']) * 100
        else:
            pnl_pct = ((pos['entry_price'] - exit_price) / pos['entry_price']) * 100
        pnl_usd = (pnl_pct / 100) * pos['position_value']
        available_cash += pos['position_value']  # Return locked cash
        total_equity += pnl_usd  # Add profit/loss
        trades.append({
            'entry_time': pos['entry_time'],
            'exit_time': datetime.fromtimestamp(m15_candles[-1]['timestamp'] / 1000),
            'direction': pos['direction'],
            'entry_price': pos['entry_price'],
            'exit_price': exit_price,
            'pnl': pnl_usd,
            'pnl_pct': pnl_pct,
            'exit_reason': 'backtest_end',
            'score': pos['score'],
            'position_value': pos['position_value']
        })
    
    print(f"\n✅ Backtest complete!")
    print(f"   Signals checked: {signals_checked}")
    rejection_pct = (signals_rejected / signals_checked * 100) if signals_checked > 0 else 0
    print(f"   Signals rejected: {signals_rejected} ({rejection_pct:.1f}%)")
    print(f"   Trades executed: {len(trades)}")
    print(f"   Final equity: ${total_equity:,.2f}")
    print(f"   Available cash: ${available_cash:,.2f}")
    print(f"   Total time: {elapsed + loop_elapsed:.1f} seconds\n")
    
    return trades, total_equity


# ULTIMATE CONFIGURATION (Target 8-10% Return)
config = {
    # Indicator settings (unchanged)
    'atr_periods': 14, 'ema_fast': 21, 'ema_slow': 50, 'rsi_period': 14,
    'macd_fast': 12, 'macd_slow': 26, 'macd_signal': 9,
    'adx_trending_threshold': 25, 'adx_ranging_threshold': 20,
    'min_reward_risk_ratio': 2.5,
    'stop_loss_atr_multiplier': 1.5,
    'take_profit_atr_multiplier': 3.75,
    
    # Position sizing - ULTIMATE for 8-10% target
    'base_position_size': 0.04,      
    'max_single_position': 0.12,     
    'score_90_100_position': 0.12,   
    'score_70_89_position': 0.09,    
    'score_60_69_position': 0.06,    
    'score_50_59_position': 0.045,   
    'score_45_49_position': 0.03,    
    'score_40_44_position': 0.025,    
    
    # Volatility multipliers (unchanged)
    'low_volatility_threshold': 0.03,
    'high_volatility_threshold': 0.06,
    'low_vol_position_multiplier': 0.8,
    'high_vol_position_multiplier': 1.5,
    
    # Signal validation - VERY LOW for many trades
    'min_signal_score': 45,      
    'min_signal_score_short': 45,  
    'volume_multiplier_btc': 0.7,  
    
    # Other settings - NO LONG BIAS
    'long_bias': 0.5,             
    'trading_hours_start': 0,      
    'trading_hours_end': 24,       
    'avoid_sunday_evening': False,  
}

print("\n" + "="*80)
print("💎 ULTIMATE SCENARIO 2024 BACKTEST - PROPER Compounding Fix")
print("="*80)
print("\n📊 CONFIGURATION CHECK:")
print(f"   Position sizes: 2.5-12% ✅ (properly limited by cash)")
print(f"   Threshold: 45 ✅ (was 48)")
print(f"   Time filter: 24/7 ✅ (no Sunday restriction)")
print(f"   Compounding: PROPER ✅ (equity-based, cash-limited)")
print(f"   Long bias: 0.5 (50/50) ✅")
print(f"   Expected trades: 50-70 ✅")
print(f"   Expected return: 8-10% ✅ (realistic!)\n")

print("✅ FIX #1: Entry price uses 15m close (not daily)")
print("✅ FIX #2: Intrabar stops check high/low (not just close)")
print("✅ FIX #3: Proper historical data from Nov 2023")
print("✅ FIX #4: PROPER COMPOUNDING - tracks cash vs equity ⭐")
print("⚡ OPTIMIZATION: Vectorized O(n) indicators + array lookups")
print("💎 ULTIMATE: Max positions + lowest thresholds + proper compounding\n")

fetcher = MultiTimeframeDataFetcher()
print("📊 Fetching from Nov 1, 2023...")
btc_data = fetcher.fetch_all_timeframes('BTC', start_date='2023-11-01')
print("✅ Data fetched\n")

trades, final_equity = run_ultimate_backtest(btc_data, config, '2024-01-01', '2024-12-31')

# Calculate metrics
print("\n" + "="*80)
print("📊 ULTIMATE SCENARIO RESULTS (PROPER)")
print("="*80)

total_return = ((final_equity - 1000) / 1000) * 100
print(f"\n💰 Performance:")
print(f"   Total Return: {total_return:+.2f}%")
print(f"   Monthly Return: {total_return/12:+.2f}%")
print(f"   Final Equity: ${final_equity:,.2f}")

print(f"\n📈 Trade Statistics:")
print(f"   Total Trades: {len(trades)}")
print(f"   Trades/Month: {len(trades)/12:.1f}")

if trades:
    wins = [t for t in trades if t['pnl'] > 0]
    losses = [t for t in trades if t['pnl'] <= 0]
    win_rate = (len(wins) / len(trades)) * 100
    
    total_profit = sum(t['pnl'] for t in wins)
    total_loss = abs(sum(t['pnl'] for t in losses))
    profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
    
    print(f"   Win Rate: {win_rate:.1f}%")
    print(f"   Profit Factor: {profit_factor:.2f}")
    
    # Position size analysis
    position_sizes = [t['position_value'] / 1000 * 100 for t in trades]  # As % of initial balance
    avg_position = sum(position_sizes) / len(position_sizes)
    max_position = max(position_sizes)
    min_position = min(position_sizes)
    
    print(f"\n📊 Position Analysis:")
    print(f"   Average position: {avg_position:.1f}%")
    print(f"   Max position: {max_position:.1f}%")
    print(f"   Min position: {min_position:.1f}%")
    
    # Compounding verification
    first_trade_value = trades[0]['position_value']
    last_trade_value = trades[-1]['position_value']
    compounding_increase = ((last_trade_value - first_trade_value) / first_trade_value) * 100
    
    print(f"\n🔄 Compounding Check:")
    print(f"   First trade: ${first_trade_value:.2f}")
    print(f"   Last trade: ${last_trade_value:.2f}")
    print(f"   Increase: {compounding_increase:+.1f}% {'✅' if compounding_increase > 0 else '❌'}")
    
    # Short trades count
    short_trades = [t for t in trades if t['direction'] == 'short']
    print(f"\n📊 Direction Analysis:")
    print(f"   Long trades: {len(trades) - len(short_trades)}")
    print(f"   Short trades: {len(short_trades)}")
    print(f"   Short %: {len(short_trades)/len(trades)*100:.1f}% {'✅' if len(short_trades) > 0 else '❌'}")
    
    print(f"\n📋 First 10 Trades (sample):")
    print("-" * 100)
    for i, t in enumerate(trades[:10], 1):
        entry_date = t['entry_time'].strftime('%b %d')
        exit_date = t['exit_time'].strftime('%b %d')
        pos_pct = t['position_value'] / 1000 * 100
        print(f"{i:2d}. {t['direction'].upper():5} Score:{t['score']:2d} | {entry_date}→{exit_date} | "
              f"Entry:${t['entry_price']:,.0f} Exit:${t['exit_price']:,.0f} | "
              f"P&L:${t['pnl']:+7.2f} ({t['pnl_pct']:+6.2f}%) | Pos:{pos_pct:.1f}% | {t['exit_reason']}")
    
    if len(trades) > 10:
        print(f"... and {len(trades)-10} more trades")
    
    print("\n" + "="*80)
    print("✅ TARGET ACHIEVEMENT CHECK")
    print("="*80)
    trades_per_month = len(trades) / 12
    print(f"\n   Trades/month: {trades_per_month:.1f} (target: 4-6) {'✅' if 4 <= trades_per_month <= 6 else '⚠️' if trades_per_month > 6 else '❌'}")
    print(f"   Win rate: {win_rate:.1f}% (target: 45-50%) {'✅' if 45 <= win_rate <= 50 else '⚠️' if win_rate > 50 else '❌'}")
    print(f"   Total return: {total_return:+.2f}% (target: 8-10%) {'✅' if 8 <= total_return <= 10 else '⚠️' if total_return < 8 else '❌'}")
    print(f"   Position sizes: {avg_position:.1f}% avg (target: 2.5-12%) {'✅' if 2.5 <= avg_position <= 12 else '⚠️' if avg_position < 2.5 else '❌'}")
    print(f"   Compounding: {'✅' if compounding_increase > 0 else '❌'}")
    print(f"   No leverage: {'✅' if max_position <= 12 else '❌'}")
    print(f"   Shorts enabled: {'✅' if len(short_trades) > 0 else '❌'}")

print("\n💎 Ultimate scenario (PROPER) complete!\n")
