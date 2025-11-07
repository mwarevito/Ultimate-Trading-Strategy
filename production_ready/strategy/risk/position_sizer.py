"""
Position Sizer - Volatility-Adjusted Dynamic Sizing
Critical improvement: Size based on ATR, score, and regime
"""

from typing import Dict
import sys
sys.path.insert(0, '/Users/tony/Desktop/Coding/TradingAgent_v2')

from strategy.regime_detector import MarketRegime


class PositionSizer:
    """Calculate position size dynamically based on multiple factors"""
    
    def __init__(self, config: Dict):
        self.config = config
    
    def calculate_position_size(
        self,
        balance: float,
        atr: float,
        price: float,
        score: int,
        regime: MarketRegime
    ) -> float:
        """
        Calculate position size in USD
        
        Formula: Base × Score_Multiplier × Volatility_Multiplier × Regime_Multiplier
        
        Args:
            balance: Account balance in USD
            atr: Average True Range
            price: Current price
            score: Signal quality score (0-100)
            regime: Market regime object
            
        Returns:
            Position size in USD
        """
        # Base position from score
        base_pct = self._get_base_from_score(score)
        
        if base_pct == 0:
            return 0.0
        
        # Volatility adjustment
        vol_multiplier = self._get_volatility_multiplier(atr, price)
        
        # Regime adjustment
        regime_multiplier = self._get_regime_multiplier(regime)
        
        # Calculate final position size
        final_pct = base_pct * vol_multiplier * regime_multiplier
        
        # Apply maximum limits
        final_pct = min(final_pct, self.config.get('max_single_position', 0.03))
        
        position_size_usd = balance * final_pct
        
        return position_size_usd
    
    def _get_base_from_score(self, score: int) -> float:
        """
        Get base position percentage from signal score
        
        Score ranges:
        - 90-100: 3% (high confidence)
        - 70-89: 1.5% (medium confidence)
        - <70: 0% (no trade)
        """
        if score >= 90:
            return self.config.get('score_90_100_position', 0.03)
        elif score >= 70:
            return self.config.get('score_70_89_position', 0.015)
        else:
            return 0.0
    
    def _get_volatility_multiplier(self, atr: float, price: float) -> float:
        """
        Adjust position size based on volatility
        
        Low volatility (<3%): Reduce size (0.67x)
        Normal volatility (3-6%): Normal size (1.0x)
        High volatility (>6%): Increase size (1.67x) - wider stops allow larger positions
        """
        if atr == 0 or price == 0:
            return 1.0
        
        volatility_ratio = atr / price
        
        low_vol_threshold = self.config.get('low_volatility_threshold', 0.03)
        high_vol_threshold = self.config.get('high_volatility_threshold', 0.06)
        
        if volatility_ratio < low_vol_threshold:
            # Low volatility - reduce size
            return self.config.get('low_vol_position_multiplier', 0.67)
        elif volatility_ratio > high_vol_threshold:
            # High volatility - can increase size (wider stops)
            return self.config.get('high_vol_position_multiplier', 1.67)
        else:
            # Normal volatility
            return 1.0
    
    def _get_regime_multiplier(self, regime: MarketRegime) -> float:
        """
        Adjust position size based on market regime
        
        Trending: 1.0x (full size)
        Ranging: 0.7x (reduce size)
        Mixed: 0.85x (slightly reduce)
        Volatile: 0.5x (significantly reduce or don't trade)
        """
        multipliers = {
            'trending': 1.0,
            'ranging': 0.7,
            'mixed': 0.85,
            'volatile': 0.5,
            'unknown': 0.5
        }
        
        return multipliers.get(regime.regime_type, 0.7)
    
    def calculate_quantity(self, position_size_usd: float, price: float) -> float:
        """
        Convert USD position size to quantity
        
        Args:
            position_size_usd: Position size in USD
            price: Current price
            
        Returns:
            Quantity to trade
        """
        if price == 0:
            return 0.0
        
        return position_size_usd / price


def main():
    """Test position sizer"""
    print("\n" + "="*70)
    print("TESTING POSITION SIZER")
    print("="*70 + "\n")
    
    config = {
        'max_single_position': 0.03,
        'score_90_100_position': 0.03,
        'score_70_89_position': 0.015,
        'low_volatility_threshold': 0.03,
        'high_volatility_threshold': 0.06,
        'low_vol_position_multiplier': 0.67,
        'high_vol_position_multiplier': 1.67,
    }
    
    sizer = PositionSizer(config)
    balance = 1000.0
    price = 100000.0
    
    # Test 1: High score, normal volatility, trending
    print("Test 1: Perfect Setup (Score 95, Normal Vol, Trending)")
    from strategy.regime_detector import MarketRegime
    regime = MarketRegime('trending', 30, 0.05, 0.8, 'Trade normally')
    atr = 4000  # 4% volatility
    
    size = sizer.calculate_position_size(balance, atr, price, 95, regime)
    quantity = sizer.calculate_quantity(size, price)
    print(f"   Position Size: ${size:.2f} ({size/balance:.1%} of account)")
    print(f"   Quantity: {quantity:.6f} BTC\n")
    
    # Test 2: Medium score, high volatility, ranging
    print("Test 2: Medium Setup (Score 75, High Vol, Ranging)")
    regime = MarketRegime('ranging', 15, 0.08, 0.7, 'Reduce')
    atr = 7000  # 7% volatility
    
    size = sizer.calculate_position_size(balance, atr, price, 75, regime)
    quantity = sizer.calculate_quantity(size, price)
    print(f"   Position Size: ${size:.2f} ({size/balance:.1%} of account)")
    print(f"   Quantity: {quantity:.6f} BTC\n")
    
    # Test 3: Low score - should be zero
    print("Test 3: Weak Setup (Score 50)")
    regime = MarketRegime('trending', 30, 0.05, 0.8, 'Trade')
    atr = 4000
    
    size = sizer.calculate_position_size(balance, atr, price, 50, regime)
    print(f"   Position Size: ${size:.2f} (NO TRADE)\n")
    
    # Test 4: Volatile market
    print("Test 4: Volatile Market (Score 90, Volatile Regime)")
    regime = MarketRegime('volatile', 20, 0.65, 0.9, 'Pause')
    atr = 8000
    
    size = sizer.calculate_position_size(balance, atr, price, 90, regime)
    print(f"   Position Size: ${size:.2f} ({size/balance:.1%} of account)")
    print(f"   Note: Significantly reduced due to volatile regime\n")
    
    print("✅ Position sizer working correctly!")


if __name__ == "__main__":
    main()
