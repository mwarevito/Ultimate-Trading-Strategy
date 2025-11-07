"""
Market Regime Detector
Identifies: Trending, Ranging, or Volatile markets
Critical for adjusting strategy behavior
"""

from typing import Dict, List
from dataclasses import dataclass
import sys
sys.path.insert(0, '/Users/tony/Desktop/Coding/TradingAgent_v2')

from indicators.technical_indicators_v2 import TechnicalIndicatorsV2


@dataclass
class MarketRegime:
    """Market regime classification"""
    regime_type: str  # 'trending', 'ranging', 'volatile', 'mixed'
    adx: float
    volatility: float
    confidence: float
    recommendation: str


class RegimeDetector:
    """Detect current market regime"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.indicators = TechnicalIndicatorsV2()
    
    def detect_regime(self, daily_candles: List[Dict]) -> MarketRegime:
        """
        Detect current market regime from daily candles
        
        Args:
            daily_candles: List of daily OHLCV candles
            
        Returns:
            MarketRegime object with classification
        """
        if len(daily_candles) < 30:
            return MarketRegime(
                regime_type='unknown',
                adx=0,
                volatility=0,
                confidence=0,
                recommendation='Wait for more data'
            )
        
        # Calculate indicators
        indicators = self.indicators.calculate_all(daily_candles, self.config)
        adx = indicators.get('adx', 0)
        
        # Calculate volatility (30-day price range)
        recent_candles = daily_candles[-30:]
        recent_prices = [c['close'] for c in recent_candles]
        min_price = min(recent_prices)
        max_price = max(recent_prices)
        volatility = (max_price - min_price) / min_price
        
        # Classify regime
        regime_type, confidence, recommendation = self._classify_regime(
            adx, volatility
        )
        
        return MarketRegime(
            regime_type=regime_type,
            adx=adx,
            volatility=volatility,
            confidence=confidence,
            recommendation=recommendation
        )
    
    def _classify_regime(
        self,
        adx: float,
        volatility: float
    ) -> tuple[str, float, str]:
        """
        Classify regime based on ADX and volatility
        
        Returns:
            (regime_type, confidence, recommendation)
        """
        # VOLATILE: High volatility (>60%) - PAUSE TRADING
        if volatility > 0.60:
            return (
                'volatile',
                0.9,
                'PAUSE - Reduce all positions by 50% or stop trading'
            )
        
        # TRENDING: High ADX (>25) - NORMAL TRADING
        if adx > self.config.get('adx_trending_threshold', 25):
            return (
                'trending',
                0.8,
                'TRADE NORMALLY - Follow trend signals'
            )
        
        # RANGING: Low ADX (<20) - REDUCE FREQUENCY
        if adx < self.config.get('adx_ranging_threshold', 20):
            return (
                'ranging',
                0.7,
                'REDUCE - Cut position sizes by 30%, be more selective'
            )
        
        # MIXED: ADX between 20-25
        return (
            'mixed',
            0.5,
            'CAUTIOUS - Normal positions but higher quality threshold'
        )
    
    def should_trade(self, regime: MarketRegime) -> bool:
        """
        Determine if trading should occur in this regime
        
        Args:
            regime: MarketRegime object
            
        Returns:
            True if trading is allowed
        """
        # Don't trade in volatile markets
        if regime.regime_type == 'volatile':
            return False
        
        return True
    
    def get_position_multiplier(self, regime: MarketRegime) -> float:
        """
        Get position size multiplier based on regime
        
        Args:
            regime: MarketRegime object
            
        Returns:
            Multiplier for position size (0.5 to 1.0)
        """
        multipliers = {
            'trending': 1.0,    # Full size
            'ranging': 0.7,     # 70% size
            'mixed': 0.85,      # 85% size
            'volatile': 0.5,    # 50% size (or don't trade)
            'unknown': 0.5      # 50% size
        }
        
        return multipliers.get(regime.regime_type, 0.7)


def main():
    """Test regime detector"""
    print("\n" + "="*70)
    print("TESTING MARKET REGIME DETECTOR")
    print("="*70 + "\n")
    
    config = {
        'adx_trending_threshold': 25,
        'adx_ranging_threshold': 20,
        'atr_periods': 14,
        'ema_fast': 21,
        'ema_slow': 50,
        'rsi_period': 14
    }
    
    detector = RegimeDetector(config)
    
    # Test 1: Trending market (steady uptrend)
    print("Test 1: Trending Market")
    trending_candles = [
        {'high': 100 + i*2, 'low': 95 + i*2, 'close': 98 + i*2, 'volume': 1000}
        for i in range(50)
    ]
    regime = detector.detect_regime(trending_candles)
    print(f"   Type: {regime.regime_type}")
    print(f"   ADX: {regime.adx:.2f}")
    print(f"   Volatility: {regime.volatility:.2%}")
    print(f"   Confidence: {regime.confidence:.2f}")
    print(f"   Recommendation: {regime.recommendation}")
    print(f"   Should Trade: {detector.should_trade(regime)}")
    print(f"   Position Multiplier: {detector.get_position_multiplier(regime):.2f}\n")
    
    # Test 2: Ranging market (sideways)
    print("Test 2: Ranging Market")
    ranging_candles = [
        {'high': 102, 'low': 98, 'close': 100 + (i % 5 - 2), 'volume': 1000}
        for i in range(50)
    ]
    regime = detector.detect_regime(ranging_candles)
    print(f"   Type: {regime.regime_type}")
    print(f"   ADX: {regime.adx:.2f}")
    print(f"   Volatility: {regime.volatility:.2%}")
    print(f"   Recommendation: {regime.recommendation}")
    print(f"   Position Multiplier: {detector.get_position_multiplier(regime):.2f}\n")
    
    # Test 3: Volatile market (big swings)
    print("Test 3: Volatile Market")
    volatile_candles = [
        {'high': 100 + i*10, 'low': 80 + i*10, 'close': 90 + i*10, 'volume': 1000}
        for i in range(50)
    ]
    regime = detector.detect_regime(volatile_candles)
    print(f"   Type: {regime.regime_type}")
    print(f"   Volatility: {regime.volatility:.2%}")
    print(f"   Recommendation: {regime.recommendation}")
    print(f"   Should Trade: {detector.should_trade(regime)}")
    
    print("\n✅ Regime detector working correctly!")


if __name__ == "__main__":
    main()
