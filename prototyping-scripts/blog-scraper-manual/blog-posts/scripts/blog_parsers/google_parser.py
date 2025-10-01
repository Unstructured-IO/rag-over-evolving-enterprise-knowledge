"""
Google DeepMind blog parser for standard HTML format.
"""

import logging
import re
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class GoogleParser(BaseParser):
    """Parser for Google DeepMind's blog format."""
    
    def can_parse(self, html_content: str) -> bool:
        """Check if content is from Google DeepMind blog."""
        return 'blog.google' in html_content and 'deepmind' in html_content.lower()
    
    def extract_posts(self, html_content: str) -> List[Dict[str, Any]]:
        """Extract posts from Google DeepMind HTML."""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            posts = []
            
            # Look for links that match Google DeepMind blog post pattern
            # Based on the analysis, we found links like: https://blog.google/technology/google-deepmind/ancestra-behind-the-scenes/
            deepmind_links = soup.find_all('a', href=re.compile(r'blog\.google.*google-deepmind/[^/]+/?$'))
            
            for link in deepmind_links:
                href = link.get('href', '')
                if not href:
                    continue
                
                # Skip the main category page
                if href.endswith('/google-deepmind/') or href.endswith('/google-deepmind'):
                    continue
                
                # Extract title
                title = self._extract_title(link)
                if not title:
                    continue
                
                # Clean URL
                url = self.clean_url(href, 'https://blog.google')
                
                posts.append({
                    'title': title,
                    'url': url,
                    'date': None,  # Will be filled later
                    'source': self.source_name,
                    'slug': self.extract_slug_from_url(url)
                })
            
            # Also look for relative links
            relative_links = soup.find_all('a', href=re.compile(r'^/technology/google-deepmind/[^/]+/?$'))
            
            for link in relative_links:
                href = link.get('href', '')
                if not href or href.endswith('/google-deepmind/'):
                    continue
                
                # Extract title
                title = self._extract_title(link)
                if not title:
                    continue
                
                # Build full URL
                url = f"https://blog.google{href}"
                
                posts.append({
                    'title': title,
                    'url': url,
                    'date': None,  # Will be filled later
                    'source': self.source_name,
                    'slug': self.extract_slug_from_url(url)
                })
            
            # Remove duplicates based on URL
            seen_urls = set()
            unique_posts = []
            for post in posts:
                if post['url'] not in seen_urls:
                    seen_urls.add(post['url'])
                    unique_posts.append(post)
            
            logger.info(f"Found {len(unique_posts)} Google DeepMind blog posts")
            return unique_posts
            
        except Exception as e:
            logger.error(f"Error parsing Google DeepMind content: {e}")
            return []
    
    def _extract_title(self, link) -> str:
        """Extract title from a blog post link."""
        # Try to get title from the link text
        title = link.get_text(strip=True)
        if title and len(title) > 5 and not title.lower() in ['read more', 'learn more', 'deepmind']:
            return title
        
        # Try to find title in nearby elements
        parent = link.find_parent(['article', 'div', 'section'])
        if parent:
            # Look for headings in the parent
            for tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                heading = parent.find(tag)
                if heading:
                    title = heading.get_text(strip=True)
                    if title and len(title) > 5:
                        return title
        
        # Try to find title in sibling elements
        next_sibling = link.find_next_sibling()
        if next_sibling and next_sibling.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            title = next_sibling.get_text(strip=True)
            if title and len(title) > 5:
                return title
        
        # Fallback: extract from URL slug
        href = link.get('href', '')
        if href:
            # Extract the last meaningful part of the URL
            parts = [part for part in href.split('/') if part]
            if parts:
                slug = parts[-1]
                # Convert slug to readable title
                title = slug.replace('-', ' ').replace('_', ' ')
                title = ' '.join(word.capitalize() for word in title.split())
                return title
        
        return "Unknown Title" 