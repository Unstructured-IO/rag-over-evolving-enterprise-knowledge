"""
Hugging Face blog parser for standard HTML format.
"""

import logging
import re
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class HuggingFaceParser(BaseParser):
    """Parser for Hugging Face's standard HTML blog format."""
    
    def can_parse(self, html_content: str) -> bool:
        """Check if content is from Hugging Face blog."""
        return 'huggingface.co/blog' in html_content or 'hf.co/blog' in html_content
    
    def extract_posts(self, html_content: str) -> List[Dict[str, Any]]:
        """Extract posts from Hugging Face HTML."""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            posts = []
            
            # First, try to find posts with dates by looking for date patterns
            date_spans = soup.find_all('span', class_='truncate')
            
            for date_span in date_spans:
                date_text = date_span.get_text(strip=True)
                # Look for date patterns like "September 22, 2025"
                if any(month in date_text for month in ['January', 'February', 'March', 'April', 'May', 'June',
                                                       'July', 'August', 'September', 'October', 'November', 'December']) and '2025' in date_text:
                    
                    # Find the associated blog post link
                    container = date_span.find_parent(['div', 'article', 'section'])
                    if not container:
                        continue
                    
                    # Look for blog links in this container
                    blog_link = container.find('a', href=re.compile(r'/blog/[^/]+$'))
                    if not blog_link:
                        continue
                    
                    href = blog_link.get('href', '')
                    if not href or href in ['/blog', '/blog/']:
                        continue
                        
                    # Skip category/tag pages
                    if any(skip in href for skip in ['?tag=', '/tag/', 'feed.xml']):
                        continue
                    
                    # Extract title
                    title = self._extract_title(blog_link, container)
                    if not title:
                        continue
                    
                    # Parse date
                    date_obj = self.parse_date(date_text) if date_text else None
                    
                    # Clean URL
                    url = self.clean_url(href, 'https://huggingface.co')
                    
                    # Extract slug for filename
                    slug = self.extract_slug_from_url(url)
                    
                    posts.append({
                        'title': title,
                        'url': url,
                        'date': date_obj,
                        'source': self.source_name,
                        'slug': slug
                    })
            
            # Fallback: Find blog post links that match the pattern /blog/[slug]
            if not posts:
                blog_links = soup.find_all('a', href=re.compile(r'/blog/[^/]+$'))
                
                for link in blog_links:
                    href = link.get('href', '')
                    if not href or href in ['/blog', '/blog/']:
                        continue
                        
                    # Skip category/tag pages
                    if any(skip in href for skip in ['?tag=', '/tag/', 'feed.xml']):
                        continue
                    
                    # Extract title from link text or nearby elements
                    title = self._extract_title(link)
                    if not title:
                        continue
                    
                    # Clean URL
                    url = self.clean_url(href, 'https://huggingface.co')
                    
                    # Extract slug for filename
                    slug = self.extract_slug_from_url(url)
                    
                    # For Hugging Face, we'll need to get the date from the individual post
                    # For now, add all posts and let date filtering happen later
                    posts.append({
                        'title': title,
                        'url': url,
                        'date': None,  # Will be filled in later by individual post check
                        'source': self.source_name,
                        'slug': slug
                    })
            
            # Remove duplicates
            seen_urls = set()
            unique_posts = []
            for post in posts:
                if post['url'] not in seen_urls:
                    seen_urls.add(post['url'])
                    unique_posts.append(post)
            
            logger.info(f"Found {len(unique_posts)} Hugging Face blog posts")
            return unique_posts
            
        except Exception as e:
            logger.error(f"Error parsing Hugging Face content: {e}")
            return []
    
    def _extract_title(self, link, container=None) -> str:
        """Extract title from a blog post link."""
        # Try to get title from the link text
        title = link.get_text(strip=True)
        if title and len(title) > 5:  # Reasonable title length
            return title
        
        # Try to find title in the provided container or nearby elements
        search_container = container or link.find_parent(['div', 'article', 'section'])
        
        if search_container:
            # Look for any heading in the container
            for tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                heading = search_container.find(tag)
                if heading:
                    title = heading.get_text(strip=True)
                    if title and len(title) > 5:
                        return title
            
            # Look for elements with title-like classes
            for selector in ['[class*="title"]', '[class*="heading"]', '[class*="headline"]']:
                title_elem = search_container.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    if title and len(title) > 5:
                        return title
        
        # Try to find title in immediate parent if no container provided
        if not container:
            for tag in ['h1', 'h2', 'h3', 'h4']:
                heading = link.find_parent().find(tag)
                if heading:
                    title = heading.get_text(strip=True)
                    if title:
                        return title
        
        # Fallback: extract from URL slug
        href = link.get('href', '')
        if href:
            slug = href.split('/')[-1]
            # Convert slug to readable title
            title = slug.replace('-', ' ').replace('_', ' ')
            title = ' '.join(word.capitalize() for word in title.split())
            return title
        
        return "Unknown Title" 