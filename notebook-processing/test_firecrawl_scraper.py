#!/usr/bin/env python3
"""
Standalone Firecrawl Blog Scraper Test Script
Tests the blog scraping logic used in the notebook independently.
"""

import os
import boto3
from dotenv import load_dotenv
from firecrawl import Firecrawl
from datetime import datetime, timedelta
from urllib.parse import urlparse
import re
import time

# Load environment variables
load_dotenv(dotenv_path="../.env")

# Configuration
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION")
S3_SOURCE_BUCKET = os.getenv("S3_SOURCE_BUCKET")

# Scraping configuration
DAYS_BACK = 7
MAX_POSTS_PER_SOURCE = 3  # Limit for testing

# Blog source URLs
BLOG_SOURCES = {
    "huggingface": {
        "name": "Hugging Face",
        "directory_url": "https://huggingface.co/blog",
        "icon": "🤗"
    },
    "openai": {
        "name": "OpenAI",
        "directory_url": "https://openai.com/news/",
        "icon": "🚀"
    },
    "deeplearning": {
        "name": "DeepLearning.AI",
        "directory_url": "https://www.deeplearning.ai/the-batch/",
        "icon": "📚"
    },
    "anthropic": {
        "name": "Anthropic",
        "directory_url": "https://www.anthropic.com/research",
        "icon": "🔬"
    }
}

# Helper function to convert Firecrawl Document objects to dictionaries
def convert_document_to_dict(doc):
    """Convert Firecrawl Document object to dictionary format."""
    if isinstance(doc, dict):
        return doc
    
    # Handle Document object from newer firecrawl-py versions
    result_dict = {}
    
    # Get attributes from the Document object
    if hasattr(doc, 'markdown'):
        result_dict['markdown'] = doc.markdown
    if hasattr(doc, 'html'):
        result_dict['html'] = doc.html
    if hasattr(doc, 'links'):
        result_dict['links'] = doc.links if doc.links else []
    if hasattr(doc, 'metadata'):
        # metadata is also an object, convert to dict
        metadata_obj = doc.metadata
        if metadata_obj:
            if isinstance(metadata_obj, dict):
                result_dict['metadata'] = metadata_obj
            else:
                # Convert metadata object to dict using __dict__ or vars()
                result_dict['metadata'] = vars(metadata_obj) if hasattr(metadata_obj, '__dict__') else {}
        else:
            result_dict['metadata'] = {}
    if hasattr(doc, 'extract'):
        result_dict['json'] = doc.extract
        
    return result_dict

# Filter blog links to exclude non-blog content
def filter_blog_links(links, source_key, directory_url):
    """Filter links to find actual blog posts, excluding images, profiles, etc."""
    # Blacklist of specific URLs to exclude
    EXCLUDED_URLS = [
        'https://huggingface.co/blog/community',
        'https://anthropic.com/press-kit',
    ]
    
    # Extract domain from directory URL
    directory_domain = urlparse(directory_url).netloc
    
    blog_links = []
    
    for link in links:
        if not isinstance(link, str):
            continue
        
        # Skip non-HTTP protocols
        if not link.startswith('http'):
            continue
        
        # Skip image files
        if any(link.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp']):
            continue
        
        # Skip CDN and avatar URLs
        if 'cdn-avatars' in link or '/assets/' in link:
            continue
        
        # Only include links from the same domain
        link_domain = urlparse(link).netloc
        if link_domain != directory_domain:
            continue
        
        # Source-specific filtering
        if source_key == 'huggingface':
            # Must have /blog/ and content after it (not just directory or community)
            if '/blog/' in link:
                blog_parts = link.split('/blog/')
                if len(blog_parts) > 1 and blog_parts[1].strip('/'):
                    # Exclude community page
                    if link not in EXCLUDED_URLS:
                        blog_links.append(link)
                        
        elif source_key == 'deeplearning':
            # Must have /the-batch/ but NOT /tag/ (tag pages are navigation)
            if '/the-batch/' in link and '/tag/' not in link:
                blog_links.append(link)
                
        elif source_key == 'anthropic':
            # Include both /news/ and /research/ posts
            if '/news/' in link or '/research/' in link:
                if link not in EXCLUDED_URLS:
                    blog_links.append(link)
                    
        elif source_key == 'openai':
            # OpenAI uses /index/ for actual articles
            if '/index/' in link:
                # Exclude category pages that end with these paths
                category_pages = ['/product-releases/', '/research/', '/safety-alignment/', '/news/']
                is_category = any(link.endswith(cat) for cat in category_pages)
                if not is_category:
                    blog_links.append(link)
    
    # Remove duplicates and sort
    return sorted(list(set(blog_links)))

def main():
    """Main test function"""
    print("="*60)
    print("🧪 TESTING FIRECRAWL BLOG SCRAPER")
    print("="*60)
    
    # Validate environment variables
    if not FIRECRAWL_API_KEY:
        print("❌ FIRECRAWL_API_KEY not found in environment")
        return
    
    print(f"✅ Firecrawl API key loaded")
    print(f"🔍 Scraping posts from the last {DAYS_BACK} days")
    print(f"📊 Max posts per source: {MAX_POSTS_PER_SOURCE}")
    print(f"📦 S3 Bucket: {S3_SOURCE_BUCKET or 'Not configured'}")
    
    # Initialize Firecrawl client
    try:
        firecrawl_client = Firecrawl(api_key=FIRECRAWL_API_KEY)
        print("✅ Firecrawl client initialized")
    except Exception as e:
        print(f"❌ Failed to initialize Firecrawl: {e}")
        return
    
    # Initialize S3 (optional for testing)
    s3 = None
    if S3_SOURCE_BUCKET and AWS_ACCESS_KEY_ID:
        try:
            s3 = boto3.client(
                's3',
                aws_access_key_id=AWS_ACCESS_KEY_ID,
                aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
                region_name=AWS_REGION
            )
            print("✅ S3 client initialized")
        except Exception as e:
            print(f"⚠️  S3 client initialization failed: {e}")
            print("   (Continuing without S3 upload)")
    
    date_threshold = datetime.now() - timedelta(days=DAYS_BACK)
    print(f"\n🔍 Date threshold: {date_threshold.strftime('%Y-%m-%d')}")
    print(f"   Sources: {len(BLOG_SOURCES)}\n")
    
    total_scraped = 0
    results = {}
    
    for source_key, source_info in BLOG_SOURCES.items():
        icon = source_info["icon"]
        name = source_info["name"]
        directory_url = source_info["directory_url"]
        
        print(f"\n{icon} {name}")
        print(f"   {'─'*50}")
        print(f"   📍 {directory_url}")
        
        try:
            # Scrape directory page with link extraction
            print(f"   🔄 Scraping directory...")
            directory_result_raw = firecrawl_client.scrape(
                url=directory_url,
                formats=["markdown", "html", "links"],
                only_main_content=True
            )
            
            # Convert Document to dict
            directory_result = convert_document_to_dict(directory_result_raw)
            
            if not directory_result:
                print(f"   ❌ Failed to scrape directory")
                results[source_key] = {"status": "failed", "error": "No result returned"}
                continue
            
            # Extract and filter blog links
            all_links = directory_result.get('links', [])
            print(f"   📊 Total links extracted: {len(all_links)}")
            
            blog_links = filter_blog_links(all_links, source_key, directory_url)
            
            print(f"   ✅ Found {len(blog_links)} blog post links")
            
            # Display first few links
            if blog_links:
                print(f"   📋 Sample blog links:")
                for link in blog_links[:5]:
                    print(f"      • {link}")
            
            # Limit to max posts for testing
            post_urls = blog_links[:MAX_POSTS_PER_SOURCE]
            
            if not post_urls:
                print(f"   ⚠️  No blog posts found")
                results[source_key] = {"status": "no_posts", "blog_links": 0}
                continue
            
            # Scrape individual posts
            scraped_count = 0
            scraped_posts = []
            
            for post_url in post_urls:
                try:
                    # Add delay to be respectful
                    time.sleep(1)
                    
                    print(f"   📥 Scraping: {post_url[:60]}...")
                    
                    # Scrape post with HTML format
                    post_result_raw = firecrawl_client.scrape(
                        url=post_url,
                        formats=["html"],
                        only_main_content=True
                    )
                    
                    # Convert Document to dict
                    post_result = convert_document_to_dict(post_result_raw)
                    
                    if not post_result or not post_result.get('html'):
                        print(f"      ⚠️  No HTML returned")
                        continue
                    
                    html_content = post_result['html']
                    html_length = len(html_content)
                    
                    print(f"      ✅ Scraped ({html_length:,} bytes)")
                    
                    # Optionally upload to S3
                    if s3 and S3_SOURCE_BUCKET:
                        # Generate S3 key
                        url_path = urlparse(post_url).path.strip('/').replace('/', '_')
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        s3_key = f"blog-posts/{source_key}/{url_path}_{timestamp}.html"
                        
                        try:
                            s3.put_object(
                                Bucket=S3_SOURCE_BUCKET,
                                Key=s3_key,
                                Body=html_content.encode('utf-8'),
                                ContentType='text/html',
                                Metadata={
                                    'url': post_url[:1000],
                                    'source': source_key,
                                    'scraped_at': datetime.now().isoformat()
                                }
                            )
                            print(f"      ☁️  Uploaded to S3: {s3_key}")
                        except Exception as e:
                            print(f"      ⚠️  S3 upload failed: {str(e)[:50]}")
                    
                    scraped_count += 1
                    total_scraped += 1
                    scraped_posts.append({
                        'url': post_url,
                        'size': html_length
                    })
                    
                except Exception as e:
                    print(f"      ❌ Error: {str(e)[:100]}")
            
            print(f"   📊 Scraped {scraped_count}/{len(post_urls)} posts from {name}")
            
            results[source_key] = {
                "status": "success",
                "blog_links_found": len(blog_links),
                "posts_scraped": scraped_count,
                "posts": scraped_posts
            }
            
        except Exception as e:
            print(f"   ❌ Error scraping {name}: {str(e)[:100]}")
            results[source_key] = {"status": "error", "error": str(e)}
    
    # Summary
    print(f"\n{'='*60}")
    print(f"✅ TESTING COMPLETE")
    print(f"{'='*60}")
    print(f"   📥 Total posts scraped: {total_scraped}")
    print(f"   📦 S3 Bucket: {S3_SOURCE_BUCKET or 'Not configured'}")
    print(f"\n📊 Results by source:")
    
    for source_key, result in results.items():
        source_name = BLOG_SOURCES[source_key]["name"]
        status = result.get("status", "unknown")
        if status == "success":
            print(f"   ✅ {source_name}: {result['posts_scraped']} posts scraped ({result['blog_links_found']} links found)")
        elif status == "no_posts":
            print(f"   ⚠️  {source_name}: No posts found")
        else:
            print(f"   ❌ {source_name}: {status}")
    
    print(f"\n💡 Test script location: {__file__}")

if __name__ == "__main__":
    main() 