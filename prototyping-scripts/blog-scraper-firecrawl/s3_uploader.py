"""
S3 Uploader for Firecrawl Blog Scraper

Handles uploading scraped blog posts to S3 with proper structure:
s3://bucket/blog-posts/{source-key}/{post-slug}.html
s3://bucket/blog-posts/metadata.json
"""
import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Load environment variables from project root
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(env_path)

logger = logging.getLogger(__name__)


class S3Uploader:
    """Handles S3 uploads for scraped blog posts."""
    
    def __init__(self):
        """Initialize S3 uploader with bucket from environment."""
        self.s3_bucket = os.getenv('S3_SOURCE_BUCKET')
        self.s3_client = None
        self.stats = {
            'successful': 0,
            'failed': 0,
            'bucket': self.s3_bucket
        }
        
        # Initialize S3 client if bucket is configured
        if self.s3_bucket:
            try:
                aws_region = os.getenv('AWS_REGION', 'us-east-2')
                self.s3_client = boto3.client('s3', region_name=aws_region)
                logger.info(f"✅ S3 client initialized for bucket: {self.s3_bucket} in region: {aws_region}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to initialize S3 client: {e}")
                self.s3_client = None
        else:
            logger.info("ℹ️  No S3 bucket configured (S3_SOURCE_BUCKET) - posts will only be saved locally")
    
    def is_enabled(self) -> bool:
        """Check if S3 uploading is enabled."""
        return self.s3_client is not None and self.s3_bucket is not None
    
    def upload_html_post(self, html_content: str, source_key: str, post_slug: str, 
                        post_metadata: Dict[str, Any]) -> bool:
        """
        Upload blog post HTML to S3.
        
        Args:
            html_content: The HTML content of the blog post
            source_key: Source identifier (e.g., 'huggingface', 'openai')
            post_slug: Post slug for filename
            post_metadata: Post metadata for S3 object metadata
            
        Returns:
            True if upload successful, False otherwise
        """
        if not self.is_enabled():
            return False
        
        try:
            # S3 key follows structure: blog-posts/{source-key}/{post-slug}.html
            s3_key = f"blog-posts/{source_key}/{post_slug}.html"
            
            # Prepare S3 object metadata (must be ASCII-only strings)
            s3_metadata = {
                'source': source_key,
                'title': str(post_metadata.get('title', 'Unknown'))[:100],
                'date': str(post_metadata.get('date_published', 'unknown'))[:19],
                'original-url': str(post_metadata.get('url', ''))[:200],
                'scrape-date': datetime.now().isoformat()[:19]
            }
            
            # Ensure all metadata values are ASCII-only (S3 requirement)
            ascii_metadata = {}
            for k, v in s3_metadata.items():
                ascii_value = str(v).encode('ascii', 'replace').decode('ascii')
                ascii_metadata[k] = ascii_value
            
            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=html_content.encode('utf-8'),
                ContentType='text/html',
                Metadata=ascii_metadata
            )
            
            logger.debug(f"☁️  Uploaded to S3: s3://{self.s3_bucket}/{s3_key}")
            self.stats['successful'] += 1
            return True
            
        except ClientError as e:
            logger.error(f"❌ S3 upload failed for {post_slug}: {e}")
            self.stats['failed'] += 1
            return False
        except Exception as e:
            logger.error(f"❌ Error uploading {post_slug} to S3: {e}")
            self.stats['failed'] += 1
            return False
    
    def upload_markdown_post(self, markdown_content: str, source_key: str, post_slug: str,
                            post_metadata: Dict[str, Any]) -> bool:
        """
        Upload blog post Markdown to S3.
        
        Args:
            markdown_content: The Markdown content of the blog post
            source_key: Source identifier (e.g., 'huggingface', 'openai')
            post_slug: Post slug for filename
            post_metadata: Post metadata for S3 object metadata
            
        Returns:
            True if upload successful, False otherwise
        """
        if not self.is_enabled():
            return False
        
        try:
            # S3 key: blog-posts/{source-key}/{post-slug}.md
            s3_key = f"blog-posts/{source_key}/{post_slug}.md"
            
            # Prepare S3 object metadata
            s3_metadata = {
                'source': source_key,
                'title': str(post_metadata.get('title', 'Unknown'))[:100],
                'date': str(post_metadata.get('date_published', 'unknown'))[:19],
                'original-url': str(post_metadata.get('url', ''))[:200],
                'scrape-date': datetime.now().isoformat()[:19]
            }
            
            # Ensure ASCII-only metadata
            ascii_metadata = {}
            for k, v in s3_metadata.items():
                ascii_value = str(v).encode('ascii', 'replace').decode('ascii')
                ascii_metadata[k] = ascii_value
            
            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=markdown_content.encode('utf-8'),
                ContentType='text/markdown',
                Metadata=ascii_metadata
            )
            
            logger.debug(f"☁️  Uploaded to S3: s3://{self.s3_bucket}/{s3_key}")
            self.stats['successful'] += 1
            return True
            
        except ClientError as e:
            logger.error(f"❌ S3 upload failed for {post_slug}: {e}")
            self.stats['failed'] += 1
            return False
        except Exception as e:
            logger.error(f"❌ Error uploading {post_slug} to S3: {e}")
            self.stats['failed'] += 1
            return False
    
    def upload_metadata(self, metadata: Dict[str, Any]) -> bool:
        """
        Upload metadata JSON to S3.
        
        Args:
            metadata: Scraping metadata dictionary
            
        Returns:
            True if upload successful, False otherwise
        """
        if not self.is_enabled():
            return False
        
        try:
            import json
            s3_key = "blog-posts/metadata.json"
            
            # Convert metadata to JSON
            json_content = json.dumps(metadata, indent=2, ensure_ascii=False)
            
            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=json_content.encode('utf-8'),
                ContentType='application/json',
                Metadata={
                    'scrape-date': datetime.now().isoformat()[:19],
                    'total-posts': str(metadata.get('total_posts', 0)),
                    'sources': str(metadata.get('successful_sources', 0))
                }
            )
            
            logger.info(f"☁️  Uploaded metadata to S3: s3://{self.s3_bucket}/{s3_key}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to upload metadata to S3: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get upload statistics."""
        return self.stats.copy() 