"""
DeepLearning.AI blog parser for escaped HTML format.
"""

import logging
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class DeepLearningParser(BaseParser):
    """Parser for DeepLearning.AI's escaped HTML format."""
    
    def can_parse(self, html_content: str) -> bool:
        """Check if content is from DeepLearning.AI."""
        return 'deeplearning.ai' in html_content or 'batch' in html_content.lower()
    
    def extract_posts(self, html_content: str) -> List[Dict[str, Any]]:
        """Extract posts from DeepLearning.AI HTML."""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            posts = []
            
            # First, try to find posts by looking for date elements and their associated content
            date_elements = soup.find_all(text=lambda text: text and any(
                month in text for month in ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                                          'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            ) and '2025' in text)
            
            for date_text in date_elements:
                date_elem = date_text.parent if hasattr(date_text, 'parent') else None
                if not date_elem:
                    continue
                
                # Find the container for this date
                container = date_elem.find_parent(['article', 'div', 'section', 'a'])
                if not container:
                    continue
                
                # Look for a link in this container
                link = None
                if container.name == 'a':
                    link = container
                else:
                                        # Look for batch links in the container
                    links = container.find_all('a', href=True)
                    for l in links:
                        href = l.get('href', '')
                        # Look for actual post links, not tag pages
                        if '/the-batch/' in href and not any(skip in href for skip in ['tag/', '?', '#', '/tag/']):
                            # Skip the main batch page and tag pages
                            if not (href.endswith('/the-batch/') or href.endswith('/the-batch') or '/tag/' in href):
                                link = l
                                break
                
                if not link:
                    continue
                
                href = link.get('href', '')
                if not href:
                    continue
                
                # Extract title
                title = self._extract_title(link, container)
                if not title:
                    continue
                
                # Parse date
                date_obj = self.parse_date(date_text.strip()) if date_text else None
                
                # Clean URL
                url = self.clean_url(href, 'https://www.deeplearning.ai')
                
                posts.append({
                    'title': title,
                    'url': url,
                    'date': date_obj,
                    'source': self.source_name,
                    'slug': self.extract_slug_from_url(url)
                })
            
            # Fallback: DeepLearning.AI uses "The Batch" for their blog
            if not posts:
                batch_links = soup.find_all('a', href=True)
                
                for link in batch_links:
                    href = link.get('href', '')
                    if not href:
                        continue
                    
                    # Look for batch article patterns
                    if '/the-batch/' in href and not any(skip in href for skip in ['tag/', '?', '#', '/tag/']):
                        # Skip the main batch page and tag pages
                        if href.endswith('/the-batch/') or href.endswith('/the-batch') or '/tag/' in href:
                            continue
                        
                        # Extract title
                        title = self._extract_title(link)
                        if not title:
                            continue
                        
                        # Clean URL
                        url = self.clean_url(href, 'https://www.deeplearning.ai')
                        
                        posts.append({
                            'title': title,
                            'url': url,
                            'date': None,  # Will be filled later
                            'source': self.source_name,
                            'slug': self.extract_slug_from_url(url)
                        })
            
            # Remove duplicates
            seen_urls = set()
            unique_posts = []
            for post in posts:
                if post['url'] not in seen_urls:
                    seen_urls.add(post['url'])
                    unique_posts.append(post)
            
            logger.info(f"Found {len(unique_posts)} DeepLearning.AI blog posts")
            return unique_posts
            
        except Exception as e:
            logger.error(f"Error parsing DeepLearning.AI content: {e}")
            return []
    
    def _extract_title(self, link, container=None) -> str:
        """Extract title from a blog post link."""
        # Try to get title from the link text
        title = link.get_text(strip=True)
        if title and len(title) > 5 and title.lower() not in ['the batch', 'read more']:
            return title
        
        # Try to find title in the provided container or parent elements
        search_container = container or link.find_parent(['article', 'div', 'section'])
        if search_container:
            # Look for headings in the container
            for tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                heading = search_container.find(tag)
                if heading:
                    title = heading.get_text(strip=True)
                    if title and len(title) > 5 and title.lower() not in ['the batch', 'read more']:
                        return title
            
            # Look for elements with title-like classes
            for selector in ['[class*="title"]', '[class*="heading"]', '[class*="headline"]']:
                title_elem = search_container.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    if title and len(title) > 5 and title.lower() not in ['the batch', 'read more']:
                        return title
        
        # Fallback: extract from URL slug
        href = link.get('href', '')
        if href:
            parts = [part for part in href.split('/') if part]
            if parts:
                slug = parts[-1]
                # Convert slug to readable title
                title = slug.replace('-', ' ').replace('_', ' ')
                title = ' '.join(word.capitalize() for word in title.split())
                return title
        
        return "Unknown Title" 