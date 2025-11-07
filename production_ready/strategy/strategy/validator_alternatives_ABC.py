"""
ALTERNATIVE VALIDATORS - Three versions to test

Version A: Lower threshold (60) - Quick fix
Version B: Relaxed conditions - Targeted fix based on common bottlenecks
Version C: Aggressive - High frequency trading

Test all three and compare results!
"""

from typing import Dict, Tuple


# =============================================================================
# VERSION A: LOWER THRESHOLD (60) - QUICK FIX
# =============================================================================

class ValidatorA_LowerThreshold:
    """
    Quick fix: Lower threshold from 70 to 60
    Same conditions, just need less points to pass
    
    Expected result: 2-3x more trades
    """
    
    def __init__(self, config: Dict):
        self.config = config
    
    def validate_long_signal(
        self,
        daily_indicators: Dict,
        h4_indicators: Dict,
        m15_indicators: Dict
    ) -> Tuple[bool, int, Dict]:
        """Validate with 60+ threshold (same logic as improved)"""
        
        score = 0
        details = {}
        
        # DAILY TREND - 20 points
        ema_fast = daily_indicators.get('ema_fast')
        ema_slow = daily_indicators.get('ema_slow')
        price = daily_indicators.get('price')
        
        if ema_fast and ema_slow and price:
            if price > ema_fast > ema_slow:
                score += 20
                details['daily_trend'] = '✅ Strong uptrend (20/20)'
            elif price > ema_fast:
                score += 12
                details['daily_trend'] = '⚠️ Above EMA21 (12/20)'
            elif price > ema_slow:
                score += 6
                details['daily_trend'] = '⚠️ Above EMA50 (6/20)'
            else:
                details['daily_trend'] = '❌ Below EMAs (0/20)'
        
        # DAILY RSI - 10 points
        rsi = daily_indicators.get('rsi')
        if rsi and 45 <= rsi <= 75:
            score += 10
            details['daily_rsi'] = f'✅ RSI {rsi:.1f} (10/10)'
        elif rsi and 40 <= rsi <= 80:
            score += 6
            details['daily_rsi'] = f'⚠️ RSI {rsi:.1f} (6/10)'
        elif rsi and 35 <= rsi <= 85:
            score += 3
            details['daily_rsi'] = f'⚠️ RSI {rsi:.1f} (3/10)'
        
        # 4H TREND - 20 points
        h4_ema = h4_indicators.get('ema_fast')
        h4_price = h4_indicators.get('price')
        
        if h4_ema and h4_price:
            pct_above = (h4_price - h4_ema) / h4_ema
            if pct_above > 0.01:
                score += 20
                details['h4_trend'] = '✅ Strong (20/20)'
            elif pct_above > 0:
                score += 12
                details['h4_trend'] = '⚠️ Slight (12/20)'
            elif pct_above > -0.01:
                score += 5
                details['h4_trend'] = '⚠️ Near (5/20)'
        
        # 4H MACD - 10 points
        h4_macd = h4_indicators.get('macd')
        if h4_macd:
            histogram = h4_macd.get('histogram', 0)
            macd_line = h4_macd.get('macd', 0)
            if histogram > 0 and macd_line > 0:
                score += 10
            elif histogram > 0:
                score += 6
            elif macd_line > 0:
                score += 3
        
        # 15M RSI - 10 points
        m15_rsi = m15_indicators.get('rsi')
        if m15_rsi and 40 <= m15_rsi <= 65:
            score += 10
        elif m15_rsi and 35 <= m15_rsi <= 70:
            score += 6
        elif m15_rsi and 30 <= m15_rsi <= 75:
            score += 3
        
        # 15M MACD - 10 points
        m15_macd = m15_indicators.get('macd')
        if m15_macd:
            if m15_macd.get('macd', 0) > m15_macd.get('signal', 0) and m15_macd.get('macd', 0) > 0:
                score += 10
            elif m15_macd.get('macd', 0) > m15_macd.get('signal', 0):
                score += 6
        
        # 15M VOLUME - 5 points
        volume_ratio = m15_indicators.get('volume_ratio', 0)
        volume_threshold = self.config.get('volume_multiplier_btc', 1.2)
        if volume_ratio > volume_threshold * 1.5:
            score += 5
        elif volume_ratio > volume_threshold:
            score += 3
        
        # ADX BONUS - 15 points
        adx = daily_indicators.get('adx', 0)
        if adx > 30:
            score += 15
        elif adx > 25:
            score += 10
        elif adx > 20:
            score += 5
        
        # CHANGED: Threshold 60 instead of 70
        min_score = self.config.get('min_signal_score', 60)
        is_valid = score >= min_score
        
        details['total_score'] = f'{score}/100'
        details['threshold'] = f'{min_score}/100 (LOWERED)'
        details['status'] = '✅ VALID' if is_valid else f'❌ BELOW'
        
        return is_valid, score, details
    
    def validate_short_signal(self, daily_indicators: Dict, h4_indicators: Dict, 
                             m15_indicators: Dict) -> Tuple[bool, int, Dict]:
        # Similar logic, threshold 65 instead of 75
        return False, 0, {'status': 'Not implemented in example'}


# =============================================================================
# VERSION B: RELAXED CONDITIONS - TARGETED FIX
# =============================================================================

class ValidatorB_RelaxedConditions:
    """
    Relaxed specific bottleneck conditions
    Based on common issues:
    - ADX requirement removed (bonus only)
    - Volume threshold lowered (1.0x instead of 1.2x)
    - RSI ranges widened
    - 4H MACD partial credit increased
    
    Expected result: 3-5x more trades
    """
    
    def __init__(self, config: Dict):
        self.config = config
    
    def validate_long_signal(
        self,
        daily_indicators: Dict,
        h4_indicators: Dict,
        m15_indicators: Dict
    ) -> Tuple[bool, int, Dict]:
        """Validate with relaxed conditions"""
        
        score = 0
        details = {}
        
        # DAILY TREND - 25 points (increased importance)
        ema_fast = daily_indicators.get('ema_fast')
        ema_slow = daily_indicators.get('ema_slow')
        price = daily_indicators.get('price')
        
        if ema_fast and ema_slow and price:
            if price > ema_fast > ema_slow:
                score += 25
                details['daily_trend'] = '✅ Strong (25/25)'
            elif price > ema_fast:
                score += 18  # More generous
                details['daily_trend'] = '⚠️ Above EMA21 (18/25)'
            elif price > ema_slow:
                score += 10  # More generous
                details['daily_trend'] = '⚠️ Above EMA50 (10/25)'
        
        # DAILY RSI - 10 points (WIDENED RANGE)
        rsi = daily_indicators.get('rsi')
        if rsi:
            if 40 <= rsi <= 80:  # Wider range
                score += 10
                details['daily_rsi'] = f'✅ RSI {rsi:.1f} (10/10)'
            elif 35 <= rsi <= 85:  # Even wider
                score += 6
                details['daily_rsi'] = f'⚠️ RSI {rsi:.1f} (6/10)'
            elif 30 <= rsi <= 90:  # Very wide
                score += 3
                details['daily_rsi'] = f'⚠️ RSI {rsi:.1f} (3/10)'
        
        # 4H TREND - 20 points
        h4_ema = h4_indicators.get('ema_fast')
        h4_price = h4_indicators.get('price')
        
        if h4_ema and h4_price:
            pct_above = (h4_price - h4_ema) / h4_ema
            if pct_above > 0.005:  # Lowered from 0.01
                score += 20
                details['h4_trend'] = '✅ Above (20/20)'
            elif pct_above > -0.005:  # Much more lenient
                score += 15  # More points for near
                details['h4_trend'] = '⚠️ Near (15/20)'
            elif pct_above > -0.01:
                score += 8
                details['h4_trend'] = '⚠️ Close (8/20)'
        
        # 4H MACD - 10 points (MORE PARTIAL CREDIT)
        h4_macd = h4_indicators.get('macd')
        if h4_macd:
            histogram = h4_macd.get('histogram', 0)
            macd_line = h4_macd.get('macd', 0)
            
            if histogram > 0 and macd_line > 0:
                score += 10
            elif histogram > 0:
                score += 8  # Increased from 6
            elif macd_line > 0:
                score += 5  # Increased from 3
            elif histogram > -50:  # NEW: Not strongly bearish
                score += 2  # Some credit
        
        # 15M RSI - 10 points (WIDENED)
        m15_rsi = m15_indicators.get('rsi')
        if m15_rsi:
            if 35 <= m15_rsi <= 70:  # Much wider
                score += 10
            elif 30 <= m15_rsi <= 75:  # Very wide
                score += 6
            elif 25 <= m15_rsi <= 80:  # Extremely wide
                score += 3
        
        # 15M MACD - 10 points (MORE PARTIAL CREDIT)
        m15_macd = m15_indicators.get('macd')
        if m15_macd:
            macd_line = m15_macd.get('macd', 0)
            signal_line = m15_macd.get('signal', 0)
            
            if macd_line > signal_line and macd_line > 0:
                score += 10
            elif macd_line > signal_line:
                score += 8  # Increased from 6
            elif abs(macd_line - signal_line) < 10:  # NEW: Close to crossover
                score += 4
        
        # 15M VOLUME - 5 points (LOWERED THRESHOLD)
        volume_ratio = m15_indicators.get('volume_ratio', 0)
        volume_threshold = self.config.get('volume_multiplier_btc', 1.0)  # Lowered from 1.2
        
        if volume_ratio > volume_threshold * 1.3:  # Lowered from 1.5
            score += 5
        elif volume_ratio > volume_threshold * 0.8:  # NEW: Even low volume gets points
            score += 3
        elif volume_ratio > volume_threshold * 0.5:
            score += 1
        
        # ADX BONUS - 10 points (REDUCED IMPORTANCE)
        adx = daily_indicators.get('adx', 0)
        if adx > 25:  # Lowered from 30
            score += 10  # Reduced from 15
        elif adx > 20:  # Lowered from 25
            score += 7  # Increased from 5
        elif adx > 15:  # NEW: Very low threshold
            score += 3
        
        # Threshold 65
        min_score = self.config.get('min_signal_score', 65)
        is_valid = score >= min_score
        
        details['total_score'] = f'{score}/100'
        details['threshold'] = f'{min_score}/100 (RELAXED)'
        details['status'] = '✅ VALID' if is_valid else f'❌ BELOW'
        
        return is_valid, score, details
    
    def validate_short_signal(self, daily_indicators: Dict, h4_indicators: Dict,
                             m15_indicators: Dict) -> Tuple[bool, int, Dict]:
        return False, 0, {'status': 'Not implemented'}


# =============================================================================
# VERSION C: AGGRESSIVE - HIGH FREQUENCY
# =============================================================================

class ValidatorC_Aggressive:
    """
    Aggressive version for high frequency trading
    - Lower threshold (55)
    - Very relaxed conditions
    - Focus on trend only, ignore momentum
    
    Expected result: 5-10x more trades
    Warning: Lower win rate expected
    """
    
    def __init__(self, config: Dict):
        self.config = config
    
    def validate_long_signal(
        self,
        daily_indicators: Dict,
        h4_indicators: Dict,
        m15_indicators: Dict
    ) -> Tuple[bool, int, Dict]:
        """Aggressive validation - trend focused"""
        
        score = 0
        details = {}
        
        # DAILY TREND - 40 points (VERY IMPORTANT)
        ema_fast = daily_indicators.get('ema_fast')
        ema_slow = daily_indicators.get('ema_slow')
        price = daily_indicators.get('price')
        
        if ema_fast and ema_slow and price:
            if price > ema_fast > ema_slow:
                score += 40
                details['daily_trend'] = '✅ Strong (40/40)'
            elif price > ema_fast:
                score += 30  # Very generous
                details['daily_trend'] = '⚠️ Above EMA21 (30/40)'
            elif price > ema_slow:
                score += 20  # Still good
                details['daily_trend'] = '⚠️ Above EMA50 (20/40)'
            elif ema_fast > ema_slow:  # NEW: EMAs aligned even if price below
                score += 10
                details['daily_trend'] = '⚠️ EMAs aligned (10/40)'
        
        # DAILY RSI - 10 points (VERY WIDE)
        rsi = daily_indicators.get('rsi')
        if rsi:
            if 30 <= rsi <= 85:  # Extremely wide
                score += 10
            elif 25 <= rsi <= 90:
                score += 5
        
        # 4H TREND - 30 points (IMPORTANT)
        h4_ema = h4_indicators.get('ema_fast')
        h4_price = h4_indicators.get('price')
        
        if h4_ema and h4_price:
            pct_above = (h4_price - h4_ema) / h4_ema
            if pct_above > 0:  # Just need to be above
                score += 30
            elif pct_above > -0.02:  # Very close
                score += 20
            elif pct_above > -0.04:  # Somewhat close
                score += 10
        
        # 4H MACD - 10 points (OPTIONAL)
        h4_macd = h4_indicators.get('macd')
        if h4_macd:
            histogram = h4_macd.get('histogram', 0)
            if histogram > 0:
                score += 10
            elif histogram > -100:  # Not strongly bearish
                score += 5
        
        # 15M indicators - 10 points total (MINIMAL WEIGHT)
        # Just need not to be extreme
        m15_rsi = m15_indicators.get('rsi')
        if m15_rsi and 25 <= m15_rsi <= 80:
            score += 5
        
        volume_ratio = m15_indicators.get('volume_ratio', 0)
        if volume_ratio > 0.5:  # Just need some volume
            score += 5
        
        # Threshold 55 (VERY LOW)
        min_score = self.config.get('min_signal_score', 55)
        is_valid = score >= min_score
        
        details['total_score'] = f'{score}/100'
        details['threshold'] = f'{min_score}/100 (AGGRESSIVE)'
        details['status'] = '✅ VALID' if is_valid else f'❌ BELOW'
        
        return is_valid, score, details
    
    def validate_short_signal(self, daily_indicators: Dict, h4_indicators: Dict,
                             m15_indicators: Dict) -> Tuple[bool, int, Dict]:
        return False, 0, {'status': 'Not implemented'}


# =============================================================================
# COMPARISON TABLE
# =============================================================================

COMPARISON = """
VALIDATOR COMPARISON
====================

Feature                  | Improved (Current) | Version A  | Version B  | Version C
------------------------|-------------------|-----------|-----------|------------
Threshold (Long)         | 70                | 60        | 65        | 55
Daily Trend Weight       | 20 pts            | 20 pts    | 25 pts    | 40 pts
RSI Ranges              | Moderate          | Same      | Wide      | Very Wide
4H Requirements         | Strict            | Same      | Relaxed   | Minimal
Volume Threshold        | 1.2x              | 1.2x      | 1.0x      | 0.5x
ADX Importance          | High (15 pts)     | High      | Low (10)  | None
Partial Credit          | Some              | Same      | More      | Maximum

Expected Trade Frequency:
------------------------|-------------------|-----------|-----------|------------
Current (Improved)       | 0.5/month         | -         | -         | -
Version A (Threshold 60) | 1-2/month         | ✓         | -         | -
Version B (Relaxed)      | 2-4/month         | -         | ✓         | -
Version C (Aggressive)   | 5-10/month        | -         | -         | ✓

Expected Win Rate:
------------------------|-------------------|-----------|-----------|------------
Current                  | 60%+ (high qual)  | -         | -         | -
Version A                | 55-60%            | ✓         | -         | -
Version B                | 50-55%            | -         | ✓         | -
Version C                | 45-50%            | -         | -         | ✓

Recommended For:
------------------------|-------------------|-----------|-----------|------------
Conservative traders     | ✓                 | -         | -         | -
Balanced approach        | -                 | ✓         | ✓         | -
Active trading          | -                 | -         | -         | ✓


WHICH TO USE?
=============

1. START WITH VERSION A (Threshold 60):
   - Simplest change
   - Test if just lowering threshold helps
   - If this gets 2-4 trades/month, you're done!

2. IF STILL TOO FEW, TRY VERSION B (Relaxed):
   - More targeted relaxation
   - Should get 2-5 trades/month
   - Good balance of quality and frequency

3. IF YOU WANT HIGH FREQUENCY, USE VERSION C (Aggressive):
   - Many more trades (5-10+/month)
   - Lower win rate expected
   - Need good R/R ratio to compensate

4. USE DIAGNOSTIC VERSION FIRST:
   - Understand what's blocking signals
   - Make informed decision
   - See actual score distribution


TESTING PLAN
============

Week 1: Run Diagnostic
   → Understand bottlenecks
   → See score distribution

Week 2: Test Version A (Threshold 60)
   → Quick test
   → If good, stop here!

Week 3: Test Version B (Relaxed)
   → If A still too strict
   → Compare results

Week 4: Test Version C (Aggressive)
   → Only if want high frequency
   → Compare all three

Then pick winner based on:
- Trade frequency (target: 2-5/month)
- Win rate (target: 45-55%)
- Profit factor (target: >1.3)
- Subjective feel (do signals make sense?)
"""

print(COMPARISON)
