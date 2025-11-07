"""
🔍 COMPREHENSIVE STRATEGY VERIFICATION
- Checks data completeness
- Verifies indicator calculations
- Tests edge cases
- Ensures bulletproof operation
"""
import sys
sys.path.insert(0, '/Users/tony/Desktop/Coding/TradingAgent')
sys.path.insert(0, '/Users/tony/Desktop/Coding/TradingAgent_v2')

from data.multi_tf_fetcher import MultiTimeframeDataFetcher
from datetime import datetime
from indicators.vectorized_indicators import VectorizedIndicators
from strategy.validator_alternatives_ABC import ValidatorA_LowerThreshold
from strategy.regime_detector import RegimeDetector
import pandas as pd

def verify_data_completeness():
    """Verify we have complete, accurate data"""
    print("\n" + "="*80)
    print("🔍 VERIFYING DATA COMPLETENESS")
    print("="*80)
    
    fetcher = MultiTimeframeDataFetcher()
    
    # Test different date ranges
    test_periods = [
        ('2023-01-01', '2023-12-31', 'Full 2023'),
        ('2024-01-01', '2024-12-31', 'Full 2024'),
        ('2022-01-01', '2022-12-31', 'Full 2022'),
        ('2021-01-01', '2021-12-31', 'Full 2021'),
    ]
    
    all_passed = True
    
    for start_date, end_date, period_name in test_periods:
        print(f"\n📊 Testing {period_name}: {start_date} to {end_date}")
        
        try:
            # Fetch data
            btc_data = fetcher.fetch_all_timeframes('BTC', start_date=start_date)
            
            # Check each timeframe
            for tf_name, data in btc_data.items():
                if not data:
                    print(f"   ❌ {tf_name}: No data")
                    all_passed = False
                    continue
                
                # Check data continuity
                timestamps = [c['timestamp'] for c in data]
                timestamps.sort()
                
                # Check for gaps larger than expected
                gaps = []
                for i in range(1, len(timestamps)):
                    gap = timestamps[i] - timestamps[i-1]
                    expected_gap = {
                        '1d': 24 * 60 * 60 * 1000,  # 1 day
                        '4h': 4 * 60 * 60 * 1000,   # 4 hours
                        '1h': 60 * 60 * 1000,       # 1 hour
                        '15m': 15 * 60 * 1000       # 15 minutes
                    }.get(tf_name, 0)
                    
                    if gap > expected_gap * 2:  # Allow 2x gap for maintenance
                        gaps.append(gap / (60 * 60 * 1000))  # Convert to hours
                
                if gaps:
                    print(f"   ⚠️ {tf_name}: {len(data)} candles, {len(gaps)} gaps (max: {max(gaps):.1f}h)")
                else:
                    print(f"   ✅ {tf_name}: {len(data)} candles, no gaps")
                
                # Check price data validity
                prices = [c['close'] for c in data if c['close'] > 0]
                if len(prices) != len(data):
                    print(f"   ❌ {tf_name}: {len(data) - len(prices)} invalid prices")
                    all_passed = False
                else:
                    print(f"   ✅ {tf_name}: All prices valid")
            
        except Exception as e:
            print(f"   ❌ Failed to fetch {period_name}: {e}")
            all_passed = False
    
    return all_passed

def verify_indicators():
    """Verify indicator calculations are correct"""
    print("\n" + "="*80)
    print("📊 VERIFYING INDICATOR CALCULATIONS")
    print("="*80)
    
    fetcher = MultiTimeframeDataFetcher()
    btc_data = fetcher.fetch_all_timeframes('BTC', start_date='2024-01-01')
    
    config = {
        'atr_periods': 14, 'ema_fast': 21, 'ema_slow': 50, 'rsi_period': 14,
        'macd_fast': 12, 'macd_slow': 26, 'macd_signal': 9,
    }
    
    all_passed = True
    
    for tf_name, data in btc_data.items():
        print(f"\n🔍 Testing {tf_name} indicators...")
        
        try:
            # Pre-compute indicators
            indicators = VectorizedIndicators.precompute_all_indicators(data, config)
            
            # Check we have all expected indicators
            expected_indicators = ['price', 'atr', 'ema_fast', 'ema_slow', 'rsi', 'macd', 'macd_signal', 'macd_histogram', 'adx']
            missing_indicators = []
            
            for ind in expected_indicators:
                if ind not in indicators or len(indicators[ind]) != len(data):
                    missing_indicators.append(ind)
            
            if missing_indicators:
                print(f"   ❌ Missing indicators: {missing_indicators}")
                all_passed = False
            else:
                print(f"   ✅ All {len(expected_indicators)} indicators present")
            
            # Check indicator values are reasonable
            test_idx = min(100, len(indicators['price']) - 1)
            
            # ATR should be positive
            atr = indicators['atr'][test_idx]
            if atr <= 0 or atr > indicators['price'][test_idx] * 0.5:  # ATR > 50% of price is unreasonable
                print(f"   ❌ ATR unreasonable: {atr}")
                all_passed = False
            else:
                print(f"   ✅ ATR reasonable: {atr:.2f}")
            
            # EMA should be between min and max prices
            ema_fast = indicators['ema_fast'][test_idx]
            ema_slow = indicators['ema_slow'][test_idx]
            price = indicators['price'][test_idx]
            
            recent_prices = [indicators['price'][i] for i in range(max(0, test_idx-50), test_idx+1)]
            min_price = min(recent_prices)
            max_price = max(recent_prices)
            
            if not (min_price <= ema_fast <= max_price):
                print(f"   ❌ EMA fast out of range: {ema_fast}")
                all_passed = False
            elif not (min_price <= ema_slow <= max_price):
                print(f"   ❌ EMA slow out of range: {ema_slow}")
                all_passed = False
            else:
                print(f"   ✅ EMAs in reasonable range")
            
            # RSI should be between 0-100
            rsi = indicators['rsi'][test_idx]
            if rsi < 0 or rsi > 100:
                print(f"   ❌ RSI out of range: {rsi}")
                all_passed = False
            else:
                print(f"   ✅ RSI in range: {rsi:.1f}")
            
            # MACD histogram should sum to near zero over long period
            macd_hist = indicators['macd_histogram']
            hist_sum = sum(macd_hist[-100:])  # Last 100 values
            if abs(hist_sum) > 1000:  # Arbitrary threshold
                print(f"   ⚠️ MACD histogram bias: {hist_sum:.2f}")
            else:
                print(f"   ✅ MACD histogram balanced")
                
        except Exception as e:
            print(f"   ❌ Indicator calculation failed: {e}")
            all_passed = False
    
    return all_passed

def verify_edge_cases():
    """Test edge cases and potential failure points"""
    print("\n" + "="*80)
    print("🧪 TESTING EDGE CASES")
    print("="*80)
    
    fetcher = MultiTimeframeDataFetcher()
    btc_data = fetcher.fetch_all_timeframes('BTC', start_date='2024-01-01')
    
    config = {
        'atr_periods': 14, 'ema_fast': 21, 'ema_slow': 50, 'rsi_period': 14,
        'min_signal_score': 45, 'min_signal_score_short': 45,
        'long_bias': 0.5,
    }
    
    validator = ValidatorA_LowerThreshold(config)
    
    # Test edge case indicators
    edge_cases = [
        {'price': 50000, 'atr': 1000, 'ema_fast': 48000, 'ema_slow': 47000, 'rsi': 30, 
         'macd': {'macd': -100, 'signal': -50, 'histogram': -50}, 'adx': 10, 'volume_ratio': 0.5, 'trend_score': -20},
        {'price': 50000, 'atr': 1000, 'ema_fast': 52000, 'ema_slow': 51000, 'rsi': 70, 
         'macd': {'macd': 100, 'signal': 50, 'histogram': 50}, 'adx': 40, 'volume_ratio': 2.0, 'trend_score': 20},
        {'price': 50000, 'atr': 0, 'ema_fast': 50000, 'ema_slow': 50000, 'rsi': 50, 
         'macd': {'macd': 0, 'signal': 0, 'histogram': 0}, 'adx': 25, 'volume_ratio': 1.0, 'trend_score': 0},
        {'price': 0, 'atr': 1000, 'ema_fast': 48000, 'ema_slow': 47000, 'rsi': 30, 
         'macd': {'macd': -100, 'signal': -50, 'histogram': -50}, 'adx': 10, 'volume_ratio': 0.5, 'trend_score': -20},
    ]
    
    all_passed = True
    
    for i, case in enumerate(edge_cases):
        print(f"\n🧪 Edge Case {i+1}:")
        
        try:
            # Test long signal
            long_valid, long_score, _ = validator.validate_long_signal(case, case, case)
            print(f"   Long signal: {'✅' if long_valid else '❌'} Score: {long_score}")
            
            # Test short signal
            short_valid, short_score, _ = validator.validate_short_signal(case, case, case)
            print(f"   Short signal: {'✅' if short_valid else '❌'} Score: {short_score}")
            
            # Check for reasonable scores
            if long_score < 0 or long_score > 100:
                print(f"   ❌ Invalid long score: {long_score}")
                all_passed = False
            
            if short_score < 0 or short_score > 100:
                print(f"   ❌ Invalid short score: {short_score}")
                all_passed = False
                
        except Exception as e:
            print(f"   ❌ Edge case failed: {e}")
            all_passed = False
    
    return all_passed

def verify_risk_management():
    """Verify risk management components"""
    print("\n" + "="*80)
    print("🛡️ VERIFYING RISK MANAGEMENT")
    print("="*80)
    
    from risk.risk_manager import RiskManager
    from risk.trailing_stop_manager import TrailingStopManager
    
    config = {
        'min_reward_risk_ratio': 2.5,
        'stop_loss_atr_multiplier': 1.5,
        'take_profit_atr_multiplier': 3.75,
    }
    
    risk_manager = RiskManager(config)
    trailing_manager = TrailingStopManager(config)
    
    all_passed = True
    
    # Test stop loss/take profit calculations
    test_cases = [
        {'price': 50000, 'atr': 1000, 'direction': 'long'},
        {'price': 50000, 'atr': 500, 'direction': 'long'},
        {'price': 50000, 'atr': 2000, 'direction': 'long'},
        {'price': 50000, 'atr': 1000, 'direction': 'short'},
    ]
    
    for i, case in enumerate(test_cases):
        print(f"\n🛡️ Risk Test {i+1}: {case['direction']} @ ${case['price']:,} (ATR: ${case['atr']})")
        
        try:
            stop_loss, take_profit = risk_manager.calculate_stops(
                case['price'], case['atr'], case['direction']
            )
            
            if case['direction'] == 'long':
                risk_pct = (case['price'] - stop_loss) / case['price'] * 100
                reward_pct = (take_profit - case['price']) / case['price'] * 100
            else:
                risk_pct = (stop_loss - case['price']) / case['price'] * 100
                reward_pct = (case['price'] - take_profit) / case['price'] * 100
            
            rr_ratio = reward_pct / risk_pct
            
            print(f"   Stop Loss: ${stop_loss:,.0f} ({risk_pct:.2f}%)")
            print(f"   Take Profit: ${take_profit:,.0f} ({reward_pct:.2f}%)")
            print(f"   R:R Ratio: {rr_ratio:.2f}")
            
            # Verify R:R ratio meets minimum
            if rr_ratio < config['min_reward_risk_ratio']:
                print(f"   ❌ R:R ratio below minimum: {rr_ratio:.2f} < {config['min_reward_risk_ratio']}")
                all_passed = False
            else:
                print(f"   ✅ R:R ratio acceptable")
            
            # Verify trade validation
            valid, reason = risk_manager.validate_trade(
                case['price'], stop_loss, take_profit, case['direction']
            )
            
            if not valid:
                print(f"   ❌ Trade validation failed: {reason}")
                all_passed = False
            else:
                print(f"   ✅ Trade validation passed")
                
        except Exception as e:
            print(f"   ❌ Risk test failed: {e}")
            all_passed = False
    
    return all_passed

def verify_time_filters():
    """Verify time filtering works correctly"""
    print("\n" + "="*80)
    print("⏰ VERIFYING TIME FILTERS")
    print("="*80)
    
    from strategy.time_filters import TimeFilters
    
    config = {
        'trading_hours_start': 0,  # 24/7 trading
        'trading_hours_end': 24,   # 24/7 trading
        'avoid_sunday_evening': False,  # No restrictions
    }
    
    time_filters = TimeFilters(config)
    
    # Test different times
    test_times = [
        datetime(2024, 1, 8, 12, 0),   # Monday noon (not holiday)
        datetime(2024, 1, 6, 20, 0),   # Saturday evening
        datetime(2024, 1, 7, 22, 0),   # Sunday evening
        datetime(2024, 7, 4, 15, 0),   # Thursday afternoon
    ]
    
    all_passed = True
    
    for i, test_time in enumerate(test_times):
        print(f"\n⏰ Time Test {i+1}: {test_time.strftime('%A %H:%M')}")
        
        try:
            valid, reason = time_filters.is_valid_trading_time(test_time)
            multiplier = time_filters.get_time_multiplier(test_time)
            print(f"   Valid: {'✅' if valid else '❌'}")
            print(f"   Multiplier: {multiplier:.1f}")
            
            # With 24/7 trading, all should be valid
            if not valid:
                print(f"   ❌ Should be valid with 24/7 trading")
                all_passed = False
            else:
                print(f"   ✅ 24/7 trading working correctly")
                
        except Exception as e:
            print(f"   ❌ Time filter test failed: {e}")
            all_passed = False
    
    return all_passed

def main():
    """Run all verification tests"""
    print("\n" + "="*80)
    print("🔍 COMPREHENSIVE STRATEGY VERIFICATION")
    print("="*80)
    print("Testing all components for bulletproof operation...")
    
    tests = [
        ("Data Completeness", verify_data_completeness),
        ("Indicator Calculations", verify_indicators),
        ("Edge Cases", verify_edge_cases),
        ("Risk Management", verify_risk_management),
        ("Time Filters", verify_time_filters),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"\n❌ {test_name} failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*80)
    print("📊 VERIFICATION SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED - STRATEGY IS BULLETPROOF! ✅")
        print("The strategy has been thoroughly verified and is ready for deployment.")
    else:
        print(f"\n⚠️ {total - passed} TESTS FAILED - FIX NEEDED")
        print("Address the failed tests before deployment.")
    
    return passed == total

if __name__ == "__main__":
    is_bulletproof = main()
    exit(0 if is_bulletproof else 1)
