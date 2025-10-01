"""
OpenAI blog parser for JavaScript/Next.js format.
"""

import logging
import re
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class OpenAIParser(BaseParser):
    """Parser for OpenAI's JavaScript-heavy blog format."""
    
    def can_parse(self, html_content: str) -> bool:
        """Check if content is from OpenAI blog."""
        return 'openai.com/news' in html_content
    
    def extract_posts(self, html_content: str) -> List[Dict[str, Any]]:
        """Extract posts from OpenAI HTML."""
        try:
            # Check if this is a 404 page
            if '404' in html_content and 'Scroll meets open sky' in html_content:
                logger.warning("OpenAI directory page returned 404 - URL may be incorrect")
                return []
            
            soup = BeautifulSoup(html_content, 'html.parser')
            posts = []
            
            # Try to find embedded JSON data (similar to Anthropic)
            script_tags = soup.find_all('script')
            for script in script_tags:
                script_content = script.get_text()
                if 'self.__next_f.push' in script_content and 'title' in script_content:
                    # Try to extract posts from Next.js data
                    extracted_posts = self._extract_from_nextjs(script_content)
                    posts.extend(extracted_posts)
            
            # If no Next.js data found, try regular HTML parsing
            if not posts:
                posts = self._extract_from_html(soup)
            
            logger.info(f"Found {len(posts)} OpenAI blog posts")
            return posts
            
        except Exception as e:
            logger.error(f"Error parsing OpenAI content: {e}")
            return []
    
    def _extract_from_nextjs(self, script_content: str) -> List[Dict[str, Any]]:
        """Extract posts from Next.js embedded data."""
        posts = []
        try:
            # Look for JSON data that might contain blog posts
            json_patterns = [
                r'"title":\s*"([^"]+)".*?"url":\s*"([^"]+)"',
                r'"headline":\s*"([^"]+)".*?"slug":\s*"([^"]+)"',
            ]
            
            for pattern in json_patterns:
                matches = re.finditer(pattern, script_content, re.DOTALL)
                for match in matches:
                    title = match.group(1)
                    url_or_slug = match.group(2)
                    
                    # Build full URL if needed
                    if url_or_slug.startswith('/'):
                        url = f"https://openai.com{url_or_slug}"
                    elif not url_or_slug.startswith('http'):
                        url = f"https://openai.com/news/{url_or_slug}"
                    else:
                        url = url_or_slug
                    
                    # Skip if not a news or index URL
                    if not any(path in url for path in ['/news/', '/index/']):
                        continue
                    
                    posts.append({
                        'title': title,
                        'url': url,
                        'date': None,  # Will be filled later
                        'source': self.source_name,
                        'slug': self.extract_slug_from_url(url)
                    })
            
        except Exception as e:
            logger.warning(f"Error extracting from Next.js data: {e}")
        
        return posts
    
    def _extract_from_html(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract posts from regular HTML structure."""
        posts = []
        
        # Look for time elements with datetime attributes (these contain the dates)
        time_elements = soup.find_all('time', attrs={'datetime': True})
        
        for time_elem in time_elements:
            # Find the associated link - look for parent or sibling elements
            link = None
            
            # Try to find a link in the same container
            parent = time_elem.find_parent(['div', 'article', 'section', 'a'])
            if parent:
                if parent.name == 'a':
                    link = parent
                else:
                    link = parent.find('a', href=re.compile(r'/(news|index)/[^/]+/?$'))
            
            if not link:
                # Try to find nearby links
                for sibling in time_elem.find_next_siblings(['a', 'div'], limit=5):
                    if sibling.name == 'a':
                        link = sibling
                        break
                    else:
                        link = sibling.find('a', href=re.compile(r'/(news|index)/[^/]+/?$'))
                        if link:
                            break
            
            if not link:
                continue
                
            href = link.get('href', '')
            if not href or not any(path in href for path in ['/news/', '/index/']):
                continue
            
            # Skip navigation links and category pages
            if any(skip in href for skip in ['?', '#', 'category', 'tag', '/news/company-announcements/', '/news/research/', '/news/product-releases/', '/news/safety-alignment/', '/news/security/', '/news/global-affairs/']):
                if href.count('/') <= 3:  # These are category pages, not individual posts
                    continue
            
            # Skip the main news or index pages
            if href.endswith('/news/') or href.endswith('/news') or href.endswith('/index/') or href.endswith('/index'):
                continue
            
            # Extract title from the link or nearby heading
            title = link.get_text(strip=True)
            if not title or len(title) < 5:
                # Look for title in parent container
                container = link.find_parent(['div', 'article', 'section'])
                if container:
                    # Try various heading tags and title-like elements
                    for selector in ['h1', 'h2', 'h3', 'h4', '[class*="title"]', '[class*="heading"]']:
                        heading = container.select_one(selector)
                        if heading and heading.get_text(strip=True):
                            title = heading.get_text(strip=True)
                            break
            
            if not title or len(title) < 5:
                continue
            
            # Extract date
            date_str = time_elem.get('datetime', '')
            date_obj = self.parse_date(date_str) if date_str else None
            
            # Build full URL
            url = self.clean_url(href, 'https://openai.com')
            
            posts.append({
                'title': title,
                'url': url,
                'date': date_obj,
                'source': self.source_name,
                'slug': self.extract_slug_from_url(url)
            })
        
        # Also try the original approach as fallback
        if not posts:
            news_links = soup.find_all('a', href=re.compile(r'/(news|index)/[^/]+/?$'))
            
            for link in news_links:
                href = link.get('href', '')
                if not href:
                    continue
                
                # Skip navigation/category links and main pages
                if any(skip in href for skip in ['?', '#', 'category', 'tag']):
                    continue
                
                # Skip the main news or index pages
                if href.endswith('/news/') or href.endswith('/news') or href.endswith('/index/') or href.endswith('/index'):
                    continue
                    
                # Skip category pages (these are the ones the user mentioned)
                if any(category in href for category in ['/news/company-announcements/', '/news/research/', '/news/product-releases/', '/news/safety-alignment/', '/news/security/', '/news/global-affairs/']):
                    continue
                
                # Extract title
                title = link.get_text(strip=True)
                if not title or len(title) < 5:
                    # Try to find title in nearby elements
                    parent = link.find_parent(['div', 'article', 'section'])
                    if parent:
                        for tag in ['h1', 'h2', 'h3', 'h4']:
                            heading = parent.find(tag)
                            if heading:
                                title = heading.get_text(strip=True)
                                break
                
                if not title or len(title) < 5:
                    continue
                
                # Build full URL
                url = self.clean_url(href, 'https://openai.com')
                
                posts.append({
                    'title': title,
                    'url': url,
                    'date': None,  # Will be filled later
                    'source': self.source_name,
                    'slug': self.extract_slug_from_url(url)
                })
        
        return posts 