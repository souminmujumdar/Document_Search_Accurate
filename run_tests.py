#!/usr/bin/env python3
"""
Quick Test Script for Spare Parts Catalogue
Runs the 10 essential tests from the test plan
"""

import subprocess
import sys
from pathlib import Path

# PDF file path - UPDATE THIS to your actual PDF location
PDF_PATH = "Spare-Parts-Catalogue-of-1026e.pdf"

# Test cases from the test plan
TESTS = [
    ("Simple part number", "15261036AA", {}),
    ("Common component", "GASKET", {}),
    ("Assembly name", "CRANKCASE ASSY", {}),
    ("Case sensitive", "BEARING", {"--case-sensitive": True}),
    ("Whole word", "SHAFT", {"--whole-word": True}),
    ("Measurement spec", "M8X20", {}),
    ("Brand/model", "1026e", {}),
    ("High-frequency term", "SCREW", {}),
    ("Rare term", "THERMOSTAT", {}),
    ("Export test", "VALVE", {"--export": "test_results.json", "--stats": True}),
]

def run_test(test_name, keyword, options):
    """Run a single test"""
    print(f"\n{'='*60}")
    print(f"TEST: {test_name}")
    print(f"Keyword: {keyword}")
    print(f"{'='*60}")
    
    # Build command
    cmd = ["python", "pdf_search_with_ocr.py", PDF_PATH, keyword]
    
    for flag, value in options.items():
        if value is True:
            cmd.append(flag)
        elif value:
            cmd.extend([flag, str(value)])
    
    print(f"Command: {' '.join(cmd)}\n")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        if result.returncode == 0:
            print("✅ TEST PASSED")
            print(result.stdout)
        else:
            print("❌ TEST FAILED")
            print(result.stderr)
            
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("⏱️  TEST TIMEOUT (>120s)")
        return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def main():
    """Run all tests"""
    print("="*60)
    print("SPARE PARTS CATALOGUE - QUICK TEST SUITE")
    print("="*60)
    
    # Check if PDF exists
    if not Path(PDF_PATH).exists():
        print(f"\n❌ ERROR: PDF file not found: {PDF_PATH}")
        print("\nPlease update the PDF_PATH variable in this script")
        print("to point to your Spare-Parts-Catalogue-of-1026e.pdf file")
        return 1
    
    # Run tests
    results = []
    for test_name, keyword, options in TESTS:
        passed = run_test(test_name, keyword, options)
        results.append((test_name, passed))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name:.<40} {status}")
    
    print("="*60)
    print(f"Results: {passed_count}/{total_count} tests passed")
    print(f"Success Rate: {passed_count/total_count*100:.1f}%")
    
    return 0 if passed_count == total_count else 1

if __name__ == "__main__":
    sys.exit(main())
