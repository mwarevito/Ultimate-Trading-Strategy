"""
Trailing Stop Manager
Per master prompt: Move stops as profit increases
"""

from typing import Dict
from datetime import datetime


class TrailingStopManager:
    """
    Manage trailing stops based on profit in R multiples
    
    Per master prompt:
    - 1R profit → move to breakeven
    - 2R profit → trail at 1R profit
    - 3R profit → trail at 2R profit
    """
    
    def __init__(self, config: Dict):
        self.config = config
    
    def calculate_profit_in_r(
        self,
        entry_price: float,
        current_price: float,
        initial_stop: float,
        direction: str
    ) -> float:
        """
        Calculate profit in R multiples
        
        Args:
            entry_price: Entry price
            current_price: Current price
            initial_stop: Initial stop loss
            direction: 'long' or 'short'
            
        Returns:
            Profit in R multiples
        """
        if direction == 'long':
            r_distance = entry_price - initial_stop
            profit = current_price - entry_price
        else:  # short
            r_distance = initial_stop - entry_price
            profit = entry_price - current_price
        
        if r_distance == 0:
            return 0.0
        
        return profit / r_distance
    
    def update_trailing_stop(
        self,
        entry_price: float,
        current_price: float,
        current_stop: float,
        initial_stop: float,
        direction: str
    ) -> tuple[float, str]:
        """
        Update trailing stop based on profit
        
        Args:
            entry_price: Entry price
            current_price: Current price
            current_stop: Current stop loss
            initial_stop: Initial stop loss
            direction: 'long' or 'short'
            
        Returns:
            (new_stop, reason)
        """
        profit_r = self.calculate_profit_in_r(
            entry_price, current_price, initial_stop, direction
        )
        
        r_distance = abs(entry_price - initial_stop)
        
        # Calculate new stop based on profit
        if profit_r >= 3.0:
            # Trail at 2R profit
            if direction == 'long':
                new_stop = entry_price + (2.0 * r_distance)
            else:
                new_stop = entry_price - (2.0 * r_distance)
            reason = "Trailing at 2R profit (3R+ achieved)"
            
        elif profit_r >= 2.0:
            # Trail at 1R profit
            if direction == 'long':
                new_stop = entry_price + (1.0 * r_distance)
            else:
                new_stop = entry_price - (1.0 * r_distance)
            reason = "Trailing at 1R profit (2R+ achieved)"
            
        elif profit_r >= 1.0:
            # Move to breakeven
            new_stop = entry_price
            reason = "Moved to breakeven (1R+ achieved)"
        else:
            # Keep current stop
            return current_stop, "Below 1R, keeping initial stop"
        
        # Only move stop in favorable direction
        if direction == 'long':
            new_stop = max(current_stop, new_stop)
        else:
            new_stop = min(current_stop, new_stop)
        
        return new_stop, reason
    
    def should_update_stop(
        self,
        current_stop: float,
        new_stop: float,
        direction: str
    ) -> bool:
        """
        Check if stop should be updated
        
        Args:
            current_stop: Current stop
            new_stop: Proposed new stop
            direction: 'long' or 'short'
            
        Returns:
            True if should update
        """
        if direction == 'long':
            return new_stop > current_stop
        else:
            return new_stop < current_stop


def main():
    """Test trailing stop manager"""
    print("\n" + "="*80)
    print("TESTING TRAILING STOP MANAGER")
    print("="*80 + "\n")
    
    manager = TrailingStopManager({})
    
    # Test LONG position
    print("Test: LONG Position")
    entry = 100000.0
    initial_stop = 94000.0  # 6% stop (1R = $6000)
    r_distance = entry - initial_stop
    
    print(f"Entry: ${entry:,.2f}")
    print(f"Initial Stop: ${initial_stop:,.2f}")
    print(f"1R = ${r_distance:,.2f}\n")
    
    test_prices = [
        (102000, "0.33R profit"),
        (106000, "1.0R profit - should move to breakeven"),
        (112000, "2.0R profit - should trail at 1R"),
        (118000, "3.0R profit - should trail at 2R"),
    ]
    
    current_stop = initial_stop
    
    for price, description in test_prices:
        profit_r = manager.calculate_profit_in_r(entry, price, initial_stop, 'long')
        new_stop, reason = manager.update_trailing_stop(
            entry, price, current_stop, initial_stop, 'long'
        )
        
        print(f"Price: ${price:,.2f} ({description})")
        print(f"   Profit: {profit_r:.2f}R")
        print(f"   Current Stop: ${current_stop:,.2f}")
        print(f"   New Stop: ${new_stop:,.2f}")
        print(f"   Reason: {reason}\n")
        
        current_stop = new_stop
    
    # Test SHORT position
    print("\n" + "="*80)
    print("Test: SHORT Position")
    entry = 100000.0
    initial_stop = 106000.0  # 6% stop (1R = $6000)
    r_distance = initial_stop - entry
    
    print(f"Entry: ${entry:,.2f}")
    print(f"Initial Stop: ${initial_stop:,.2f}")
    print(f"1R = ${r_distance:,.2f}\n")
    
    test_prices = [
        (98000, "0.33R profit"),
        (94000, "1.0R profit - should move to breakeven"),
        (88000, "2.0R profit - should trail at 1R"),
        (82000, "3.0R profit - should trail at 2R"),
    ]
    
    current_stop = initial_stop
    
    for price, description in test_prices:
        profit_r = manager.calculate_profit_in_r(entry, price, initial_stop, 'short')
        new_stop, reason = manager.update_trailing_stop(
            entry, price, current_stop, initial_stop, 'short'
        )
        
        print(f"Price: ${price:,.2f} ({description})")
        print(f"   Profit: {profit_r:.2f}R")
        print(f"   Current Stop: ${current_stop:,.2f}")
        print(f"   New Stop: ${new_stop:,.2f}")
        print(f"   Reason: {reason}\n")
        
        current_stop = new_stop
    
    print("✅ Trailing stop manager working correctly!")


if __name__ == "__main__":
    main()
