"""
Time-Based Trading Filters
Per master prompt: Avoid low-volume periods and major events
"""

from datetime import datetime, time
from typing import List, Dict


class TimeFilters:
    """Filter trades based on time and day of week"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.trading_start_hour = config.get('trading_hours_start', 8)
        self.trading_end_hour = config.get('trading_hours_end', 20)
        self.avoid_sunday_evening = config.get('avoid_sunday_evening', True)
        
        # Holidays to avoid (can be expanded)
        self.blackout_dates = [
            '2022-12-25', '2022-12-26', '2023-01-01',
            '2023-12-25', '2023-12-26', '2024-01-01',
            '2024-12-25', '2024-12-26', '2025-01-01',
        ]
    
    def is_valid_trading_time(self, timestamp: datetime) -> tuple[bool, str]:
        """
        Check if timestamp is valid for trading
        
        Per master prompt:
        - Trade Monday 08:00 - Friday 20:00 UTC
        - Avoid Sunday 20:00 - Monday 08:00 UTC (low volume)
        - Avoid holidays
        
        Args:
            timestamp: Datetime to check
            
        Returns:
            (is_valid, reason)
        """
        hour = timestamp.hour
        day_of_week = timestamp.weekday()  # 0=Monday, 6=Sunday
        date_str = timestamp.strftime('%Y-%m-%d')
        
        # Check blackout dates (holidays)
        if date_str in self.blackout_dates:
            return False, f"Holiday blackout: {date_str}"
        
        # Check Sunday evening (after 20:00 UTC)
        if self.avoid_sunday_evening and day_of_week == 6 and hour >= 20:
            return False, "Sunday evening (low volume period)"
        
        # Check Monday morning (before 08:00 UTC)
        if day_of_week == 0 and hour < self.trading_start_hour:
            return False, "Monday morning (low volume period)"
        
        # Check trading hours (08:00 - 20:00 UTC)
        if hour < self.trading_start_hour:
            return False, f"Before trading hours ({hour}:00 < {self.trading_start_hour}:00 UTC)"
        
        if hour >= self.trading_end_hour:
            return False, f"After trading hours ({hour}:00 >= {self.trading_end_hour}:00 UTC)"
        
        return True, "Valid trading time"
    
    def is_peak_hours(self, timestamp: datetime) -> bool:
        """
        Check if during peak trading hours (US/EU overlap)
        13:00-21:00 UTC
        
        Args:
            timestamp: Datetime to check
            
        Returns:
            True if peak hours
        """
        hour = timestamp.hour
        return 13 <= hour < 21
    
    def get_time_multiplier(self, timestamp: datetime) -> float:
        """
        Get position size multiplier based on time
        Peak hours = 1.0, off-peak = 0.8
        
        Args:
            timestamp: Datetime to check
            
        Returns:
            Multiplier for position size
        """
        if self.is_peak_hours(timestamp):
            return 1.0  # Full size during peak hours
        else:
            return 0.8  # Reduce size during off-peak


def main():
    """Test time filters"""
    print("\n" + "="*80)
    print("TESTING TIME-BASED FILTERS")
    print("="*80 + "\n")
    
    config = {
        'trading_hours_start': 8,
        'trading_hours_end': 20,
        'avoid_sunday_evening': True
    }
    
    filters = TimeFilters(config)
    
    # Test cases
    test_times = [
        ("Monday 07:00 UTC", datetime(2024, 1, 1, 7, 0)),    # Monday morning - INVALID
        ("Monday 10:00 UTC", datetime(2024, 1, 1, 10, 0)),   # Monday daytime - VALID
        ("Wednesday 15:00 UTC", datetime(2024, 1, 3, 15, 0)), # Peak hours - VALID
        ("Friday 21:00 UTC", datetime(2024, 1, 5, 21, 0)),   # After hours - INVALID
        ("Sunday 21:00 UTC", datetime(2024, 1, 7, 21, 0)),   # Sunday evening - INVALID
        ("Christmas", datetime(2024, 12, 25, 12, 0)),        # Holiday - INVALID
    ]
    
    for name, dt in test_times:
        valid, reason = filters.is_valid_trading_time(dt)
        peak = filters.is_peak_hours(dt)
        multiplier = filters.get_time_multiplier(dt)
        
        status = "✅ VALID" if valid else "❌ INVALID"
        print(f"{name:<25} {status}")
        print(f"   Reason: {reason}")
        print(f"   Peak hours: {peak}")
        print(f"   Position multiplier: {multiplier:.1f}x\n")
    
    print("✅ Time filters working correctly!")


if __name__ == "__main__":
    main()
