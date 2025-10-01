#!/usr/bin/env python3
"""
Test script to show detailed date extraction and filtering for each blog source.
"""

from datetime import datetime, timedelta
from firecrawl_client import FirecrawlBlogClient
from config import BLOG_SOURCES

def main():
    client = FirecrawlBlogClient()
    
    # Set cutoff date (7 days ago)
    cutoff_date = datetime.now() - timedelta(days=7)
    print(f"🗓️  Cutoff Date: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}\n")
    print("=" * 80)
    
    for source in BLOG_SOURCES:
        source_name = source['name']
        source_key = source['key']
        source_url = source['url']
        
        print(f"\n📰 {source_name}")
        print(f"🔗 {source_url}")
        print("-" * 80)
        
        # Scrape directory
        result = client.scrape_blog_directory(source_url, source_key)
        
        if not result.get('success'):
            print(f"❌ Failed to scrape directory")
            continue
        
        blog_posts = result.get('blog_posts', [])
        
        if not blog_posts:
            print("⚠️  No blog posts found")
            continue
        
        print(f"📊 Found {len(blog_posts)} total posts\n")
        
        # Show each post with date and download decision
        recent_count = 0
        old_count = 0
        no_date_count = 0
        
        for i, post in enumerate(blog_posts[:20], 1):  # Show first 20
            url = post.get('url', 'NO URL')
            date_str = post.get('date_published')
            
            # Get title from URL (last part)
            if url and url != 'NO URL':
                url_parts = url.rstrip('/').split('/')
                slug = url_parts[-1] if url_parts else 'unknown'
                title = slug.replace('-', ' ').replace('_', ' ').title()
            else:
                title = 'NO TITLE'
            
            if len(title) > 60:
                title = title[:60] + "..."
            
            # Debug: print raw post data for first few
            if i <= 3 and source_key in ['deeplearning', 'openai']:
                print(f"   DEBUG: URL={url}")
                print(f"   DEBUG: date_published={date_str}")
            
            if date_str:
                try:
                    post_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                    # Remove timezone for comparison
                    post_date_naive = post_date.replace(tzinfo=None)
                    
                    days_ago = (datetime.now() - post_date_naive).days
                    
                    # Determine if it would be downloaded
                    if post_date_naive >= cutoff_date:
                        marker = "✅ DOWNLOAD"
                        recent_count += 1
                    else:
                        marker = "⏭️  SKIP (old)"
                        old_count += 1
                    
                    print(f"{i:2d}. {marker} | {post_date.strftime('%Y-%m-%d')} ({days_ago}d ago) | {title}")
                except Exception as e:
                    marker = "⚠️  SKIP (bad date)"
                    no_date_count += 1
                    print(f"{i:2d}. {marker} | {date_str} | {title}")
            else:
                marker = "❓ MAYBE (no date)"
                no_date_count += 1
                print(f"{i:2d}. {marker} | NO DATE | {title}")
        
        if len(blog_posts) > 20:
            print(f"\n... and {len(blog_posts) - 20} more posts")
        
        print(f"\n📈 Summary:")
        print(f"   ✅ Would download: {recent_count}")
        print(f"   ⏭️  Would skip (old): {old_count}")
        print(f"   ❓ No date: {no_date_count}")
        print("=" * 80)

if __name__ == '__main__':
    main() 