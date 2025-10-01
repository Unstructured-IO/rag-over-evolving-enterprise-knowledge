#!/usr/bin/env python3
"""
Test the improved regex patterns against the saved HTML files.
"""
import re
from pathlib import Path

def test_deeplearning_regex():
    """Test the improved DeepLearning.AI regex pattern."""
    
    # Read the saved HTML file
    html_file = Path("sample_deeplearning.ai_batch_directory.html")
    if not html_file.exists():
        print("❌ HTML file not found")
        return
    
    with open(html_file, 'r', encoding='utf-8') as f:
        html = f.read()
    
    print("🔍 Testing DeepLearning.AI date extraction...")
    print(f"📄 HTML file size: {len(html)} characters")
    
    # Old pattern (what we had before)
    old_pattern = r'<div[^>]*class=["\'][^"\']*inline-flex[^"\']*font-medium[^"\']*["\'][^>]*>([A-Za-z]{3}\s+\d{1,2},\s+\d{4})</div>'
    old_matches = re.findall(old_pattern, html)
    
    # New improved pattern 
    new_pattern = r'<div[^>]*class=["\'][^"\']*inline-flex[^"\']*font-medium[^"\']*bg-(?:white|slate-100)[^"\']*text-slate-500[^"\']*["\'][^>]*>([A-Za-z]{3}\s+\d{1,2},\s+\d{4})</div>'
    new_matches = re.findall(new_pattern, html)
    
    print(f"\n📊 Results:")
    print(f"   🔴 Old pattern found: {len(old_matches)} dates")
    if old_matches:
        print(f"      Dates: {old_matches[:5]}...")  # Show first 5
    
    print(f"   🟢 New pattern found: {len(new_matches)} dates")
    if new_matches:
        print(f"      Dates: {new_matches[:10]}...")  # Show first 10
    
    # Let's also try to find all date-like patterns in the HTML
    print(f"\n🔍 All date patterns in HTML:")
    all_date_patterns = [
        (r'(Sep|Aug|Jul|Jun|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}', 'Month DD, YYYY format'),
        (r'<div[^>]*>[^<]*(Sep|Aug|Jul|Jun|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}[^<]*</div>', 'Dates in divs'),
        (r'<div[^>]*class=["\'][^"\']*slate-500[^"\']*["\'][^>]*>([^<]*(?:Sep|Aug|Jul|Jun|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}[^<]*)</div>', 'Dates in slate-500 divs'),
    ]
    
    for pattern, description in all_date_patterns:
        matches = re.findall(pattern, html)
        if matches:
            print(f"   📅 {description}: {len(matches)} matches")
            print(f"      Examples: {matches[:3]}")

def main():
    test_deeplearning_regex()

if __name__ == "__main__":
    main() 