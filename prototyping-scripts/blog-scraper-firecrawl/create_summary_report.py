#!/usr/bin/env python3
"""
Create a clean summary report from the blog scraping results.
"""
import json
import sys
from pathlib import Path
from datetime import datetime

def create_summary_report(json_file_path):
    """Create a human-readable summary report from the scraping results."""
    
    # Read the JSON results
    with open(json_file_path, 'r') as f:
        data = json.load(f)
    
    # Create report filename
    report_path = json_file_path.parent / f"summary_report_{Path(json_file_path).stem.split('_')[-1]}.md"
    
    # Generate the report
    with open(report_path, 'w') as f:
        f.write("# Blog Scraping Results Summary\n\n")
        f.write(f"**Scrape Date**: {data['scrape_date']}\n")
        f.write(f"**Days Back**: {data['days_back']}\n")
        f.write(f"**Cutoff Date**: {data['cutoff_date']}\n")
        f.write(f"**Total Posts Found**: {sum(source['recent_count'] for source in data['sources'].values())}\n\n")
        
        # Summary by source
        f.write("## Summary by Source\n\n")
        for source_key, source_data in data['sources'].items():
            f.write(f"### {source_data['name']}\n")
            f.write(f"- **Status**: {source_data['status']}\n")
            f.write(f"- **Total Links Found**: {source_data.get('total_found', len(source_data['posts']))}\n")
            f.write(f"- **Recent Posts**: {source_data['recent_count']}\n\n")
        
        # Detailed post listings
        f.write("## Detected Posts with Dates\n\n")
        
        for source_key, source_data in data['sources'].items():
            f.write(f"### {source_data['name']}\n\n")
            
            if not source_data['posts']:
                f.write("*No recent posts found within the specified date range.*\n\n")
                continue
            
            f.write("| # | Title | Date Published | URL |\n")
            f.write("|---|-------|----------------|-----|\n")
            
            for i, post in enumerate(source_data['posts'], 1):
                title = post['title'] or "Untitled"
                date_str = post['date_published'] or "No date detected"
                if post['date_published']:
                    try:
                        # Format the date nicely
                        dt = datetime.fromisoformat(post['date_published'].replace('Z', '+00:00'))
                        date_str = dt.strftime("%Y-%m-%d %H:%M UTC")
                    except:
                        date_str = post['date_published']
                
                url = post['url']
                f.write(f"| {i} | {title} | {date_str} | [Link]({url}) |\n")
            
            f.write("\n")
        
        # Date extraction statistics
        f.write("## Date Extraction Statistics\n\n")
        for source_key, source_data in data['sources'].items():
            posts_with_dates = sum(1 for post in source_data['posts'] if post['date_published'])
            total_posts = len(source_data['posts'])
            percentage = (posts_with_dates / total_posts * 100) if total_posts > 0 else 0
            
            f.write(f"**{source_data['name']}**: {posts_with_dates}/{total_posts} posts have dates ({percentage:.1f}%)\n")
    
    return report_path

def main():
    # Find the most recent JSON file
    output_dir = Path("output")
    json_files = list(output_dir.glob("firecrawl_blog_scraping_*.json"))
    
    if not json_files:
        print("❌ No scraping results found in output directory")
        return
    
    # Get the most recent file
    latest_file = max(json_files, key=lambda x: x.stat().st_mtime)
    
    print(f"📊 Creating summary report from: {latest_file.name}")
    
    # Create the report
    report_path = create_summary_report(latest_file)
    
    print(f"✅ Summary report created: {report_path}")
    print(f"📄 Report contains detailed URLs and dates for all detected posts")

if __name__ == "__main__":
    main() 