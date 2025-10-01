#!/usr/bin/env python3
"""
Firecrawl Blog Scraper

A modern blog scraper using Firecrawl API to collect recent AI-related blog posts
from DeepLearning.AI, Hugging Face, and OpenAI sources.

Usage:
    python3 firecrawl_blog_scraper.py [--days=7] [--max-posts=20] [--individual] [--verbose]
"""

import argparse
import json
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from config import (
    BLOG_SOURCES, 
    DEFAULT_DAYS_BACK, 
    MAX_POSTS_PER_SOURCE,
    SCRAPED_POSTS_DIR,
    OUTPUT_DIR
)
from firecrawl_client import FirecrawlBlogClient
from blog_processor import BlogPostProcessor
from s3_uploader import S3Uploader

class FirecrawlBlogScraper:
    """Main blog scraper using Firecrawl API."""
    
    def __init__(self, days_back: int = DEFAULT_DAYS_BACK, max_posts: int = MAX_POSTS_PER_SOURCE, verbose: bool = False):
        """
        Initialize the blog scraper.
        
        Args:
            days_back: Number of days to look back for recent posts
            max_posts: Maximum posts per source
            verbose: Enable verbose logging
        """
        self.days_back = days_back
        self.max_posts = max_posts
        self.verbose = verbose
        
        self.client = FirecrawlBlogClient()
        self.processor = BlogPostProcessor(days_back=days_back)
        self.s3_uploader = S3Uploader()
        
        print(f"🚀 Firecrawl Blog Scraper initialized")
        print(f"📅 Looking for posts from last {days_back} days")
        print(f"🔢 Max posts per source: {max_posts}")
        if self.s3_uploader.is_enabled():
            print(f"☁️  S3 uploads enabled: {self.s3_uploader.s3_bucket}")
    
    def scrape_all_sources(self, scrape_individual_posts: bool = False) -> Dict[str, Any]:
        """
        Scrape all configured blog sources.
        
        Args:
            scrape_individual_posts: Whether to scrape individual blog posts
            
        Returns:
            Dictionary containing all scraping results
        """
        print("\n" + "="*60)
        print("🔥 STARTING FIRECRAWL BLOG SCRAPING")
        print("="*60)
        
        scraping_results = {
            'scrape_date': datetime.now().isoformat(),
            'days_back': self.days_back,
            'cutoff_date': self.processor.cutoff_date.isoformat(),
            'sources': {},
            'total_posts': 0,
            'successful_sources': 0,
            'failed_sources': 0,
            'individual_posts_scraped': scrape_individual_posts,
            's3_uploads': self.s3_uploader.get_stats()
        }
        
        for source in BLOG_SOURCES:
            source_key = source['key']
            source_name = source['name']
            source_url = source['url']
            
            print(f"\n📰 Processing source: {source_name}")
            print(f"🔗 URL: {source_url}")
            
            try:
                # Step 1: Scrape the blog directory
                directory_data = self.client.scrape_blog_directory(source_url, source_key)
                
                if not directory_data.get('success', False):
                    print(f"❌ Failed to scrape directory for {source_name}")
                    scraping_results['sources'][source_key] = {
                        'name': source_name,
                        'status': 'failed',
                        'error': directory_data.get('error', 'Unknown error'),
                        'posts': []
                    }
                    scraping_results['failed_sources'] += 1
                    continue
                
                # Step 2: Process directory data
                processed_data = self.processor.process_scraped_data(directory_data)
                
                if not processed_data.get('success', False):
                    print(f"❌ Failed to process data for {source_name}")
                    scraping_results['sources'][source_key] = {
                        'name': source_name,
                        'status': 'failed',
                        'error': processed_data.get('error', 'Processing failed'),
                        'posts': []
                    }
                    scraping_results['failed_sources'] += 1
                    continue
                
                blog_posts = processed_data.get('blog_posts', [])
                blog_links = processed_data.get('blog_links', [])
                
                # Step 3: Optionally scrape individual posts with Firecrawl
                if scrape_individual_posts and blog_links:
                    print(f"🔍 Scraping individual posts with Firecrawl for {source_name}...")
                    
                    # Create a mapping of URLs to directory post data (with dates)
                    directory_posts_by_url = {post['url']: post for post in blog_posts}
                    
                    # Limit the number of posts to download
                    links_to_download = blog_links[:self.max_posts]
                    
                    # Scrape posts with Firecrawl (includes full content, markdown, structured data)
                    individual_posts = []
                    for link in links_to_download:
                        post_data = self.client.scrape_blog_post(link)
                        if post_data and post_data.get('success'):
                            # Merge directory date BEFORE processing
                            if link in directory_posts_by_url:
                                dir_date = directory_posts_by_url[link].get('date_published')
                                if dir_date and not post_data.get('structured_data', {}).get('date_published'):
                                    # Inject date into structured_data so processor can use it
                                    if 'structured_data' not in post_data:
                                        post_data['structured_data'] = {}
                                    post_data['structured_data']['date_published'] = dir_date
                            individual_posts.append(post_data)
                    
                    # Process individual posts (now with dates from directory)
                    processed_individual = self.processor.process_individual_posts(individual_posts, source_key)
                    
                    # Save and upload individual posts
                    if processed_individual:
                        self._save_individual_posts(processed_individual, source_key)
                    
                    # Update blog posts with individual post data (now with dates)
                    blog_posts = processed_individual
                
                # Step 4: Save results
                scraping_results['sources'][source_key] = {
                    'name': source_name,
                    'status': 'success',
                    'posts': blog_posts,
                    'total_found': processed_data.get('total_found', 0),
                    'recent_count': len(blog_posts),
                    'directory_scraped_at': directory_data.get('scraped_at'),
                    'blog_links': blog_links[:10]  # Keep first 10 for reference
                }
                
                scraping_results['total_posts'] += len(blog_posts)
                scraping_results['successful_sources'] += 1
                
                print(f"✅ {source_name}: Found {len(blog_posts)} recent posts")
                
            except Exception as e:
                print(f"❌ Error processing {source_name}: {e}")
                scraping_results['sources'][source_key] = {
                    'name': source_name,
                    'status': 'error',
                    'error': str(e),
                    'posts': []
                }
                scraping_results['failed_sources'] += 1
        
        # Update S3 stats in results
        scraping_results['s3_uploads'] = self.s3_uploader.get_stats()
        
        # Save final results
        self._save_scraping_results(scraping_results)
        
        # Upload metadata to S3 if enabled
        if self.s3_uploader.is_enabled():
            self.s3_uploader.upload_metadata(scraping_results)
        
        # Print summary
        self._print_summary(scraping_results)
        
        return scraping_results
    
    def scrape_single_source(self, source_key: str, scrape_individual_posts: bool = False) -> Dict[str, Any]:
        """
        Scrape a single blog source.
        
        Args:
            source_key: Key of the source to scrape
            scrape_individual_posts: Whether to scrape individual posts
            
        Returns:
            Scraping results for the source
        """
        # Find the source
        source = None
        for s in BLOG_SOURCES:
            if s['key'] == source_key:
                source = s
                break
        
        if not source:
            print(f"❌ Source '{source_key}' not found")
            return {'success': False, 'error': 'Source not found'}
        
        print(f"🎯 Scraping single source: {source['name']}")
        
        # Use the same logic as scrape_all_sources but for one source
        results = self.scrape_all_sources(scrape_individual_posts)
        
        # Return just the results for this source
        source_results = results.get('sources', {}).get(source_key, {})
        source_results['scrape_date'] = results.get('scrape_date')
        source_results['days_back'] = results.get('days_back')
        
        return source_results
    
    def _download_post_html(self, url: str, source_key: str) -> Optional[Dict[str, Any]]:
        """
        Download blog post HTML directly using requests.
        Much faster than using Firecrawl API.
        """
        import requests
        import time
        import re
        
        try:
            # Add a small delay to be respectful
            time.sleep(1)
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            
            # Extract publication date from HTML
            html = response.text
            date_published = self._extract_date_from_post_html(html, source_key)
            
            return {
                'success': True,
                'url': url,
                'scraped_at': datetime.now().isoformat(),
                'html': html,
                'markdown': '',  # Not needed
                'structured_data': {'date_published': date_published} if date_published else {},
                'metadata': {
                    'sourceURL': url,
                    'statusCode': response.status_code,
                    'date_published': date_published
                }
            }
            
        except Exception as e:
            print(f"❌ Failed to download {url}: {e}")
            return None
    
    def _extract_date_from_post_html(self, html: str, source_key: str) -> Optional[str]:
        """Extract publication date from individual blog post HTML."""
        import re
        from dateutil import parser as date_parser
        
        try:
            # Common patterns for publication dates in HTML
            patterns = [
                # <time datetime="2025-09-25T12:00:00">
                r'<time[^>]*datetime=["\']([^"\']+)["\']',
                # <meta property="article:published_time" content="2025-09-25">
                r'<meta[^>]*property=["\']article:published_time["\'][^>]*content=["\']([^"\']+)["\']',
                # <meta name="date" content="2025-09-25">
                r'<meta[^>]*name=["\']date["\'][^>]*content=["\']([^"\']+)["\']',
                # "datePublished": "2025-09-25"
                r'["\']datePublished["\']\s*:\s*["\']([^"\']+)["\']',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, html, re.IGNORECASE)
                if matches:
                    # Try to parse the first match
                    try:
                        parsed_date = date_parser.parse(matches[0])
                        return parsed_date.isoformat()
                    except:
                        continue
            
            return None
            
        except Exception:
            return None
    
    def _save_individual_posts(self, posts: List[Dict[str, Any]], source_key: str):
        """Save individual scraped posts."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        for i, post in enumerate(posts):
            if not post.get('url'):
                continue
            
            # Create safe filename from URL
            # Handle trailing slashes by removing them first
            url_clean = post['url'].rstrip('/')
            url_parts = url_clean.split('/')
            url_path = url_parts[-1] if url_parts else f"post_{i}"
            
            # Fallback to post index if URL path is empty or very short
            if not url_path or len(url_path) < 2:
                url_path = f"post_{i}"
            
            safe_filename = "".join(c for c in url_path if c.isalnum() or c in ('-', '_')).rstrip()
            
            # Final fallback if sanitization resulted in empty string
            if not safe_filename:
                safe_filename = f"post_{i}"
            
            # Save HTML content (skip markdown - not needed)
            if post.get('html'):
                html_filename = f"{source_key}_{safe_filename}_{timestamp}.html"
                html_path = SCRAPED_POSTS_DIR / html_filename
                
                # Save locally
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(post['html'])
                
                if self.verbose:
                    print(f"💾 Saved HTML: {html_path}")
                
                # Upload to S3 if enabled
                if self.s3_uploader.is_enabled():
                    self.s3_uploader.upload_html_post(
                        post['html'],
                        source_key,
                        safe_filename,
                        post
                    )
    
    def _save_scraping_results(self, results: Dict[str, Any]):
        """Save scraping results to JSON file."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"firecrawl_blog_scraping_{timestamp}.json"
        
        output_file = OUTPUT_DIR / filename
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Scraping results saved: {output_file}")
        
        # Also save metadata file
        self._save_metadata(results, timestamp)
    
    def _save_metadata(self, results: Dict[str, Any], timestamp: str):
        """
        Save a metadata file with directory, blog post name, date, and URL.
        
        Args:
            results: Scraping results dictionary
            timestamp: Timestamp string for the filename
        """
        metadata_records = []
        
        for source_key, source_data in results.get('sources', {}).items():
            if source_data.get('status') != 'success':
                continue
            
            source_name = source_data.get('name', source_key)
            
            # Get posts from multiple possible locations
            # 1. Individual posts (when --individual flag used)
            posts = source_data.get('individual_posts', [])
            
            # 2. Posts field (when --individual not used)
            if not posts:
                posts = source_data.get('posts', [])
            
            # 3. Directory blog_posts (fallback)
            if not posts:
                posts = source_data.get('directory', {}).get('blog_posts', [])
            
            for post in posts:
                record = {
                    'source': source_name,
                    'source_key': source_key,
                    'title': post.get('title', 'Untitled'),
                    'url': post.get('url', ''),
                    'date_published': post.get('date_published', ''),
                    'scraped_at': results.get('scrape_date', '')
                }
                metadata_records.append(record)
        
        # Save metadata file
        metadata_filename = f"blog_posts_metadata_{timestamp}.json"
        metadata_file = OUTPUT_DIR / metadata_filename
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata_records, f, indent=2, ensure_ascii=False)
        
        print(f"📄 Metadata file saved: {metadata_file}")
        print(f"   Total posts in metadata: {len(metadata_records)}")
    
    def _print_summary(self, results: Dict[str, Any]):
        """Print scraping summary."""
        print("\n" + "="*60)
        print("📊 SCRAPING SUMMARY")
        print("="*60)
        print(f"📅 Scrape Date: {results['scrape_date']}")
        print(f"⏰ Days Back: {results['days_back']}")
        print(f"📰 Total Posts Found: {results['total_posts']}")
        print(f"✅ Successful Sources: {results['successful_sources']}")
        print(f"❌ Failed Sources: {results['failed_sources']}")
        print(f"🔍 Individual Posts Scraped: {results['individual_posts_scraped']}")
        
        print(f"\n📋 Source Details:")
        for source_key, source_data in results['sources'].items():
            status_emoji = "✅" if source_data['status'] == 'success' else "❌"
            print(f"   {status_emoji} {source_data['name']}: {source_data.get('recent_count', 0)} posts")
        
        # Print S3 upload stats if available
        s3_stats = results.get('s3_uploads', {})
        if s3_stats.get('bucket'):
            print(f"\n☁️  S3 Uploads:")
            print(f"   Bucket: {s3_stats['bucket']}")
            print(f"   Successful: {s3_stats['successful']}")
            print(f"   Failed: {s3_stats['failed']}")
        
        print("="*60)

def main():
    """Main function with command line argument parsing."""
    parser = argparse.ArgumentParser(
        description="Firecrawl blog scraper for AI-related sources"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=DEFAULT_DAYS_BACK,
        help=f"Number of days to look back for recent posts (default: {DEFAULT_DAYS_BACK})"
    )
    parser.add_argument(
        "--max-posts",
        type=int,
        default=MAX_POSTS_PER_SOURCE,
        help=f"Maximum posts per source (default: {MAX_POSTS_PER_SOURCE})"
    )
    parser.add_argument(
        "--individual",
        action="store_true",
        help="Scrape individual blog posts (slower but more detailed)"
    )
    parser.add_argument(
        "--source",
        type=str,
        choices=['huggingface', 'deeplearning', 'openai'],
        help="Scrape only a specific source"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    try:
        scraper = FirecrawlBlogScraper(
            days_back=args.days,
            max_posts=args.max_posts,
            verbose=args.verbose
        )
        
        if args.source:
            # Scrape single source
            results = scraper.scrape_single_source(args.source, args.individual)
        else:
            # Scrape all sources
            results = scraper.scrape_all_sources(args.individual)
        
        print("\n🎉 Scraping completed successfully!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Scraping interrupted by user")
    except Exception as e:
        print(f"\n❌ Scraping failed: {e}")
        raise

if __name__ == "__main__":
    main() 