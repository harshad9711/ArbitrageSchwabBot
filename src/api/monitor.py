"""
Real-Time Arbitrage Monitoring

This file has functions that handle the continuous monitoring of option chains
and detection of arbitrage opportunities over a specified time period.
"""

import time
import schwabdev
from datetime import datetime
from typing import List, Dict
import sys
import os
from src.utils.option_parser import parse_option_chain
from src.strategies.arbitrage_detector import scan_for_arbitrage, analyze_strike_distribution

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class ArbitrageMonitor:

    def __init__(self, client: schwabdev.Client, ticker: str):
        """
        Initialize the arbitrage monitor.

        Args:
            client: Schwab API client
            ticker: Stock ticker symbol to monitor
        """
        self.client = client
        self.ticker = ticker
        self.opportunities_history = []
        self.scan_count = 0

    def fetch_option_chain(self) -> dict:
        """
        Get the current option chain for the ticker.

        Returns:
            Parsed option chain data
        """
        response = self.client.option_chains(
            symbol=self.ticker,
            contractType="ALL",
            includeUnderlyingQuote=True,
            strikeCount=10, # SEE IF I WANT TO GIVE USER THE CHANCE TO MAKE THIS THEIR OWN SETTING
            range="ALL"
        )

        if response.status_code != 200:
            raise Exception(f"API error: {response.status_code}")

        data = response.json()
        return parse_option_chain(data)

    def scan_for_opportunities(self, parsed_data: dict, threshold: float = 0.50) -> List[Dict]:
        """
        Scan the option chain for arbitrage opportunities.

        Args:
            parsed_data: Parsed option chain data
            threshold: Minimum difference to consider as arbitrage --> look

        Returns:
            List of arbitrage opportunities
        """
        opportunities = scan_for_arbitrage(
            option_pairs=parsed_data['option_pairs'],
            interest_rate=parsed_data['interest_rate'],
            threshold=threshold,
            min_days_to_expiration=1,
            max_days_to_expiration=60
        )

        return opportunities

    def display_scan_results(self, scan_number: int, timestamp: str, parsed_data: dict, opportunities: List[Dict]):
        """
        Display the results of a single scan.

        Args:
            scan_number: Sequential scan number
            timestamp: Time of the scan
            parsed_data: Parsed option chain data
            opportunities: List of opportunities found
        """
        print(f"\n{'=' * 70}")
        print(f"SCAN #{scan_number} - {timestamp}")
        print(f"{'=' * 70}")
        print(f"Symbol: {parsed_data['underlying_symbol']}")
        print(f"Current Price: ${parsed_data['underlying_price']:.2f}")
        print(f"Option Pairs Analyzed: {len(parsed_data['option_pairs'])}")
        print(f"Arbitrage Opportunities Found: {len(opportunities)}")

        if opportunities:
            print(f"\nTop Opportunities:")
            for i, opp in enumerate(sorted(opportunities, key=lambda x: x['abs_difference'], reverse=True)[:3], 1):
                print(f"\n  #{i}: Strike ${opp['strike_price']:.2f}, {opp['days_to_expiration']} days")
                print(f"      Difference: ${opp['abs_difference']:.4f} ({opp['percent_difference']:.4f}%)")
                print(f"      Type: {opp['arbitrage_type']}")
        else:
            print("\n  No arbitrage opportunities above threshold.")

    def add_to_history(self, timestamp: str, stock_price: float,opportunities: List[Dict]):
        """
        Add scan results to history for later analysis.

        Args:
            timestamp: Time of the scan
            stock_price: Stock price at scan time
            opportunities: List of opportunities found
        """
        self.opportunities_history.append({
            'timestamp': timestamp,
            'stock_price': stock_price,
            'num_opportunities': len(opportunities),
            'opportunities': opportunities
        })

    def generate_summary(self):
        """
        Generate and display a summary of all monitoring activity.
        """
        print("\n" + "=" * 70)
        print("MONITORING SESSION SUMMARY")
        print("=" * 70)

        print(f"\nTicker: {self.ticker}")
        print(f"Total Scans: {self.scan_count}")
        print(f"Duration: 5 minutes")

        all_opportunities = []
        for scan in self.opportunities_history:
            all_opportunities.extend(scan['opportunities'])

        print(f"\nTotal Opportunities Detected: {len(all_opportunities)}")

        if all_opportunities:
            print("\n" + "-" * 70)
            print("STRIKE PRICE ANALYSIS")
            print("-" * 70)

            analysis = analyze_strike_distribution(all_opportunities)

            print(f"\nStrikes with Arbitrage Opportunities:")
            for strike, count in sorted(analysis['strike_frequency'].items(), key=lambda x: x[1], reverse=True):
                avg_diff = analysis['avg_difference_by_strike'][strike]
                print(f"  ${strike:.2f}: {count} opportunities (avg diff: ${avg_diff:.4f})")

            if analysis['most_common_strike']:
                print(f"\nMost Common Strike: ${analysis['most_common_strike']:.2f}")

            print("\n" + "-" * 70)
            print("TIMELINE")
            print("-" * 70)
            for i, scan in enumerate(self.opportunities_history, 1):
                print(f"\nScan {i} ({scan['timestamp']}):")
                print(f"  Stock Price: ${scan['stock_price']:.2f}")
                print(f"  Opportunities: {scan['num_opportunities']}")
        else:
            print("\n✓ No arbitrage opportunities detected during monitoring period.")
            print("  This indicates an efficient market with proper option pricing.")

        print("\n" + "=" * 70)


def run_monitoring_loop(client: schwabdev.Client, ticker: str, duration_minutes: int = 5,
                        poll_interval_seconds: int = 60, threshold: float = 0.50):
    """
    Run the main monitoring loop for arbitrage detection.

    Args:
        client: Schwab API client
        ticker: Stock ticker to monitor
        duration_minutes: Total monitoring duration in minutes
        poll_interval_seconds: Time between polls in seconds
        threshold: Arbitrage detection threshold
    """
    monitor = ArbitrageMonitor(client, ticker)
    num_scans = duration_minutes

    print(f"\nMonitoring {ticker} for {duration_minutes} minutes...")
    print(f"Polling every {poll_interval_seconds} seconds ({num_scans} total scans)")
    print(f"Arbitrage threshold: ${threshold:.2f}")
    print("\nPress Ctrl+C to stop early.\n")

    try:
        for i in range(1, num_scans + 1):
            timestamp = datetime.now().strftime("%H:%M:%S")

            try:
                parsed_data = monitor.fetch_option_chain()
                opportunities = monitor.scan_for_opportunities(parsed_data, threshold)

                monitor.display_scan_results(i, timestamp, parsed_data, opportunities)

                monitor.add_to_history(
                    timestamp=timestamp,
                    stock_price=parsed_data['underlying_price'],
                    opportunities=opportunities
                )

                monitor.scan_count += 1

            except Exception as e:
                print(f"\n✗ Error during scan #{i}: {str(e)}")
                continue

            if i < num_scans:
                print(f"\nWaiting {poll_interval_seconds} seconds until next scan...")
                time.sleep(poll_interval_seconds)

        monitor.generate_summary()

    except KeyboardInterrupt:
        print("\n\nMonitoring stopped by user.")
        if monitor.scan_count > 0:
            monitor.generate_summary()