"""
Vectorized Indicator Calculations - TRUE O(n) performance
Uses incremental/rolling calculations, not slice-and-recalculate
"""
import numpy as np
from typing import List, Dict, Tuple


class VectorizedIndicators:
    """Calculate indicators in O(n) time using vectorization and incremental updates"""
    
    @staticmethod
    def calculate_ema_array(values: np.ndarray, period: int) -> np.ndarray:
        """
        Calculate EMA for entire array in O(n) time
        Returns array of same length as input
        """
        ema = np.zeros(len(values))
        multiplier = 2.0 / (period + 1)
        
        # Initialize with SMA
        ema[period-1] = np.mean(values[:period])
        
        # Incremental EMA calculation
        for i in range(period, len(values)):
            ema[i] = (values[i] * multiplier) + (ema[i-1] * (1 - multiplier))
        
        return ema
    
    @staticmethod
    def calculate_atr_array(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> np.ndarray:
        """
        Calculate ATR for entire array in O(n) time
        """
        n = len(highs)
        atr = np.zeros(n)
        
        # Calculate true ranges
        tr = np.zeros(n)
        for i in range(1, n):
            tr[i] = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i-1]),
                abs(lows[i] - closes[i-1])
            )
        
        # Initialize with SMA of TR
        if n > period:
            atr[period] = np.mean(tr[1:period+1])
            
            # Incremental ATR (Wilder's smoothing)
            for i in range(period+1, n):
                atr[i] = ((atr[i-1] * (period - 1)) + tr[i]) / period
        
        return atr
    
    @staticmethod
    def calculate_rsi_array(closes: np.ndarray, period: int = 14) -> np.ndarray:
        """
        Calculate RSI for entire array in O(n) time
        """
        n = len(closes)
        rsi = np.zeros(n)
        
        # Calculate price changes
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        if n > period:
            # Initial averages
            avg_gain = np.mean(gains[:period])
            avg_loss = np.mean(losses[:period])
            
            # Calculate RSI incrementally
            for i in range(period, n-1):
                avg_gain = ((avg_gain * (period - 1)) + gains[i]) / period
                avg_loss = ((avg_loss * (period - 1)) + losses[i]) / period
                
                if avg_loss == 0:
                    rsi[i+1] = 100
                else:
                    rs = avg_gain / avg_loss
                    rsi[i+1] = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def calculate_macd_array(closes: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Calculate MACD, signal, and histogram for entire array in O(n) time
        Returns: (macd_line, signal_line, histogram)
        """
        # Calculate EMAs
        ema_fast = VectorizedIndicators.calculate_ema_array(closes, fast)
        ema_slow = VectorizedIndicators.calculate_ema_array(closes, slow)
        
        # MACD line
        macd_line = ema_fast - ema_slow
        
        # Signal line (EMA of MACD)
        # Start from where we have valid MACD values
        signal_line = np.zeros(len(closes))
        if len(macd_line) > slow + signal:
            macd_for_signal = macd_line[slow:]
            signal_ema = VectorizedIndicators.calculate_ema_array(macd_for_signal, signal)
            signal_line[slow:] = signal_ema
        
        # Histogram
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    @staticmethod
    def calculate_adx_array(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> np.ndarray:
        """
        Calculate ADX for entire array in O(n) time
        Simplified but accurate directional movement calculation
        """
        n = len(highs)
        adx = np.zeros(n)
        
        if n < period + 1:
            return adx
        
        # Calculate directional movements
        plus_dm = np.zeros(n)
        minus_dm = np.zeros(n)
        
        for i in range(1, n):
            up_move = highs[i] - highs[i-1]
            down_move = lows[i-1] - lows[i]
            
            if up_move > down_move and up_move > 0:
                plus_dm[i] = up_move
            if down_move > up_move and down_move > 0:
                minus_dm[i] = down_move
        
        # Calculate ATR for normalization
        atr = VectorizedIndicators.calculate_atr_array(highs, lows, closes, period)
        
        # Calculate smoothed DM
        smoothed_plus_dm = np.zeros(n)
        smoothed_minus_dm = np.zeros(n)
        
        if n > period:
            smoothed_plus_dm[period] = np.sum(plus_dm[1:period+1])
            smoothed_minus_dm[period] = np.sum(minus_dm[1:period+1])
            
            for i in range(period+1, n):
                smoothed_plus_dm[i] = smoothed_plus_dm[i-1] - (smoothed_plus_dm[i-1] / period) + plus_dm[i]
                smoothed_minus_dm[i] = smoothed_minus_dm[i-1] - (smoothed_minus_dm[i-1] / period) + minus_dm[i]
            
            # Calculate DI+ and DI-
            di_plus = np.zeros(n)
            di_minus = np.zeros(n)
            
            for i in range(period, n):
                if atr[i] > 0:
                    di_plus[i] = (smoothed_plus_dm[i] / atr[i]) * 100
                    di_minus[i] = (smoothed_minus_dm[i] / atr[i]) * 100
            
            # Calculate DX
            dx = np.zeros(n)
            for i in range(period, n):
                di_sum = di_plus[i] + di_minus[i]
                if di_sum > 0:
                    dx[i] = abs(di_plus[i] - di_minus[i]) / di_sum * 100
            
            # Calculate ADX (smoothed DX)
            if n > period * 2:
                adx[period * 2] = np.mean(dx[period:period*2])
                for i in range(period*2 + 1, n):
                    adx[i] = ((adx[i-1] * (period - 1)) + dx[i]) / period
        
        return adx
    
    @staticmethod
    def precompute_all_indicators(candles: List[Dict], config: Dict) -> Dict[str, np.ndarray]:
        """
        Pre-compute ALL indicators ONCE in O(n) time
        Returns dictionary of numpy arrays
        """
        n = len(candles)
        
        # Extract OHLCV as numpy arrays
        closes = np.array([c['close'] for c in candles])
        highs = np.array([c['high'] for c in candles])
        lows = np.array([c['low'] for c in candles])
        volumes = np.array([c['volume'] for c in candles])
        
        # Calculate all indicators in O(n) time
        atr = VectorizedIndicators.calculate_atr_array(highs, lows, closes, config['atr_periods'])
        ema_fast = VectorizedIndicators.calculate_ema_array(closes, config['ema_fast'])
        ema_slow = VectorizedIndicators.calculate_ema_array(closes, config['ema_slow'])
        rsi = VectorizedIndicators.calculate_rsi_array(closes, config['rsi_period'])
        macd, macd_signal, macd_hist = VectorizedIndicators.calculate_macd_array(
            closes, config['macd_fast'], config['macd_slow'], config['macd_signal'])
        adx = VectorizedIndicators.calculate_adx_array(highs, lows, closes, 14)
        
        # Calculate volume average
        volume_sma = np.zeros(n)
        vol_period = 20
        for i in range(vol_period, n):
            volume_sma[i] = np.mean(volumes[i-vol_period:i])
        
        return {
            'price': closes,
            'high': highs,
            'low': lows,
            'volume': volumes,
            'atr': atr,
            'ema_fast': ema_fast,
            'ema_slow': ema_slow,
            'rsi': rsi,
            'macd': macd,
            'macd_signal': macd_signal,
            'macd_histogram': macd_hist,
            'adx': adx,
            'volume_sma': volume_sma
        }
    
    @staticmethod
    def get_indicators_at_index(arrays: Dict[str, np.ndarray], index: int) -> Dict:
        """
        Get indicator values at specific index
        O(1) lookup
        """
        if index < 0 or index >= len(arrays['price']):
            return {}
        
        return {
            'price': float(arrays['price'][index]),
            'high': float(arrays['high'][index]),
            'low': float(arrays['low'][index]),
            'volume': float(arrays['volume'][index]),
            'atr': float(arrays['atr'][index]),
            'ema_fast': float(arrays['ema_fast'][index]),
            'ema_slow': float(arrays['ema_slow'][index]),
            'rsi': float(arrays['rsi'][index]),
            # MACD as nested dict to match validator expectations
            'macd': {
                'macd': float(arrays['macd'][index]),
                'signal': float(arrays['macd_signal'][index]),
                'histogram': float(arrays['macd_histogram'][index])
            },
            'adx': float(arrays['adx'][index]),
            'volume_sma': float(arrays['volume_sma'][index])
        }
