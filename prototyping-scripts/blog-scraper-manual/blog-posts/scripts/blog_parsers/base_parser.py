"""
Base parser class for blog sources.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from dateutil import parser as date_parser
import re

logger = logging.getLogger(__name__)


class BaseParser(ABC):
    """Base class for blog parsers."""
    
    def __init__(self, source_name: str, cutoff_date: datetime):
        self.source_name = source_name
        self.cutoff_date = cutoff_date
    
    @abstractmethod
    def can_parse(self, html_content: str) -> bool:
        """
        Check if this parser can handle the given HTML content.
        
        Args:
            html_content: The HTML content to check
            
        Returns:
            True if this parser can handle the content
        """
        pass
    
    @abstractmethod
    def extract_posts(self, html_content: str) -> List[Dict[str, Any]]:
        """
        Extract blog posts from the HTML content.
        
        Args:
            html_content: The HTML content to parse
            
        Returns:
            List of blog post dictionaries with keys: title, url, date, source
        """
        pass
    
    def parse_date(self, date_str: str) -> Optional[datetime]:
        """
        Parse a date string into a datetime object.
        
        Args:
            date_str: The date string to parse
            
        Returns:
            Parsed datetime object or None if parsing fails
        """
        if not date_str:
            return None
            
        try:
            # Handle common date formats
            parsed_date = date_parser.parse(date_str)
            # Make timezone-aware if naive
            if parsed_date.tzinfo is None:
                parsed_date = parsed_date.replace(tzinfo=datetime.now().astimezone().tzinfo)
            return parsed_date
        except Exception as e:
            logger.warning(f"Failed to parse date '{date_str}': {e}")
            return None
    
    def is_recent_post(self, post_date: Optional[datetime]) -> bool:
        """
        Check if a post is within the cutoff date.
        
        Args:
            post_date: The post's publication date
            
        Returns:
            True if the post is recent enough
        """
        if not post_date:
            return False
        
        # Ensure both dates are timezone-aware for comparison
        if post_date.tzinfo is None:
            post_date = post_date.replace(tzinfo=datetime.now().astimezone().tzinfo)
        
        if self.cutoff_date.tzinfo is None:
            cutoff_date = self.cutoff_date.replace(tzinfo=datetime.now().astimezone().tzinfo)
        else:
            cutoff_date = self.cutoff_date
        
        return post_date >= cutoff_date
    
    def clean_url(self, url: str, base_url: str = "") -> str:
        """
        Clean and normalize a URL.
        
        Args:
            url: The URL to clean
            base_url: Base URL to prepend if needed
            
        Returns:
            Cleaned URL
        """
        if not url:
            return ""
            
        # Remove any extra whitespace
        url = url.strip()
        
        # Handle relative URLs
        if url.startswith('/') and base_url:
            url = base_url.rstrip('/') + url
        
        return url
    
    def extract_slug_from_url(self, url: str) -> str:
        """
        Extract a slug from a URL for filename purposes.
        
        Args:
            url: The URL to extract slug from
            
        Returns:
            A safe filename slug
        """
        # Extract the last part of the path
        parts = url.rstrip('/').split('/')
        slug = parts[-1] if parts else 'unknown'
        
        # Clean the slug for filesystem safety
        slug = re.sub(r'[^\w\-_.]', '_', slug)
        slug = re.sub(r'_+', '_', slug)
        slug = slug.strip('_')
        
        return slug or 'unknown' 