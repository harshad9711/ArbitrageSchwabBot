"""
Put-Call Parity Calculator

Pure mathematical calculations for put-call parity.
This module contains the core formula implementations without any business logic.

Put-Call Parity Formula: C - P = S - K * e^(-r*t)

Where:
- C = Call option price
- P = Put option price
- S = Current stock price
- K = Strike price
- r = Risk-free interest rate (as decimal, e.g., 0.05 for 5%)
- t = Time to expiration (in years)
"""

import math
from typing import Dict


def calculate_put_call_parity_american(
        call_price: float,
        put_price: float,
        stock_price: float,
        strike_price: float,
        risk_free_rate: float,
        time_to_expiration: float
) -> Dict[str, float]:
    """
    Calculate put-call parity components and differences for american options.

    This function performs the core put-call parity calculation:
    - Inner portion: C - P (actual difference between call and put)
    - Left side: S - K (the difference between the stock price and strike price of contracts)
    - Right side: S - K*e^(-r*t) (theoretical difference based on parity)

    :param call_price: Call option price (typically the mark/mid price)
    :param put_price: Put option price (typically the mark/mid price)
    :param stock_price: Current underlying stock price
    :param strike_price: Option strike price
    :param risk_free_rate: Annual risk-free interest rate (as decimal, e.g., 0.05)
    :param time_to_expiration: Time to expiration in years (days/365)
    :return: Dictionaru that maps strings to floats denoting each part of the inequality expression.
    """
    # Calculate middle portion of inequality: C - P
    middle_portion = call_price - put_price

    # Calculate right side: S - K * e^(-r*t)
    # This is what the difference SHOULD be according to put-call parity
    discount_factor = math.exp(-risk_free_rate * time_to_expiration)
    present_value_strike = strike_price * discount_factor
    right_side = stock_price - present_value_strike

    # Calculate left side: S - K
    left_side = stock_price - strike_price
    percent_difference = 0

    if middle_portion < left_side:
        # Calculate the difference (potential arbitrage opportunity)
        # If this is significantly non-zero, parity is violated
        parity_difference = left_side - middle_portion
        abs_difference = abs(parity_difference)

        # Calculate percentage difference relative to stock price
        # This helps normalize the difference across different stock prices
        percent_difference = (abs_difference / stock_price) * 100 if stock_price > 0 else 0

    elif middle_portion > right_side:
        parity_difference = middle_portion - right_side
        abs_difference = abs(parity_difference)
        percent_difference = (abs_difference / stock_price) * 100 if stock_price > 0 else 0

    return {
        'left_side': left_side,
        'right_side': right_side,
        'middle_portion': middle_portion,
        'parity_difference': parity_difference,
        'abs_difference': abs_difference,
        'percent_difference': percent_difference
    }


def calculate_put_call_parity_european(
        call_price: float,
        put_price: float,
        stock_price: float,
        strike_price: float,
        risk_free_rate: float,
        time_to_expiration: float
) -> Dict[str, float]:
    """
    Calculate put-call parity components and differences.

    This function performs the core put-call parity calculation:
    - Left side: C - P (actual difference between call and put)
    - Right side: S - K*e^(-r*t) (theoretical difference based on parity)

    Args:
        call_price: Call option price (typically the mark/mid price)
        put_price: Put option price (typically the mark/mid price)
        stock_price: Current underlying stock price
        strike_price: Option strike price
        risk_free_rate: Annual risk-free interest rate (as decimal, e.g., 0.05)
        time_to_expiration: Time to expiration in years (days/365)

    Returns:
        Dictionary containing:
        - left_side: C - P (actual call-put difference)
        - right_side: S - K * e^(-r*t) (theoretical difference)
        - parity_difference: left_side - right_side (deviation from parity)
        - abs_difference: Absolute value of parity_difference
        - percent_difference: Percentage difference relative to stock price
    """
    # Calculate left side: C - P
    # This is the actual difference between call and put prices in the market
    left_side = call_price - put_price

    # Calculate right side: S - K * e^(-r*t)
    # This is what the difference SHOULD be according to put-call parity
    discount_factor = math.exp(-risk_free_rate * time_to_expiration)
    present_value_strike = strike_price * discount_factor
    right_side = stock_price - present_value_strike

    # Calculate the difference (potential arbitrage opportunity)
    # If this is significantly non-zero, parity is violated
    parity_difference = left_side - right_side
    abs_difference = abs(parity_difference)

    # Calculate percentage difference relative to stock price
    # This helps normalize the difference across different stock prices
    percent_difference = (abs_difference / stock_price) * 100 if stock_price > 0 else 0

    return {
        'left_side': left_side,
        'right_side': right_side,
        'parity_difference': parity_difference,
        'abs_difference': abs_difference,
        'percent_difference': percent_difference
    }




def calculate_discount_factor(risk_free_rate: float, time_to_expiration: float) -> float:
    """
    Calculate the present value discount factor.

    Args:
        risk_free_rate: Annual risk-free interest rate (as decimal)
        time_to_expiration: Time to expiration in years

    Returns:
        Discount factor: e^(-r*t)
    """
    return math.exp(-risk_free_rate * time_to_expiration)


def calculate_present_value_strike(strike_price: float, risk_free_rate: float, time_to_expiration: float) -> float:
    """
    Calculate the present value of the strike price.

    Args:
        strike_price: Option strike price
        risk_free_rate: Annual risk-free interest rate (as decimal)
        time_to_expiration: Time to expiration in years

    Returns:
        Present value of strike: K * e^(-r*t)
    """
    discount_factor = calculate_discount_factor(risk_free_rate, time_to_expiration)
    return strike_price * discount_factor


def days_to_years(days: int) -> float:
    """
    Convert days to years for time calculations.

    Args:
        days: Number of days

    Returns:
        Time in years (days / 365)
    """
    return days / 365.0


def percentage_to_decimal(percentage: float) -> float:
    """
    Convert percentage to decimal (e.g., 3.718% -> 0.03718).

    Args:
        percentage: Rate as percentage (e.g., 3.718)

    Returns:
        Rate as decimal (e.g., 0.03718)
    """
    return percentage / 100.0 if percentage > 1 else percentage
