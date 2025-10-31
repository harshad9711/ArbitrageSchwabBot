"""
Option Chain Parser
Parses Schwab API option chain responses and matches call/put pairs
"""

from typing import Dict, List, Tuple, Any


def parse_option_chain(api_response: Dict) -> Dict[str, Any]:
    """
    Parse the option chain API response and extract key information.

    Args:
        api_response: Raw JSON response from client.option_chains()

    Returns:
        Dictionary containing:
        - underlying_price: Current stock price
        - underlying_symbol: Stock ticker
        - interest_rate: Risk-free rate from API
        - option_pairs: List of matched call/put pairs
    """
    underlying = api_response.get('underlying', {})
    underlying_price = underlying.get('last', 0)
    underlying_symbol = api_response.get('symbol', '')
    interest_rate = api_response.get('interestRate', 0.05)  # Default to 5% if not provided

    call_map = api_response.get('callExpDateMap', {})
    put_map = api_response.get('putExpDateMap', {})

    option_pairs = match_call_put_pairs(call_map, put_map, underlying_price)

    return {
        'underlying_price': underlying_price,
        'underlying_symbol': underlying_symbol,
        'interest_rate': interest_rate,
        'option_pairs': option_pairs
    }


def match_call_put_pairs(call_map: Dict, put_map: Dict, underlying_price: float) -> List[Dict]:
    """
    Match call and put options with the same expiration date and strike price.

    Args:
        call_map: Dictionary of call options by expiration date and strike
        put_map: Dictionary of put options by expiration date and strike
        underlying_price: Current stock price

    Returns:
        List of dictionaries, each containing matched call/put pair data
    """
    matched_pairs = []

    for exp_date, call_strikes in call_map.items():
        if exp_date not in put_map:
            continue

        put_strikes = put_map[exp_date]

        for strike_str, call_options in call_strikes.items():
            if strike_str not in put_strikes:
                continue

            call_option = call_options[0]
            put_option = put_strikes[strike_str][0]

            pair_data = {
                'expiration_date': exp_date,
                'strike_price': call_option.get('strikePrice', 0),
                'days_to_expiration': call_option.get('daysToExpiration', 0),
                'underlying_price': underlying_price,

                'call_bid': call_option.get('bid', 0),
                'call_ask': call_option.get('ask', 0),
                'call_mark': call_option.get('mark', 0),
                'call_symbol': call_option.get('symbol', ''),

                'put_bid': put_option.get('bid', 0),
                'put_ask': put_option.get('ask', 0),
                'put_mark': put_option.get('mark', 0),
                'put_symbol': put_option.get('symbol', ''),

                'call_volume': call_option.get('totalVolume', 0),
                'put_volume': put_option.get('totalVolume', 0),
                'call_open_interest': call_option.get('openInterest', 0),
                'put_open_interest': put_option.get('openInterest', 0),
            }

            matched_pairs.append(pair_data)

    return matched_pairs


def filter_liquid_options(option_pairs: List[Dict], min_volume: int = 10, min_open_interest: int = 50) -> List[Dict]:
    """
    Filter option pairs to only include liquid options with sufficient volume and open interest.

    Args:
        option_pairs: List of matched option pairs
        min_volume: Minimum total volume (call + put)
        min_open_interest: Minimum open interest (call + put)

    Returns:
        Filtered list of option pairs
    """
    filtered = []

    for pair in option_pairs:
        total_volume = pair['call_volume'] + pair['put_volume']
        total_open_interest = pair['call_open_interest'] + pair['put_open_interest']

        if total_volume >= min_volume and total_open_interest >= min_open_interest:
            filtered.append(pair)

    return filtered
