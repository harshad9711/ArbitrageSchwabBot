"""
Arbitrage Detector

Business logic for detecting and analyzing put-call parity arbitrage opportunities.
Uses the parity_calculator module for mathematical calculations.
"""

from typing import Dict, List, Tuple
from .put_call_parity_calculator import (calculate_put_call_parity_european, days_to_years, percentage_to_decimal)


def detect_arbitrage(option_pair: Dict, interest_rate: float, threshold: float = 0.50) -> Tuple[bool, Dict]:
    """
    Detect if an arbitrage opportunity exists for a given option pair.

    Args:
        option_pair: Dictionary containing matched call/put data from parser
        interest_rate: Annual risk-free interest rate (as percentage or decimal)
        threshold: Minimum absolute difference to consider as arbitrage (in dollars)

    Returns:
        Tuple of (is_arbitrage, arbitrage_data):
        - is_arbitrage: Boolean indicating if arbitrage exists
        - arbitrage_data: Dictionary with detailed arbitrage information
    """
    call_price = option_pair['call_mark']
    put_price = option_pair['put_mark']
    stock_price = option_pair['underlying_price']
    strike_price = option_pair['strike_price']
    days_to_expiration = option_pair['days_to_expiration']

    time_to_expiration = days_to_years(days_to_expiration)

    interest_rate = percentage_to_decimal(interest_rate)

    parity_calc = calculate_put_call_parity_european(
        call_price=call_price,
        put_price=put_price,
        stock_price=stock_price,
        strike_price=strike_price,
        risk_free_rate=interest_rate,
        time_to_expiration=time_to_expiration
    )

    is_arbitrage = parity_calc['abs_difference'] >= threshold

    arbitrage_data = {
        'strike_price': strike_price,
        'expiration_date': option_pair['expiration_date'],
        'days_to_expiration': days_to_expiration,
        'call_price': call_price,
        'put_price': put_price,
        'stock_price': stock_price,
        'call_symbol': option_pair['call_symbol'],
        'put_symbol': option_pair['put_symbol'],
        **parity_calc,
        'is_arbitrage': is_arbitrage,
        'arbitrage_type': determine_arbitrage_type(parity_calc['parity_difference']) if is_arbitrage else None
    }

    return is_arbitrage, arbitrage_data


def determine_arbitrage_type(parity_difference: float) -> str:
    """
    Determine the type of arbitrage based on parity difference.

    If parity_difference > 0: Call is overpriced or put is underpriced
      Strategy: Sell call, buy put, buy stock, borrow K*e^(-r*t)

    If parity_difference < 0: Call is underpriced or put is overpriced
      Strategy: Buy call, sell put, short stock, lend K*e^(-r*t)

    Args:
        parity_difference: The difference between left and right side of parity equation

    Returns:
        String describing the arbitrage type
    """
    if parity_difference > 0:
        # C - P > S - K*e^(-r*t)
        # Call is overpriced or put is underpriced
        return "SYNTHETIC_LONG_ARBITRAGE"
    else:
        # C - P < S - K*e^(-r*t)
        # Call is underpriced or put is overpriced
        return "SYNTHETIC_SHORT_ARBITRAGE"


def scan_for_arbitrage(
        option_pairs: List[Dict],
        interest_rate: float,
        threshold: float = 0.50,
        min_days_to_expiration: int = 1,
        max_days_to_expiration: int = 60
) -> List[Dict]:
    """
    Scan through all option pairs and identify arbitrage opportunities.

    Args:
        option_pairs: List of matched option pairs from parser
        interest_rate: Annual risk-free interest rate (as percentage or decimal)
        threshold: Minimum difference to consider as arbitrage (in dollars)
        min_days_to_expiration: Minimum days to expiration to consider
        max_days_to_expiration: Maximum days to expiration to consider

    Returns:
        List of dictionaries containing arbitrage opportunities
    """
    arbitrage_opportunities = []

    for pair in option_pairs:
        days = pair['days_to_expiration']
        if days < min_days_to_expiration or days > max_days_to_expiration:
            continue

        if pair['call_mark'] <= 0 or pair['put_mark'] <= 0:
            continue

        is_arb, arb_data = detect_arbitrage(pair, interest_rate, threshold)

        if is_arb:
            arbitrage_opportunities.append(arb_data)

    return arbitrage_opportunities

"""
def filter_by_liquidity(arbitrage_opportunities: List[Dict], min_call_volume: int = 10, min_put_volume: int = 10) -> List[Dict]:
    
    Filter arbitrage opportunities by liquidity requirements.

    In practice, you want arbitrage opportunities that are actually tradeable.
    Low volume options may have wide bid-ask spreads that eliminate the arbitrage.

    Args:
        arbitrage_opportunities: List of detected arbitrage opportunities
        min_call_volume: Minimum call option volume
        min_put_volume: Minimum put option volume

    Returns:
        Filtered list of liquid arbitrage opportunities
    # Note: This function requires volume data in the arbitrage_data
    # Currently our data structure doesn't include volume in arbitrage_data
    # This is a placeholder for future enhancement
    return arbitrage_opportunities
"""


def calculate_potential_profit(arbitrage_data: Dict, contracts: int = 1) -> Dict[str, float]:
    """
    Calculate potential profit from an arbitrage opportunity.

    IMPORTANT: This is a simplified calculation and doesn't account for:
    - Transaction costs (commissions, fees)
    - Bid-ask spreads (slippage)
    - Execution risk (may not get filled at mark price)
    - Margin requirements
    - Borrowing costs for stock

    Args:
        arbitrage_data: Dictionary containing arbitrage information
        contracts: Number of option contracts (1 contract = 100 shares)

    Returns:
        Dictionary with profit calculations
    """
    shares_per_contract = 100
    total_shares = contracts * shares_per_contract

    profit_per_share = abs(arbitrage_data['parity_difference'])
    total_profit = profit_per_share * total_shares

    # Estimate capital required (simplified)
    # For the synthetic long arbitrage: need to buy stock
    # For the synthetic short arbitrage: receive cash from shorting stock
    # Use stock price * shares as a rough estimate
    capital_required = arbitrage_data['stock_price'] * total_shares

    return_on_capital = (total_profit / capital_required * 100) if capital_required > 0 else 0

    return {
        'contracts': contracts,
        'total_shares': total_shares,
        'profit_per_share': profit_per_share,
        'total_profit': total_profit,
        'capital_required': capital_required,
        'return_on_capital': return_on_capital
    }


def analyze_strike_distribution(arbitrage_opportunities: List[Dict]) -> Dict[str, any]:
    """
    Analyze which strike prices have the most arbitrage opportunities.

    This helps answer: "Are arbitrage opportunities more common at certain strikes?"

    Args:
        arbitrage_opportunities: List of detected arbitrage opportunities

    Returns:
        Dictionary with strike price analysis
    """
    if not arbitrage_opportunities:
        return {
            'total_opportunities': 0,
            'strike_frequency': {},
            'most_common_strike': None,
            'avg_difference_by_strike': {}
        }

    strike_frequency = {}
    strike_differences = {}

    for opp in arbitrage_opportunities:
        strike = opp['strike_price']
        strike_frequency[strike] = strike_frequency.get(strike, 0) + 1

        if strike not in strike_differences:
            strike_differences[strike] = []
        strike_differences[strike].append(opp['abs_difference'])

    avg_difference_by_strike = {
        strike: sum(diffs) / len(diffs)
        for strike, diffs in strike_differences.items()
    }

    most_common_strike = max(strike_frequency, key=strike_frequency.get) if strike_frequency else None

    return {
        'total_opportunities': len(arbitrage_opportunities),
        'strike_frequency': strike_frequency,
        'most_common_strike': most_common_strike,
        'avg_difference_by_strike': avg_difference_by_strike
    }
