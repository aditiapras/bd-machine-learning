"""
Run All Tests
Menjalankan semua backtest dan comparison tests
"""

import sys
import os
from datetime import datetime

# Import test scripts
from backtest_september import SeptemberBacktest
from compare_orders_september import OrderComparison


def print_header(title):
    """Print formatted header"""
    print("\n" + "="*80)
    print(title.center(80))
    print("="*80)


def main():
    """Run all tests"""
    start_time = datetime.now()
    
    print_header("BLADDER ML - COMPREHENSIVE TESTING SUITE")
    print(f"\nStarted at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    data_path = "Bladder Machine Learning - Complete.csv"
    
    # Check data file
    if not os.path.exists(data_path):
        print(f"\n❌ Error: Data file not found: {data_path}")
        return
    
    print(f"✓ Data file found: {data_path}")
    
    # Test 1: Backtest September
    print_header("TEST 1: BACKTEST SEPTEMBER 2025")
    print("Training with data until August, predicting September")
    print("Comparing predictions vs actual scrap")
    
    try:
        backtest = SeptemberBacktest(data_path)
        backtest.run_backtest()
        print("\n✓ Backtest completed successfully")
    except Exception as e:
        print(f"\n❌ Backtest failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Test 2: Order Comparison
    print_header("TEST 2: ORDER COMPARISON SEPTEMBER 2025")
    print("Comparing ML order recommendations vs actual orders")
    
    try:
        comparison = OrderComparison(data_path)
        comparison.run_comparison()
        print("\n✓ Order comparison completed successfully")
    except Exception as e:
        print(f"\n❌ Order comparison failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Summary
    end_time = datetime.now()
    duration = end_time - start_time
    
    print_header("TESTING SUITE COMPLETED")
    print(f"\nStarted: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Finished: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Duration: {duration}")
    
    print("\n" + "-"*80)
    print("RESULTS SUMMARY")
    print("-"*80)
    print("\nGenerated files:")
    print("  1. backtest_september_results_*.csv")
    print("  2. backtest_september_summary_*.txt")
    print("  3. order_comparison_september_*.csv")
    print("  4. order_comparison_report_*.txt")
    
    print("\nAll files are saved in the 'test/' directory")
    print("\nReview the .txt files for detailed analysis and insights.")
    
    print("\n" + "="*80)
    print("Thank you for using Bladder ML Testing Suite!".center(80))
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
