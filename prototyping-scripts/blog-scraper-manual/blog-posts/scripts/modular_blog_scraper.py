#!/usr/bin/env python3
"""
Modular Blog Scraper

A clean, modular blog scraper that uses separate parser classes for each source.
Each parser handles the specific data format and structure of its blog source.

Usage:
    python modular_blog_scraper.py [--days=7] [--max-posts=10] [--verbose]
"""

import os
import sys
import argparse
import time
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from pathlib import Path
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchWindowException
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv
import boto3
from botocore.exceptions import ClientError

# Import our modular parsers
from blog_parsers.anthropic_parser import AnthropicParser
from blog_parsers.openai_parser import OpenAIParser
from blog_parsers.huggingface_parser import HuggingFaceParser
from blog_parsers.deeplearning_parser import DeepLearningParser
from blog_parsers.google_parser import GoogleParser

# Load environment variables from project root
from pathlib import Path
env_path = Path(__file__).parent.parent.parent.parent.parent / ".env"
load_dotenv(dotenv_path=str(env_path))

# Configuration
BLOG_SOURCES = [
    {
        'name': 'Anthropic News',
        'key': 'anthropic',
        'url': 'https://www.anthropic.com/news?utm_source=chatgpt.com',
        'selenium_required': False,
        'parser_class': AnthropicParser
    },
    {
        'name': 'Hugging Face Blog', 
        'key': 'huggingface',
        'url': 'https://huggingface.co/blog?utm_source=chatgpt.com',
        'selenium_required': False,
        'parser_class': HuggingFaceParser
    },
    {
        'name': 'DeepLearning.AI Batch',
        'key': 'deeplearning', 
        'url': 'https://www.deeplearning.ai/the-batch/?utm_source=chatgpt.com',
        'selenium_required': False,
        'parser_class': DeepLearningParser
    },
    {
        'name': 'Google AI Blog',
        'key': 'google',
        'url': 'https://blog.google/technology/google-deepmind/',
        'selenium_required': True,
        'parser_class': GoogleParser
    },
    {
        'name': 'OpenAI News',
        'key': 'openai',
        'url': 'https://openai.com/news/?utm_source=chatgpt.com&page=2',
        'selenium_required': True,
        'parser_class': OpenAIParser
    }
]

# Directories
BASE_DIR = Path(__file__).parent.parent.parent.parent  # Go up to prototyping-scripts
BLOG_DIR = BASE_DIR / "blog-scraper"
DIRECTORY_PAGES_DIR = BLOG_DIR / "directory-pages"
BLOG_POSTS_DIR = BLOG_DIR / "blog-posts"
SAMPLE_OUTPUTS_DIR = BLOG_DIR / "sample-outputs"

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ModularBlogScraper:
    """A modular blog scraper that uses separate parser classes for each source."""
    
    def __init__(self, days_back: int = 7, max_posts_per_source: int = 10):
        self.days_back = days_back
        self.max_posts_per_source = max_posts_per_source
        self.cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
        self.driver = None
        self.s3_bucket = os.getenv('S3_SOURCE_BUCKET')
        self.s3_client = None
        
        # Initialize S3 client if bucket is configured
        if self.s3_bucket:
            try:
                # Initialize S3 client with explicit region if available
                aws_region = os.getenv('AWS_REGION', 'us-east-2')
                self.s3_client = boto3.client('s3', region_name=aws_region)
                logger.info(f"✅ S3 client initialized for bucket: {self.s3_bucket} in region: {aws_region}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to initialize S3 client: {e}")
                self.s3_client = None
        else:
            logger.info("ℹ️ No S3 bucket configured - HTML posts will only be saved locally")
        
        self.results = {
            'scrape_date': datetime.now().isoformat(),
            'days_back': days_back,
            'cutoff_date': self.cutoff_date.isoformat(),
            'sources': {},
            'total_posts': 0,
            'successful_sources': 0,
            'failed_sources': 0,
            's3_uploads': {
                'successful': 0,
                'failed': 0,
                'bucket': self.s3_bucket
            }
        }
        
        # Create directories
        for directory in [BLOG_DIR, DIRECTORY_PAGES_DIR, BLOG_POSTS_DIR, SAMPLE_OUTPUTS_DIR]:
            directory.mkdir(parents=True, exist_ok=True)
    
    def setup_selenium_driver(self):
        """Initialize Selenium WebDriver for JavaScript-heavy sites."""
        if self.driver:
            return self.driver
            
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
            
            self.driver = webdriver.Chrome(
                service=webdriver.chrome.service.Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            logger.info("✅ Selenium WebDriver initialized")
            return self.driver
        except Exception as e:
            logger.error(f"❌ Failed to initialize Selenium WebDriver: {e}")
            return None
    
    def download_page(self, source_config: Dict[str, Any]) -> Optional[str]:
        """Download a blog directory page."""
        source_name = source_config['name']
        url = source_config['url']
        use_selenium = source_config.get('selenium_required', False)
        
        logger.info(f"🌐 Downloading {source_name} directory page")
        
        try:
            if use_selenium:
                if not self.driver:
                    self.driver = self.setup_selenium_driver()
                if not self.driver:
                    return None
                
                self.driver.get(url)
                time.sleep(3)  # Wait for initial load
                
                # Handle "load more" functionality for specific sources
                if source_config['key'] in ['google', 'openai']:
                    self._handle_load_more(source_config)
                
                html_content = self.driver.page_source
            else:
                # Use requests for static content
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.get(url, headers=headers, timeout=15)
                response.raise_for_status()
                html_content = response.text
            
            # Save the directory page
            filename = f"{source_config['key']}_directory.html"
            filepath = DIRECTORY_PAGES_DIR / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"✅ Downloaded and saved {source_name} directory page")
            return html_content
            
        except Exception as e:
            logger.error(f"❌ Failed to download {source_name}: {e}")
            return None
    
    def _handle_load_more(self, source_config: Dict[str, Any]):
        """Handle 'load more' functionality for dynamic sources."""
        max_attempts = 5
        attempt = 0
        
        while attempt < max_attempts:
            try:
                # Look for load more buttons
                load_more_selectors = [
                    'button[data-testid*="load"]',
                    'button:contains("Load more")',
                    'button:contains("Show more")',
                    '.load-more',
                    '[data-load-more]'
                ]
                
                button_found = False
                for selector in load_more_selectors:
                    try:
                        if ':contains(' in selector:
                            # Handle text-based selectors with XPath
                            xpath = f"//button[contains(text(), 'Load more') or contains(text(), 'Show more')]"
                            buttons = self.driver.find_elements(By.XPATH, xpath)
                        else:
                            buttons = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        
                        if buttons:
                            button = buttons[0]
                            if button.is_displayed() and button.is_enabled():
                                self.driver.execute_script("arguments[0].click();", button)
                                button_found = True
                                logger.debug(f"   🔄 Clicked load more button (attempt {attempt + 1})")
                                time.sleep(2)  # Wait for content to load
                                break
                    except:
                        continue
                
                if not button_found:
                    logger.debug("   ✅ No more 'load more' buttons found")
                    break
                
                # Check if we should stop loading based on post dates
                if self._has_old_posts_visible():
                    logger.debug("   ⏰ Found old posts, stopping load more")
                    break
                    
                attempt += 1
                
            except Exception as e:
                logger.debug(f"   ❌ Error in load more handling: {e}")
                break
    
    def _has_old_posts_visible(self) -> bool:
        """Check if posts older than cutoff date are visible on the page."""
        try:
            # Look for date elements on the page
            date_selectors = [
                'time[datetime]',
                'time',
                '.date',
                '.published',
                '[data-date]'
            ]
            
            for selector in date_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for element in elements[:10]:  # Check first 10 date elements
                    try:
                        date_str = element.get_attribute('datetime') or element.text.strip()
                        if date_str:
                            from dateutil import parser as date_parser
                            post_date = date_parser.parse(date_str)
                            if post_date.tzinfo is None:
                                post_date = post_date.replace(tzinfo=timezone.utc)
                            
                            if post_date < self.cutoff_date:
                                return True
                    except:
                        continue
            
            return False
        except:
            return False
    
    def extract_posts_from_directory(self, source_config: Dict[str, Any], html_content: str) -> List[Dict[str, Any]]:
        """Extract posts using the appropriate parser for the source."""
        source_name = source_config['name']
        parser_class = source_config['parser_class']
        
        logger.info(f"📄 Extracting posts from {source_name}")
        
        try:
            # Initialize the parser
            parser = parser_class(source_name, self.cutoff_date)
            
            # Check if this parser can handle the content
            if not parser.can_parse(html_content):
                logger.warning(f"   ⚠️  Parser {parser_class.__name__} cannot handle this content")
                return []
            
            # Extract posts using the parser
            posts = parser.extract_posts(html_content)
            
            # Limit posts if specified
            if self.max_posts_per_source and len(posts) > self.max_posts_per_source:
                posts = posts[:self.max_posts_per_source]
                logger.info(f"   📋 Limited to {self.max_posts_per_source} posts")
            
            return posts
            
        except Exception as e:
            logger.error(f"❌ Error extracting posts from {source_name}: {e}")
            return []
    
    def check_individual_post_date(self, post_url: str) -> Optional[datetime]:
        """Fetch individual post page to extract publication date."""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(post_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Try multiple date extraction methods
            date_selectors = [
                'time[datetime]',
                'meta[property="article:published_time"]',
                'meta[name="date"]',
                '.date',
                '.published'
            ]
            
            for selector in date_selectors:
                if '[' in selector:
                    elements = soup.select(selector)
                    for elem in elements:
                        date_str = elem.get('datetime') or elem.get('content') or elem.get_text(strip=True)
                        if date_str:
                            from dateutil import parser as date_parser
                            try:
                                return date_parser.parse(date_str)
                            except:
                                continue
                
            return None
            
        except Exception as e:
            logger.debug(f"Failed to check individual post date for {post_url}: {e}")
            return None
    
    def download_and_save_post_html(self, post: Dict[str, Any]) -> bool:
        """Download blog post HTML and save locally and to S3."""
        post_url = post['url']
        post_slug = post['slug']
        source_name = post.get('source', 'unknown')
        
        try:
            # Download HTML content
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(post_url, headers=headers, timeout=15)
            response.raise_for_status()
            
            # Save locally
            source_key = source_name.lower().replace(' ', '-').replace('.', '')
            filename = f"{source_key}_{post_slug}.html"
            local_path = BLOG_POSTS_DIR / filename
            
            with open(local_path, 'w', encoding='utf-8') as f:
                f.write(response.text)
            
            logger.debug(f"💾 Saved locally: {filename}")
            
            # Upload to S3 if configured
            if self.s3_client and self.s3_bucket:
                s3_key = f"blog-posts/{source_key}/{post_slug}.html"
                
                # Prepare metadata
                metadata = {
                    'source': source_name,
                    'title': post.get('title', 'Unknown Title')[:100],  # Limit length
                    'date': post.get('date', '').strftime('%Y-%m-%d') if post.get('date') else 'unknown',
                    'original-url': post_url,
                    'scrape-date': datetime.now().isoformat()[:19]  # Remove microseconds
                }
                
                # Convert all metadata values to strings and ensure ASCII-only (S3 requirement)
                string_metadata = {}
                for k, v in metadata.items():
                    # Convert to string and encode to ASCII, replacing non-ASCII chars
                    ascii_value = str(v).encode('ascii', 'replace').decode('ascii')
                    string_metadata[k] = ascii_value
                
                self.s3_client.put_object(
                    Bucket=self.s3_bucket,
                    Key=s3_key,
                    Body=response.text.encode('utf-8'),
                    ContentType='text/html',
                    Metadata=string_metadata
                )
                
                logger.debug(f"☁️ Uploaded to S3: s3://{self.s3_bucket}/{s3_key}")
                self.results['s3_uploads']['successful'] += 1
                return True
            
            return True
            
        except ClientError as e:
            logger.error(f"❌ S3 upload failed for {post_slug}: {e}")
            self.results['s3_uploads']['failed'] += 1
            return False
        except Exception as e:
            logger.error(f"❌ Failed to download/save {post_url}: {e}")
            return False
    
    def upload_metadata_to_s3(self) -> bool:
        """Upload the metadata.json file to S3."""
        if not (self.s3_client and self.s3_bucket):
            return False
            
        try:
            metadata_file = BLOG_POSTS_DIR / 'metadata.json'
            if not metadata_file.exists():
                return False
            
            s3_key = "blog-posts/metadata.json"
            
            with open(metadata_file, 'rb') as f:
                self.s3_client.put_object(
                    Bucket=self.s3_bucket,
                    Key=s3_key,
                    Body=f.read(),
                    ContentType='application/json',
                    Metadata={
                        'scrape-date': datetime.now().isoformat()[:19],
                        'total-posts': str(self.results['total_posts']),
                        'sources': str(self.results['successful_sources'])
                    }
                )
            
            logger.info(f"☁️ Uploaded metadata to S3: s3://{self.s3_bucket}/{s3_key}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to upload metadata to S3: {e}")
            return False
    
    def run(self) -> Dict[str, Any]:
        """Run the complete blog scraping workflow."""
        logger.info(f"📅 Filtering for posts published after: {self.cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("🚀 Starting modular blog scraping")
        logger.info(f"📅 Looking for posts from last {self.days_back} days")
        logger.info(f"🔍 Max posts to check per source: {self.max_posts_per_source}")
        
        all_posts = []
        
        for source_config in BLOG_SOURCES:
            source_name = source_config['name']
            source_key = source_config['key']
            
            logger.info(f"🔍 Scraping {source_name}")
            
            # Download directory page
            html_content = self.download_page(source_config)
            if not html_content:
                self.results['sources'][source_key] = {
                    'name': source_name,
                    'status': 'failed',
                    'posts': [],
                    'error': 'Failed to download directory page'
                }
                self.results['failed_sources'] += 1
                time.sleep(2)
                continue
            
            # Extract posts using appropriate parser
            posts = self.extract_posts_from_directory(source_config, html_content)
            
            # For posts without dates, check individual pages
            for post in posts:
                if not post.get('date'):
                    logger.debug(f"   🔍 Checking date for: {post['url'][:70]}...")
                    individual_date = self.check_individual_post_date(post['url'])
                    if individual_date:
                        post['date'] = individual_date
                        # Ensure timezone-aware comparison
                        if individual_date.tzinfo is None:
                            individual_date = individual_date.replace(tzinfo=datetime.now().astimezone().tzinfo)
                        if individual_date >= self.cutoff_date:
                            logger.debug(f"   ✅ Recent post: {post['title'][:30]}...")
                        else:
                            logger.debug(f"   ⏰ Old post: {post['title'][:30]}...")
                    time.sleep(0.5)  # Rate limiting
            
            # Filter posts by date
            recent_posts = []
            for post in posts:
                if post.get('date'):
                    # Ensure timezone-aware comparison
                    post_date = post['date']
                    if post_date.tzinfo is None:
                        post_date = post_date.replace(tzinfo=datetime.now().astimezone().tzinfo)
                    if post_date >= self.cutoff_date:
                        post['source'] = source_name
                        recent_posts.append(post)
            
            logger.info(f"   ✅ Found {len(recent_posts)} posts from last {self.days_back} days")
            
            # Download HTML content for recent posts
            if recent_posts:
                logger.info(f"   📥 Downloading HTML content for {len(recent_posts)} recent posts...")
                for post in recent_posts:
                    success = self.download_and_save_post_html(post)
                    if success:
                        logger.debug(f"   ✅ Downloaded: {post['title'][:50]}...")
                    else:
                        logger.debug(f"   ❌ Failed: {post['title'][:50]}...")
                    time.sleep(0.5)  # Rate limiting
            
            self.results['sources'][source_key] = {
                'name': source_name,
                'status': 'success',
                'posts': recent_posts,
                'total_found': len(posts),
                'recent_count': len(recent_posts)
            }
            
            all_posts.extend(recent_posts)
            self.results['successful_sources'] += 1
            
            time.sleep(2)  # Rate limiting between sources
        
        # Cleanup Selenium
        if self.driver:
            self.driver.quit()
            self.driver = None
        
        # Update results
        self.results['total_posts'] = len(all_posts)
        
        # Save results
        self.save_results(all_posts)
        self.save_metadata()
        
        # Print summary
        self.print_summary()
        
        return self.results
    
    def save_results(self, posts: List[Dict[str, Any]]):
        """Save scraped posts to JSON file."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = SAMPLE_OUTPUTS_DIR / f"recent_blog_posts_{timestamp}.json"
        
        output_data = {
            'scrape_info': {
                'date': self.results['scrape_date'],
                'days_back': self.days_back,
                'cutoff_date': self.results['cutoff_date'],
                'total_posts': len(posts)
            },
            'blog_posts': posts
        }
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        logger.info(f"💾 Saved results to: {results_file}")
    
    def save_metadata(self):
        """Save metadata about the scraping process."""
        metadata_file = BLOG_POSTS_DIR / "metadata.json"
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        logger.info(f"📊 Saved metadata to: {metadata_file}")
        
        # Upload metadata to S3
        if self.upload_metadata_to_s3():
            logger.info("☁️ Metadata also uploaded to S3")
        elif self.s3_client:
            logger.warning("⚠️ Failed to upload metadata to S3")
    
    def print_summary(self):
        """Print a summary of the scraping results."""
        print(f"\n🎉 Scraping completed!")
        print(f"📅 Date range: Last {self.days_back} days")
        print(f"✅ Successful sources: {self.results['successful_sources']}")
        print(f"❌ Failed sources: {self.results['failed_sources']}")
        print(f"📄 Recent posts found: {self.results['total_posts']}")
        
        # S3 upload summary
        if self.s3_client and self.s3_bucket:
            s3_stats = self.results['s3_uploads']
            print(f"☁️ S3 uploads: {s3_stats['successful']} successful, {s3_stats['failed']} failed")
            print(f"🪣 S3 bucket: {s3_stats['bucket']}")
        elif self.s3_bucket:
            print(f"⚠️ S3 configured but client failed to initialize")
        else:
            print(f"ℹ️ No S3 bucket configured - files saved locally only")
        
        print(f"\n📊 Posts by source:")
        for source_key, source_data in self.results['sources'].items():
            if source_data['status'] == 'success':
                print(f"   - {source_data['name']}: {source_data['recent_count']} posts")
            else:
                print(f"   - {source_data['name']}: 0 posts (failed)")
        
        print(f"📁 Results saved to: {BLOG_DIR.name}")


def main():
    parser = argparse.ArgumentParser(description="Modular blog scraper with separate parsers for each source")
    parser.add_argument("--days", type=int, default=7, help="Number of days to look back for posts (default: 7)")
    parser.add_argument("--max-posts", type=int, default=10, help="Maximum posts to check per source (default: 10)")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    scraper = ModularBlogScraper(days_back=args.days, max_posts_per_source=args.max_posts)
    results = scraper.run()
    
    return 0 if results['total_posts'] > 0 else 1


if __name__ == "__main__":
    sys.exit(main()) 