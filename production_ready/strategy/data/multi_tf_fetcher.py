"""
Multi-Timeframe Data Fetcher
Fetches and synchronizes 15m, 4h, and daily candles
"""

import sys
sys.path.insert(0, '/Users/tony/Desktop/Coding/TradingAgent')

from typing import Dict, List, Any
from datetime import datetime
from scripts.binance_data_fetcher import BinanceDataFetcher


class MultiTimeframeDataFetcher:
    """Fetch and manage multi-timeframe data for BTC"""
    
    def __init__(self):
        self.binance = BinanceDataFetcher()
        self.timeframes = {
            '15m': '15-minute (execution)',
            '1h': '1-hour (intermediate)',
            '4h': '4-hour (patterns)',
            '1d': 'daily (trend)'
        }
    
    def fetch_all_timeframes(
        self,
        symbol: str = 'BTC',
        start_date: str = "2022-01-01"
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Fetch data for all required timeframes.
        
        Args:
            symbol: Trading symbol (default: BTC)
            start_date: Start date YYYY-MM-DD
            
        Returns:
            Dict with timeframe keys ('15m', '4h', '1d') and candle lists
        """
        print(f"\n📊 Fetching Multi-Timeframe Data for {symbol}")
        print(f"   Period: {start_date} to present")
        print(f"   Timeframes: {len(self.timeframes)}\n")
        
        data = {}
        
        for tf_code, tf_desc in self.timeframes.items():
            print(f"   {tf_desc}...", end=" ", flush=True)
            
            candles = self.binance.fetch_historical_candles(
                symbol=symbol,
                interval=tf_code,
                start_date=start_date
            )
            
            if candles and len(candles) > 0:
                data[tf_code] = candles
                first_date = candles[0]['time'][:10]
                last_date = candles[-1]['time'][:10]
                print(f"✓ {len(candles):,} candles ({first_date} to {last_date})")
            else:
                print(f"❌ FAILED")
                return {}
        
        # Validate data quality
        if self._validate_data(data):
            print(f"\n✅ Multi-timeframe data ready for {symbol}\n")
            return data
        else:
            print(f"\n❌ Data validation failed\n")
            return {}
    
    def _validate_data(self, data: Dict[str, List[Dict]]) -> bool:
        """Validate that all timeframes have sufficient data"""
        min_candles = {
            '15m': 1000,  # ~10 days minimum
            '1h': 500,    # ~20 days minimum
            '4h': 500,    # ~83 days minimum
            '1d': 200     # ~7 months minimum
        }
        
        for tf, min_count in min_candles.items():
            if tf not in data:
                print(f"   ❌ Missing {tf} data")
                return False
            
            if len(data[tf]) < min_count:
                print(f"   ❌ Insufficient {tf} data: {len(data[tf])} < {min_count}")
                return False
        
        return True
    
    def get_aligned_candle(
        self,
        candles: List[Dict],
        target_timestamp: datetime
    ) -> Dict[str, Any]:
        """
        Get the candle at or before target timestamp.
        
        Args:
            candles: List of candles for a timeframe
            target_timestamp: Target datetime
            
        Returns:
            Candle dict at or before timestamp
        """
        for i in range(len(candles) - 1, -1, -1):
            candle_time = datetime.fromtimestamp(candles[i]['timestamp'] / 1000)
            if candle_time <= target_timestamp:
                return candles[i]
        
        return candles[0] if candles else {}
    
    def find_aligned_index(
        self,
        candles: List[Dict],
        target_timestamp: datetime
    ) -> int:
        """
        Find index of candle at or before target timestamp.
        
        Args:
            candles: List of candles
            target_timestamp: Target datetime
            
        Returns:
            Index of aligned candle
        """
        for i in range(len(candles) - 1, -1, -1):
            candle_time = datetime.fromtimestamp(candles[i]['timestamp'] / 1000)
            if candle_time <= target_timestamp:
                return i
        
        return 0


def main():
    """Test the multi-timeframe fetcher"""
    print("\n" + "="*70)
    print("TESTING MULTI-TIMEFRAME DATA FETCHER")
    print("="*70)
    
    fetcher = MultiTimeframeDataFetcher()
    
    # Fetch BTC data
    btc_data = fetcher.fetch_all_timeframes('BTC', start_date='2024-01-01')
    
    if btc_data:
        print("📈 Data Summary:")
        for tf in ['15m', '1h', '4h', '1d']:
            candles = btc_data[tf]
            print(f"   {tf}: {len(candles):,} candles")
            print(f"      First: {candles[0]['time']}")
            print(f"      Last:  {candles[-1]['time']}")
            print(f"      Price range: ${candles[0]['close']:.2f} - ${candles[-1]['close']:.2f}\n")
        
        print("✅ Multi-timeframe fetcher working correctly!")
    else:
        print("❌ Failed to fetch data")


if __name__ == "__main__":
    main()
