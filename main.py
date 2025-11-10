"""
Put-Call Parity Arbitrage Detector - Main Entry Point

Author: Harsha Devaraconda
Description: Real-time option arbitrage detection using put-call parity

This system:
1. Validates user-selected stock tickers
2. Monitors option chains in real-time
3. Detects put-call parity violations
4. Reports arbitrage opportunities
"""

import sys
import os
import schwabdev
import dotenv
from typing import Tuple, Optional

# Ensure imports work from src directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load_client() -> schwabdev.Client:
    """Load and initialize the Schwab API client."""
    dotenv.load_dotenv()

    app_key = os.getenv('SCHWAB_APP_KEY')
    app_secret = os.getenv('SCHWAB_SECRET')

    if not app_key or not app_secret:
        raise ValueError("Missing SCHWAB_APP_KEY or SCHWAB_SECRET in .env file")

    client = schwabdev.Client(app_key, app_secret)
    return client


def get_user_ticker() -> str:
    """Prompt user for a stock ticker symbol."""
    print("\n" + "=" * 70)
    print("PUT-CALL PARITY ARBITRAGE DETECTOR")
    print("=" * 70)

    ticker = input("\nEnter stock ticker symbol (e.g., AAPL, TSLA, SPY): ").strip().upper()

    if not ticker:
        raise ValueError("Ticker cannot be empty")

    if not ticker.replace('$', '').replace('.', '').isalnum():
        raise ValueError(f"Invalid ticker format: {ticker}")

    return ticker


def validate_ticker(client: schwabdev.Client, ticker: str) -> Tuple[bool, str]:
    """Validate that a ticker exists."""
    print(f"\nValidating ticker {ticker}...")

    try:
        response = client.quote(ticker)

        if response.status_code == 200:
            data = response.json()

            if ticker in data or ticker.replace('$', '') in data:
                quote_data = data.get(ticker) or data.get(ticker.replace('$', ''))

                last_price = quote_data.get('quote', {}).get('lastPrice', 0)
                description = quote_data.get('quote', {}).get('description', 'N/A')

                print(f"✓ Ticker found: {description}")
                print(f"  Current Price: ${last_price:.2f}")

                return True, "Ticker is valid"
            else:
                return False, f"Ticker {ticker} not found in response"

        elif response.status_code == 404:
            return False, f"Ticker {ticker} not found"
        else:
            return False, f"Client error: {response.status_code}"

    except Exception as e:
        return False, f"Error validating ticker: {str(e)}"


def check_options_available(client: schwabdev.Client, ticker: str) -> Tuple[bool, str]:
    """Check if a ticker has options available."""
    print(f"\nChecking if {ticker} has options available...")

    try:
        response = client.option_chains(
            symbol=ticker,
            contractType="ALL",
            includeUnderlyingQuote=True,
            strikeCount=1,
            range="NTM"
        )

        if response.status_code == 200:
            data = response.json()

            call_map = data.get('callExpDateMap', {})
            put_map = data.get('putExpDateMap', {})

            if not call_map and not put_map:
                return False, f"No options found for {ticker}"

            num_expirations = len(call_map)
            underlying_price = data.get('underlying', {}).get('last', 0)

            print(f"✓ Options available!")
            print(f"  Underlying Price: ${underlying_price:.2f}")
            print(f"  Number of Expiration Dates: {num_expirations}")

            return True, "Options are available"

        elif response.status_code == 400:
            return False, f"No options available for {ticker}"
        else:
            return False, f"API error: {response.status_code}"

    except Exception as e:
        return False, f"Error checking options: {str(e)}"


def confirm_start(ticker: str) -> bool:
    """Ask user to confirm they want to start monitoring."""
    print("\n" + "=" * 70)
    print("READY TO START MONITORING")
    print("=" * 70)
    print(f"\nTicker: {ticker}")
    print("Duration: 5 minutes")
    print("Polling Interval: 1 minute (5 data points)")
    print("Detection: Put-Call Parity Arbitrage")

    response = input("\nStart monitoring? (y/n): ").strip().lower()
    return response in ['y', 'yes']


def main():
    """Main entry point for the arbitrage detector."""
    try:
        print("Initializing Schwab API client...")
        client = load_client()
        print("✓ Client initialized")

        ticker = get_user_ticker()

        is_valid, message = validate_ticker(client, ticker)
        if not is_valid:
            print(f"\n✗ Error: {message}")
            print("Please check the ticker symbol and try again.")
            return

        has_options, message = check_options_available(client, ticker)
        if not has_options:
            print(f"\n✗ Error: {message}")
            print(f"The ticker {ticker} does not have options available.")
            print("Please try a different ticker (e.g., AAPL, TSLA, SPY, MSFT)")
            return

        if not confirm_start(ticker):
            print("\nMonitoring cancelled.")
            return

        from src.api.monitor import run_monitoring_loop

        print("\n" + "=" * 70)
        print("STARTING ARBITRAGE MONITORING")
        print("=" * 70)

        run_monitoring_loop(client, ticker)

        print("\n" + "=" * 70)
        print("MONITORING COMPLETE")
        print("=" * 70)

    except KeyboardInterrupt:
        print("\n\nMonitoring interrupted by user.")
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
