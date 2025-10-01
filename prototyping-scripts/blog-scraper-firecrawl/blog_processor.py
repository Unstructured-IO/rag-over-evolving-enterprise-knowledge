"""
Blog post processor for filtering, processing, and organizing scraped content.
"""
import json
import re
from datetime import datetime, timedelta, timezone
from dateutil import parser as date_parser
from typing import List, Dict, Any, Optional
from pathlib import Path

from config import DEFAULT_DAYS_BACK, MAX_POSTS_PER_SOURCE

class BlogPostProcessor:
    """Processes scraped blog posts, filters by date, and organizes content."""
    
    def __init__(self, days_back: int = DEFAULT_DAYS_BACK):
        """
        Initialize the blog post processor.
        
        Args:
            days_back: Number of days to look back for recent posts
        """
        self.days_back = days_back
        self.cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
        print(f"📅 Looking for posts newer than: {self.cutoff_date.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    
    def process_scraped_data(self, scraped_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process scraped blog directory data and extract recent posts.
        
        Args:
            scraped_data: Raw scraped data from Firecrawl
            
        Returns:
            Processed data with filtered blog posts
        """
        if not scraped_data.get('success', False):
            return {
                'success': False,
                'error': scraped_data.get('error', 'Unknown error'),
                'source_key': scraped_data.get('source_key', 'unknown')
            }
        
        source_key = scraped_data.get('source_key', 'unknown')
        blog_links = scraped_data.get('blog_links', [])
        
        print(f"🔍 Processing {len(blog_links)} blog links for {source_key}")
        
        # Extract blog post information from the scraped content
        blog_posts = self._extract_blog_posts_from_content(
            scraped_data.get('markdown', ''),
            scraped_data.get('html', ''),
            blog_links,
            source_key
        )
        
        # Filter posts by date (if date information is available)
        recent_posts = self._filter_recent_posts(blog_posts)
        
        # Limit number of posts
        if len(recent_posts) > MAX_POSTS_PER_SOURCE:
            recent_posts = recent_posts[:MAX_POSTS_PER_SOURCE]
            print(f"⚠️ Limited to {MAX_POSTS_PER_SOURCE} posts for {source_key}")
        
        return {
            'success': True,
            'source_key': source_key,
            'source_name': self._get_source_name(source_key),
            'scraped_at': scraped_data.get('scraped_at'),
            'cutoff_date': self.cutoff_date.isoformat(),
            'blog_posts': recent_posts,
            'total_found': len(blog_posts),
            'recent_count': len(recent_posts),
            'blog_links': blog_links[:MAX_POSTS_PER_SOURCE]  # Keep original links for reference
        }
    
    def process_individual_posts(self, scraped_posts: List[Dict[str, Any]], source_key: str) -> List[Dict[str, Any]]:
        """
        Process individually scraped blog posts.
        
        Args:
            scraped_posts: List of scraped individual blog posts
            source_key: Source identifier
            
        Returns:
            List of processed blog posts with extracted metadata
        """
        processed_posts = []
        
        for post_data in scraped_posts:
            if not post_data.get('success', False):
                print(f"⚠️ Skipping failed post: {post_data.get('url', 'unknown')}")
                continue
            
            processed_post = self._process_individual_post(post_data, source_key)
            if processed_post:
                processed_posts.append(processed_post)
        
        # Filter by date
        recent_posts = self._filter_recent_posts(processed_posts)
        
        print(f"✅ Processed {len(recent_posts)} recent posts from {len(scraped_posts)} scraped posts")
        return recent_posts
    
    def _extract_blog_posts_from_content(self, markdown: str, html: str, blog_links: List[str], source_key: str) -> List[Dict[str, Any]]:
        """
        Extract blog post information from scraped content.
        
        Args:
            markdown: Scraped markdown content
            html: Scraped HTML content
            blog_links: List of detected blog post URLs
            source_key: Source identifier
            
        Returns:
            List of extracted blog post information
        """
        blog_posts = []
        
        # Extract dates directly from HTML based on source-specific patterns
        extracted_dates = self._extract_dates_from_html(html, source_key)
        
        # Create blog post entries from links and try to match with dates
        for i, link in enumerate(blog_links):
            # Try to extract title from link or use a default
            title = self._extract_title_from_link(link)
            
            # Try to get corresponding date
            date_published = None
            if i < len(extracted_dates):
                date_published = extracted_dates[i]
            
            blog_post = {
                'url': link,
                'title': title,
                'date_published': date_published,
                'author': None,
                'excerpt': None,
                'source_key': source_key,
                'discovered_from_directory': True
            }
            
            blog_posts.append(blog_post)
        
        return blog_posts
    
    def _extract_dates_from_html(self, html: str, source_key: str) -> List[Optional[str]]:
        """
        Extract publication dates from HTML based on source-specific patterns.
        
        Args:
            html: HTML content from the directory page
            source_key: Source identifier (huggingface, deeplearning, openai)
            
        Returns:
            List of extracted dates in ISO format
        """
        dates = []
        
        if source_key == 'huggingface':
            # Pattern: <time datetime="2025-09-25T01:44:03" title="...">X days ago</time>
            pattern = r'<time[^>]*datetime=["\']([^"\']+)["\'][^>]*>'
            matches = re.findall(pattern, html)
            for match in matches:
                normalized_date = self._normalize_date(match)
                if normalized_date:
                    dates.append(normalized_date)
        
        elif source_key == 'openai':
            # Pattern: <time class="..." datetime="2025-09-15T10:00">Sep 15, 2025</time>
            pattern = r'<time[^>]*datetime=["\']([^"\']+)["\'][^>]*>'
            matches = re.findall(pattern, html)
            for match in matches:
                normalized_date = self._normalize_date(match)
                if normalized_date:
                    dates.append(normalized_date)
        
        elif source_key == 'deeplearning':
            # Pattern 1: Main featured article with bg-white
            # <div class="inline-flex rounded-md py-1 px-3 text-[13px] font-medium mb-3 relative z-10 bg-white text-slate-500">Sep 24, 2025</div>
            # Pattern 2: Regular articles with bg-slate-100
            # <div class="inline-flex rounded-md py-1 px-3 text-[13px] font-medium mb-3 relative z-10 bg-slate-100 text-slate-500">Sep 17, 2025</div>
            
            # More flexible pattern that catches both bg-white and bg-slate-100
            pattern = r'<div[^>]*class=["\'][^"\']*inline-flex[^"\']*font-medium[^"\']*bg-(?:white|slate-100)[^"\']*text-slate-500[^"\']*["\'][^>]*>([A-Za-z]{3}\s+\d{1,2},\s+\d{4})</div>'
            matches = re.findall(pattern, html)
            for match in matches:
                normalized_date = self._normalize_date(match)
                if normalized_date:
                    dates.append(normalized_date)
        
        return dates
    
    def _process_individual_post(self, post_data: Dict[str, Any], source_key: str) -> Optional[Dict[str, Any]]:
        """
        Process an individually scraped blog post.
        
        Args:
            post_data: Scraped post data from Firecrawl
            source_key: Source identifier
            
        Returns:
            Processed blog post data or None if processing fails
        """
        try:
            url = post_data.get('url', '')
            metadata = post_data.get('metadata', {})
            structured_data = post_data.get('structured_data', {})
            
            # Extract title
            title = (
                structured_data.get('title') or 
                metadata.get('title') or 
                self._extract_title_from_link(url)
            )
            
            # Extract publication date
            date_published = self._extract_date(structured_data, metadata, post_data.get('markdown', ''))
            
            # Extract author
            author = structured_data.get('author') or metadata.get('author')
            
            # Extract excerpt
            excerpt = (
                structured_data.get('excerpt') or 
                metadata.get('description') or
                self._extract_excerpt_from_markdown(post_data.get('markdown', ''))
            )
            
            # Extract tags
            tags = structured_data.get('tags') or []
            
            return {
                'url': url,
                'title': title,
                'date_published': date_published,
                'author': author,
                'excerpt': excerpt,
                'tags': tags,
                'source_key': source_key,
                'scraped_at': post_data.get('scraped_at'),
                'markdown': post_data.get('markdown', ''),
                'html': post_data.get('html', ''),
                'metadata': metadata,
                'structured_data': structured_data
            }
            
        except Exception as e:
            print(f"❌ Error processing post {post_data.get('url', 'unknown')}: {e}")
            return None
    
    def _extract_date(self, structured_data: Dict, metadata: Dict, markdown: str) -> Optional[str]:
        """Extract publication date from various sources."""
        # Try structured data first
        date_str = structured_data.get('date_published')
        if date_str:
            return self._normalize_date(date_str)
        
        # Try metadata
        for key in ['date', 'published_time', 'article:published_time', 'og:updated_time']:
            date_str = metadata.get(key)
            if date_str:
                return self._normalize_date(date_str)
        
        # Try to extract from markdown content
        date_patterns = [
            r'Published[:\s]+([A-Za-z]+\s+\d{1,2},\s+\d{4})',
            r'(\d{4}-\d{2}-\d{2})',
            r'([A-Za-z]+\s+\d{1,2},\s+\d{4})',
            r'(\d{1,2}/\d{1,2}/\d{4})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, markdown)
            if match:
                return self._normalize_date(match.group(1))
        
        return None
    
    def _normalize_date(self, date_str: str) -> Optional[str]:
        """Normalize date string to ISO format."""
        try:
            parsed_date = date_parser.parse(date_str)
            # Ensure timezone awareness
            if parsed_date.tzinfo is None:
                parsed_date = parsed_date.replace(tzinfo=timezone.utc)
            return parsed_date.isoformat()
        except Exception:
            return None
    
    def _filter_recent_posts(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter posts to only include recent ones."""
        recent_posts = []
        
        for post in posts:
            date_str = post.get('date_published')
            if not date_str:
                # If no date, assume it's recent (common for directory-only scraping)
                recent_posts.append(post)
                continue
            
            try:
                post_date = date_parser.parse(date_str)
                if post_date.tzinfo is None:
                    post_date = post_date.replace(tzinfo=timezone.utc)
                
                if post_date >= self.cutoff_date:
                    recent_posts.append(post)
            except Exception:
                # If date parsing fails, include the post
                recent_posts.append(post)
        
        # Sort by date (newest first) if dates are available
        def sort_key(post):
            date_str = post.get('date_published')
            if date_str:
                try:
                    return date_parser.parse(date_str)
                except Exception:
                    pass
            return datetime.min.replace(tzinfo=timezone.utc)
        
        recent_posts.sort(key=sort_key, reverse=True)
        return recent_posts
    

    
    def _extract_excerpt_from_markdown(self, markdown: str) -> Optional[str]:
        """Extract excerpt from markdown content."""
        if not markdown:
            return None
        
        # Find first paragraph that's not a header
        lines = markdown.split('\n')
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('!') and len(line) > 50:
                # Limit excerpt length
                return line[:200] + '...' if len(line) > 200 else line
        
        return None
    
    def _get_source_name(self, source_key: str) -> str:
        """Get human-readable source name."""
        source_names = {
            'huggingface': 'Hugging Face Blog',
            'deeplearning': 'DeepLearning.AI Batch',
            'openai': 'OpenAI News'
        }
        return source_names.get(source_key, source_key.title())
    
    def save_processed_data(self, processed_data: Dict[str, Any], output_dir: Path) -> Path:
        """
        Save processed data to JSON file.
        
        Args:
            processed_data: Processed blog data
            output_dir: Output directory
            
        Returns:
            Path to saved file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        source_key = processed_data.get('source_key', 'unknown')
        filename = f"{source_key}_posts_{timestamp}.json"
        
        output_file = output_dir / filename
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(processed_data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Saved processed data: {output_file}")
        return output_file 

    def _extract_title_from_link(self, link: str) -> str:
        """Extract a title from the blog post URL."""
        try:
            # Get the last part of the URL path
            path_parts = link.rstrip('/').split('/')
            if path_parts:
                # Get the last meaningful part
                title_part = path_parts[-1]
                
                # Clean up common URL patterns
                title_part = title_part.replace('-', ' ').replace('_', ' ')
                
                # Remove common file extensions
                if '.' in title_part:
                    title_part = title_part.split('.')[0]
                
                # Capitalize words
                title = ' '.join(word.capitalize() for word in title_part.split())
                
                return title if title else "Untitled Post"
        except:
            pass
        
        return "Untitled Post" 