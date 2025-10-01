"""
Anthropic blog parser for Next.js JSON format.
"""

import json
import re
import logging
from typing import List, Dict, Any
from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class AnthropicParser(BaseParser):
    """Parser for Anthropic's Next.js blog format."""
    
    def can_parse(self, html_content: str) -> bool:
        """Check if content contains Anthropic's JSON format."""
        return (
            'publishedOn' in html_content and 
            '_type\\":\\"post' in html_content and
            'self.__next_f.push' in html_content
        )
    
    def extract_posts(self, html_content: str) -> List[Dict[str, Any]]:
        """Extract posts from Anthropic's Next.js JSON format."""
        try:
            # Find all self.__next_f.push() calls
            push_pattern = r'self\.__next_f\.push\(\[1,"([^"]+)"\]\)'
            matches = list(re.finditer(push_pattern, html_content))
            
            if not matches:
                logger.warning("No self.__next_f.push calls found")
                return []
            
            # Find the largest push call that contains post data
            largest_match = None
            largest_size = 0
            
            for match in matches:
                content = match.group(1)
                if '_type' in content and 'post' in content and len(content) > largest_size:
                    largest_match = match
                    largest_size = len(content)
            
            if not largest_match:
                logger.warning("No push call with post data found")
                return []
            
            # Extract and unescape the JSON string
            json_str = largest_match.group(1)
            json_str = json_str.replace('\\"', '"').replace('\\\\', '\\')
            
            # Find the main JSON object
            json_match = re.search(r'\{.*\}', json_str, re.DOTALL)
            if not json_match:
                logger.warning("No JSON object found in push call")
                return []
            
            main_json_str = json_match.group(0)
            
            try:
                data = json.loads(main_json_str)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON: {e}")
                return []
            
            # Find the posts array in the nested structure
            posts_data = self._find_posts_array(data)
            if not posts_data:
                logger.warning("No posts array found in JSON data")
                return []
            
            posts = []
            for post_data in posts_data:
                try:
                    post = self._extract_post_from_data(post_data)
                    if post and self.is_recent_post(post['date']):
                        posts.append(post)
                except Exception as e:
                    logger.warning(f"Error processing post: {e}")
                    continue
            
            logger.info(f"Found {len(posts)} recent Anthropic blog posts")
            return posts
            
        except Exception as e:
            logger.error(f"Error parsing Anthropic content: {e}")
            return []
    
    def _find_posts_array(self, data, path="") -> List[Dict]:
        """Recursively find the posts array in nested JSON."""
        if isinstance(data, dict):
            # Check if this dict is a post
            if data.get('_type') == 'post':
                return [data]
            
            # Look for arrays that might contain posts
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    result = self._find_posts_array(value, f"{path}.{key}")
                    if result:
                        return result
        
        elif isinstance(data, list):
            posts = []
            for i, item in enumerate(data):
                if isinstance(item, dict):
                    # Check if this item is a post
                    if item.get('_type') == 'post':
                        posts.append(item)
                    else:
                        # Recursively search in this item
                        result = self._find_posts_array(item, f"{path}[{i}]")
                        if result:
                            posts.extend(result)
            
            if posts:
                return posts
        
        return []
    
    def _extract_post_from_data(self, post_data: Dict) -> Dict[str, Any]:
        """Extract post information from a post data object."""
        title = post_data.get('title', 'Untitled')
        slug = post_data.get('slug', {}).get('current', '') if isinstance(post_data.get('slug'), dict) else post_data.get('slug', '')
        
        # Build URL
        if slug:
            url = f"https://www.anthropic.com/news/{slug}"
        else:
            url = "https://www.anthropic.com/news/"
        
        # Parse date
        published_on = post_data.get('publishedOn')
        date = self.parse_date(published_on) if published_on else None
        
        return {
            'title': title,
            'url': url,
            'date': date,
            'source': self.source_name,
            'slug': self.extract_slug_from_url(url)
        } 