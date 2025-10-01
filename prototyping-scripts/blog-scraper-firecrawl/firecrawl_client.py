"""
Firecrawl client wrapper for blog scraping operations.
"""
import re
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from firecrawl import Firecrawl
from pydantic import BaseModel
from dateutil import parser as date_parser

from config import (
    FIRECRAWL_API_KEY,
    FIRECRAWL_TIMEOUT,
    DEFAULT_OUTPUT_FORMATS,
    REQUEST_DELAY
)

class BlogPostSchema(BaseModel):
    """Pydantic schema for extracting blog post information."""
    title: str
    date_published: Optional[str] = None
    author: Optional[str] = None
    excerpt: Optional[str] = None
    url: str
    tags: Optional[List[str]] = None

class FirecrawlBlogClient:
    """Firecrawl client specifically designed for blog scraping."""
    
    def __init__(self):
        """Initialize the Firecrawl client."""
        try:
            self.client = Firecrawl(api_key=FIRECRAWL_API_KEY)
            print(f"✅ Firecrawl client initialized successfully")
        except Exception as e:
            print(f"❌ Error initializing Firecrawl client: {e}")
            raise
    
    def _convert_document_to_dict(self, doc) -> dict:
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
    
    def _extract_dates_from_markdown(self, markdown: str, source_key: str) -> List[Tuple[str, Optional[datetime]]]:
        """
        Extract dates from markdown content based on source-specific patterns.
        
        Args:
            markdown: Markdown content from directory page
            source_key: Source identifier
            
        Returns:
            List of tuples (text_snippet, parsed_date)
        """
        dates = []
        
        if source_key == 'huggingface':
            # Pattern 1: Relative dates like "7 days ago"
            relative_pattern = r'(\d+)\s+(day|days|hour|hours)\s+ago'
            for match in re.finditer(relative_pattern, markdown):
                count = int(match.group(1))
                unit = match.group(2)
                if 'day' in unit:
                    date = datetime.now() - timedelta(days=count)
                else:  # hours
                    date = datetime.now() - timedelta(hours=count)
                dates.append((match.group(0), date))
            
            # Pattern 2: Absolute dates like "September 29, 2025" or "Sep 29, 2025"
            absolute_pattern = r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}'
            for match in re.finditer(absolute_pattern, markdown):
                try:
                    date = date_parser.parse(match.group(0))
                    dates.append((match.group(0), date))
                except:
                    pass
        
        elif source_key == 'deeplearning':
            # Pattern: [Sep 24, 2025]
            pattern = r'\[(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}\]'
            for match in re.finditer(pattern, markdown):
                try:
                    # Remove brackets for parsing
                    date_str = match.group(0)[1:-1]
                    date = datetime.strptime(date_str, '%b %d, %Y')
                    dates.append((match.group(0), date))
                except:
                    pass
        
        elif source_key == 'anthropic':
            # Pattern: Sep 29, 2025 (no brackets)
            pattern = r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}'
            for match in re.finditer(pattern, markdown):
                try:
                    date = datetime.strptime(match.group(0), '%b %d, %Y')
                    dates.append((match.group(0), date))
                except:
                    pass
        
        elif source_key == 'openai':
            # Pattern: ResearchSep 30, 2025 or ProductAug 28, 2025
            pattern = r'(Research|Product|Release|Company|Global Affairs|Publication|Safety)(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}'
            for match in re.finditer(pattern, markdown):
                try:
                    # Extract just the date portion (skip category label)
                    date_str = match.group(0)
                    # Find where the month starts
                    for month in ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']:
                        if month in date_str:
                            date_str = date_str[date_str.index(month):]
                            break
                    date = datetime.strptime(date_str, '%b %d, %Y')
                    dates.append((match.group(0), date))
                except:
                    pass
        
        elif source_key == 'google':
            # Google doesn't have dates in directory page
            pass
        
        return dates
    
    def _associate_dates_with_links(self, markdown: str, links: List[str], dates: List[Tuple[str, Optional[datetime]]], source_key: str) -> Dict[str, Optional[datetime]]:
        """
        Associate extracted dates with blog post URLs.
        
        Args:
            markdown: Markdown content
            links: List of blog post URLs
            dates: List of (text_snippet, parsed_date) tuples
            source_key: Source identifier
            
        Returns:
            Dictionary mapping URL to date
        """
        url_dates = {}
        
        # Special handling for DeepLearning.AI
        if source_key == 'deeplearning':
            # For DeepLearning.AI, dates are in tag URLs like /tag/sep-24-2025/
            # and appear before groups of articles in the links array
            import re
            current_date = None
            
            for link in links:
                # Check if this is a tag URL with a date
                tag_match = re.search(r'/tag/([a-z]{3})-(\d{1,2})-(\d{4})', link, re.I)
                if tag_match:
                    # Parse the date from the tag URL
                    month_abbr, day, year = tag_match.groups()
                    try:
                        date_str = f"{month_abbr.capitalize()} {day}, {year}"
                        current_date = datetime.strptime(date_str, '%b %d, %Y')
                    except:
                        pass
                # Assign current date to article URLs
                url_dates[link] = current_date
            
            return url_dates
        
        # Default proximity-based association for other sources
        for link in links:
            # Find the position of the link in markdown
            link_pos = markdown.find(link)
            if link_pos == -1:
                # Try finding just the path portion
                from urllib.parse import urlparse
                path = urlparse(link).path
                link_pos = markdown.find(path)
            
            if link_pos == -1:
                url_dates[link] = None
                continue
            
            # Find the closest date before the link
            closest_date = None
            min_distance = float('inf')
            
            for date_text, date_obj in dates:
                date_pos = markdown.rfind(date_text, 0, link_pos + 200)  # Look in nearby context
                if date_pos != -1:
                    distance = link_pos - date_pos
                    if 0 <= distance < min_distance:
                        min_distance = distance
                        closest_date = date_obj
            
            url_dates[link] = closest_date
        
        return url_dates
    
    def scrape_blog_directory(self, url: str, source_key: str) -> Dict[str, Any]:
        """
        Scrape a blog directory page to get blog post links and metadata.
        
        Args:
            url: URL of the blog directory page
            source_key: Key identifier for the source (e.g., 'huggingface')
            
        Returns:
            Dictionary containing scraped data and metadata
        """
        try:
            print(f"🔥 Scraping blog directory: {url}")
            
            # Scrape the directory page
            result = self.client.scrape(
                url=url,
                formats=DEFAULT_OUTPUT_FORMATS + ["links"],
                timeout=FIRECRAWL_TIMEOUT,
                only_main_content=True
            )
            
            # Convert Document object to dict
            data = self._convert_document_to_dict(result)
            
            # Extract links that look like blog posts
            links = data.get('links', [])
            blog_links = self._filter_blog_links(links, source_key, url)
            
            # Extract dates from markdown
            markdown = data.get('markdown', '')
            dates = self._extract_dates_from_markdown(markdown, source_key)
            
            # Associate dates with links (use full links array for context, like DeepLearning.AI tag URLs)
            url_dates = self._associate_dates_with_links(markdown, links, dates, source_key)
            
            # Create post objects with URLs and dates (only for actual blog posts, not tag URLs)
            blog_posts = [
                {
                    'url': url,
                    'date_published': url_dates.get(url).isoformat() if url_dates.get(url) else None
                }
                for url in blog_links
            ]
            
            print(f"✅ Found {len(blog_links)} potential blog post links")
            print(f"📅 Extracted dates for {sum(1 for p in blog_posts if p['date_published'])} posts")
            
            return {
                'success': True,
                'url': url,
                'source_key': source_key,
                'scraped_at': datetime.now().isoformat(),
                'markdown': markdown,
                'html': data.get('html', ''),
                'metadata': data.get('metadata', {}),
                'blog_links': blog_links,
                'blog_posts': blog_posts,  # New: posts with dates
                'total_links': len(links)
            }
            
        except Exception as e:
            print(f"❌ Error scraping blog directory {url}: {e}")
            return {'success': False, 'error': str(e)}
    
    def scrape_blog_post(self, url: str) -> Dict[str, Any]:
        """
        Scrape an individual blog post.
        
        Args:
            url: URL of the blog post
            
        Returns:
            Dictionary containing scraped blog post data
        """
        try:
            print(f"📄 Scraping blog post: {url}")
            
            # Add a delay to be respectful
            time.sleep(REQUEST_DELAY)
            
            # Scrape the blog post with structured data extraction
            result = self.client.scrape(
                url=url,
                formats=[
                    "markdown",
                    "html",
                    {
                        "type": "json",
                        "schema": BlogPostSchema
                    }
                ],
                timeout=FIRECRAWL_TIMEOUT,
                only_main_content=True
            )
            
            # Convert Document object to dict
            data = self._convert_document_to_dict(result)
            
            return {
                'success': True,
                'url': url,
                'scraped_at': datetime.now().isoformat(),
                'markdown': data.get('markdown', ''),
                'html': data.get('html', ''),
                'structured_data': data.get('json', {}),
                'metadata': data.get('metadata', {})
            }
            
        except Exception as e:
            print(f"❌ Error scraping blog post {url}: {e}")
            return {'success': False, 'error': str(e), 'url': url}
    
    def batch_scrape_posts(self, urls: List[str]) -> List[Dict[str, Any]]:
        """
        Scrape multiple blog posts using Firecrawl's batch scraping.
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of scraped blog post data
        """
        try:
            print(f"🔥 Batch scraping {len(urls)} blog posts...")
            
            # Use Firecrawl's batch scraping feature
            job = self.client.batch_scrape(
                urls,
                formats=[
                    "markdown",
                    "html",
                    {
                        "type": "json",
                        "schema": BlogPostSchema
                    }
                ],
                poll_interval=5,
                wait_timeout=300  # 5 minutes
            )
            
            results = []
            # job is iterable, containing Document objects
            for item in job:
                item_dict = self._convert_document_to_dict(item)
                processed_item = {
                    'success': True,
                    'url': item_dict.get('metadata', {}).get('sourceURL', ''),
                    'scraped_at': datetime.now().isoformat(),
                    'markdown': item_dict.get('markdown', ''),
                    'html': item_dict.get('html', ''),
                    'structured_data': item_dict.get('json', {}),
                    'metadata': item_dict.get('metadata', {})
                }
                results.append(processed_item)
            
            print(f"✅ Batch scraping completed: {len(results)} posts processed")
            return results
            
        except Exception as e:
            print(f"❌ Error in batch scraping: {e}")
            # Fallback to individual scraping
            print("🔄 Falling back to individual scraping...")
            return [self.scrape_blog_post(url) for url in urls]
    
    def _filter_blog_links(self, links: List[str], source_key: str, directory_url: str) -> List[str]:
        """
        Filter links to find those that look like blog posts.
        Ensures all links are from the same domain as the directory.
        
        Args:
            links: List of all links found on the page
            source_key: Source identifier to apply source-specific filtering
            directory_url: The directory URL to extract domain from
            
        Returns:
            List of filtered blog post URLs
        """
        from urllib.parse import urlparse
        
        # Blacklist of specific URLs to exclude
        EXCLUDED_URLS = [
            'https://huggingface.co/blog/community',
            'https://anthropic.com/press-kit',
            'https://blog.google/newsletter-subscribe/',
        ]
        
        # Extract domain from directory URL
        directory_domain = urlparse(directory_url).netloc
        
        blog_links = []
        
        for link in links:
            if not isinstance(link, str):
                continue
            
            # Skip mailto: and other non-HTTP protocols
            if not link.startswith('http'):
                continue
            
            # Extract domain from link
            link_domain = urlparse(link).netloc
            
            # Only include links from the same domain as the directory
            if link_domain != directory_domain:
                continue
            
            # Source-specific filtering with improved rules
            if source_key == 'huggingface':
                # Must have /blog/ and have content after it (not just user profiles)
                if '/blog/' in link:
                    # Exclude user profiles (e.g., huggingface.co/username without /blog/)
                    # Blog posts have structure: /blog/[author]/[slug] or /blog/[slug]
                    blog_parts = link.split('/blog/')
                    if len(blog_parts) > 1 and blog_parts[1].strip('/'):
                        blog_links.append(link)
                        
            elif source_key == 'deeplearning':
                # Must have /the-batch/ but NOT /tag/ (tag pages are for date extraction only)
                if '/the-batch/' in link and '/tag/' not in link:
                    blog_links.append(link)
                    
            elif source_key == 'anthropic':
                # Include both /news/ and /research/ posts
                if '/news/' in link or '/research/' in link:
                    blog_links.append(link)
                    
            elif source_key == 'google':
                # Must have /google-deepmind/ AND have a slug after it
                if '/google-deepmind/' in link:
                    # Exclude directory root (ends with /google-deepmind/)
                    if not link.rstrip('/').endswith('/google-deepmind'):
                        slug = link.split('/google-deepmind/')[-1].strip('/')
                        if slug:
                            blog_links.append(link)
                            
            elif source_key in ['openai', 'openai-research']:
                # OpenAI uses /index/ for actual articles
                if '/index/' in link:
                    # Exclude category pages
                    category_pages = ['/product-releases/', '/research/', '/safety-alignment/', '/news/']
                    is_category = any(link.endswith(cat) for cat in category_pages)
                    if not is_category:
                        blog_links.append(link)
        
        # Remove excluded URLs
        blog_links = [link for link in blog_links if link not in EXCLUDED_URLS]
        
        # Remove duplicates and sort
        return sorted(list(set(blog_links)))
    
    def test_connection(self) -> bool:
        """Test the Firecrawl API connection."""
        try:
            print("🧪 Testing Firecrawl API connection...")
            
            # Test with a simple page
            result = self.client.scrape(
                url="https://firecrawl.dev",
                formats=["markdown"],
                timeout=30000
            )
            
            # Convert to dict and check if we got content
            data = self._convert_document_to_dict(result)
            if data.get('markdown'):
                print("✅ Firecrawl API connection successful")
                return True
            else:
                print("❌ Firecrawl API connection failed - no content received")
                return False
                
        except Exception as e:
            print(f"❌ Firecrawl API connection test failed: {e}")
            return False

def test_client():
    """Test the Firecrawl client functionality."""
    try:
        client = FirecrawlBlogClient()
        
        # Test connection
        if not client.test_connection():
            print("❌ Connection test failed")
            return False
        
        print("✅ Firecrawl blog client test completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Client test failed: {e}")
        return False

if __name__ == "__main__":
    test_client() 