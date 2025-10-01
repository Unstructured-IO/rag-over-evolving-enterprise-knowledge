#!/usr/bin/env python3
"""
ArXiv AI Papers Scraper

Scrapes AI-related papers from arXiv submitted in the last 7 days.
Filters by AI categories: cs.AI, cs.LG, cs.CV, cs.CL, cs.NE, cs.MA
Downloads PDFs and saves metadata to S3.

Usage:
    python arxiv_scraper.py [--days=7] [--max-papers=50] [--dry-run]
"""

import os
import sys
import time
import json
import argparse
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from urllib.parse import urlencode
import logging

import requests
import feedparser
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ArxivAIScraper:
    """ArXiv AI Papers Scraper with S3 integration."""
    
    # AI-related arXiv categories
    AI_CATEGORIES = [
        'cs.AI',    # Artificial Intelligence
        'cs.LG',    # Machine Learning
        'cs.CV',    # Computer Vision and Pattern Recognition
        'cs.CL',    # Computation and Language (NLP)
        'cs.NE',    # Neural and Evolutionary Computing
        'cs.MA',    # Multiagent Systems
    ]
    
    BASE_URL = 'http://export.arxiv.org/api/query'
    RATE_LIMIT_DELAY = 3  # seconds between API calls
    MAX_RESULTS_PER_QUERY = 100  # arXiv API limit
    
    def __init__(self, s3_bucket: Optional[str] = None, dry_run: bool = False):
        """
        Initialize the scraper.
        
        Args:
            s3_bucket: S3 bucket name for storing PDFs and metadata
            dry_run: If True, don't actually download or upload files
        """
        self.s3_bucket = s3_bucket
        self.dry_run = dry_run
        self.s3_client = None
        
        if s3_bucket and not dry_run:
            try:
                self.s3_client = boto3.client('s3')
                # Test S3 connection
                self.s3_client.head_bucket(Bucket=s3_bucket)
                logger.info(f"Connected to S3 bucket: {s3_bucket}")
            except NoCredentialsError:
                logger.error("AWS credentials not found. Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
                sys.exit(1)
            except ClientError as e:
                logger.error(f"Error connecting to S3 bucket {s3_bucket}: {e}")
                sys.exit(1)
    
    def build_search_query(self, days_back: int = 7) -> str:
        """
        Build arXiv search query for AI papers from the last N days.
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            Search query string
        """
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        # Format dates for arXiv (YYYYMMDD)
        start_str = start_date.strftime('%Y%m%d')
        end_str = end_date.strftime('%Y%m%d')
        
        # Build category query (OR condition)
        category_query = ' OR '.join([f'cat:{cat}' for cat in self.AI_CATEGORIES])
        
        # Combine with date range
        # Note: arXiv uses submittedDate for filtering
        query = f'({category_query}) AND submittedDate:[{start_str}* TO {end_str}*]'
        
        logger.info(f"Search query: {query}")
        logger.info(f"Date range: {start_date.date()} to {end_date.date()}")
        
        return query
    
    def fetch_papers(self, search_query: str, max_papers: int = 50) -> List[Dict[str, Any]]:
        """
        Fetch papers from arXiv API with pagination.
        
        Args:
            search_query: arXiv search query
            max_papers: Maximum number of papers to fetch
            
        Returns:
            List of paper metadata dictionaries
        """
        papers = []
        start = 0
        
        while len(papers) < max_papers:
            # Calculate how many results to fetch in this batch
            batch_size = min(self.MAX_RESULTS_PER_QUERY, max_papers - len(papers))
            
            # Build API request parameters
            params = {
                'search_query': search_query,
                'start': start,
                'max_results': batch_size,
                'sortBy': 'submittedDate',
                'sortOrder': 'descending'
            }
            
            url = f"{self.BASE_URL}?{urlencode(params)}"
            logger.info(f"Fetching papers {start}-{start + batch_size - 1}")
            
            try:
                # Make API request
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                
                # Parse XML response
                feed = feedparser.parse(response.content)
                
                # Check for errors
                if hasattr(feed, 'bozo') and feed.bozo:
                    logger.warning(f"Feed parsing warning: {feed.bozo_exception}")
                
                # Extract papers from this batch
                batch_papers = self._parse_feed_entries(feed.entries)
                
                if not batch_papers:
                    logger.info("No more papers found")
                    break
                
                papers.extend(batch_papers)
                logger.info(f"Fetched {len(batch_papers)} papers (total: {len(papers)})")
                
                # Rate limiting
                if len(papers) < max_papers:
                    logger.info(f"Sleeping {self.RATE_LIMIT_DELAY}s (rate limiting)")
                    time.sleep(self.RATE_LIMIT_DELAY)
                
                start += batch_size
                
            except requests.RequestException as e:
                logger.error(f"Error fetching papers: {e}")
                break
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                break
        
        logger.info(f"Total papers fetched: {len(papers)}")
        return papers[:max_papers]
    
    def _parse_feed_entries(self, entries: List) -> List[Dict[str, Any]]:
        """
        Parse feedparser entries into structured paper metadata.
        
        Args:
            entries: feedparser entry objects
            
        Returns:
            List of paper metadata dictionaries
        """
        papers = []
        
        for entry in entries:
            try:
                # Extract arXiv ID
                arxiv_id = entry.id.split('/abs/')[-1]
                
                # Extract PDF URL
                pdf_url = None
                abs_url = None
                for link in entry.links:
                    if link.get('title') == 'pdf':
                        pdf_url = link.href
                    elif link.get('rel') == 'alternate':
                        abs_url = link.href
                
                # Extract categories
                categories = [tag['term'] for tag in entry.tags] if hasattr(entry, 'tags') else []
                primary_category = categories[0] if categories else None
                
                # Extract authors
                authors = []
                if hasattr(entry, 'authors'):
                    authors = [author.name for author in entry.authors]
                elif hasattr(entry, 'author'):
                    authors = [entry.author]
                
                # Build paper metadata
                paper = {
                    'arxiv_id': arxiv_id,
                    'title': entry.title.strip(),
                    'authors': authors,
                    'abstract': entry.summary.strip(),
                    'categories': categories,
                    'primary_category': primary_category,
                    'published': entry.published,
                    'updated': entry.get('updated', entry.published),
                    'pdf_url': pdf_url,
                    'abs_url': abs_url,
                    'journal_ref': getattr(entry, 'arxiv_journal_ref', None),
                    'comments': getattr(entry, 'arxiv_comment', None),
                    'source': 'arxiv',
                    'downloaded_at': datetime.now().isoformat(),
                }
                
                papers.append(paper)
                
            except Exception as e:
                logger.warning(f"Error parsing entry: {e}")
                continue
        
        return papers
    
    def download_pdf(self, paper: Dict[str, Any], local_dir: str = 'downloads') -> Optional[str]:
        """
        Download PDF for a paper.
        
        Args:
            paper: Paper metadata dictionary
            local_dir: Local directory to save PDF
            
        Returns:
            Local file path if successful, None otherwise
        """
        if not paper.get('pdf_url'):
            logger.warning(f"No PDF URL for paper {paper['arxiv_id']}")
            return None
        
        # Create filename
        filename = f"{paper['arxiv_id'].replace('/', '_')}.pdf"
        
        if self.dry_run:
            logger.info(f"[DRY RUN] Would download: {filename}")
            return f"{local_dir}/{filename}"
        
        # Create local directory
        os.makedirs(local_dir, exist_ok=True)
        local_path = os.path.join(local_dir, filename)
        
        try:
            logger.info(f"Downloading PDF: {paper['arxiv_id']}")
            response = requests.get(paper['pdf_url'], timeout=60)
            response.raise_for_status()
            
            with open(local_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"Downloaded: {local_path}")
            return local_path
            
        except requests.RequestException as e:
            logger.error(f"Error downloading PDF {paper['arxiv_id']}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error downloading {paper['arxiv_id']}: {e}")
            return None
    
    def upload_to_s3(self, local_path: str, s3_key: str) -> bool:
        """
        Upload file to S3.
        
        Args:
            local_path: Local file path
            s3_key: S3 object key
            
        Returns:
            True if successful, False otherwise
        """
        if not self.s3_client or self.dry_run:
            logger.info(f"[DRY RUN] Would upload to S3: {s3_key}")
            return True
        
        try:
            self.s3_client.upload_file(local_path, self.s3_bucket, s3_key)
            logger.info(f"Uploaded to S3: s3://{self.s3_bucket}/{s3_key}")
            return True
        except ClientError as e:
            logger.error(f"Error uploading to S3: {e}")
            return False
    
    def save_metadata_to_s3(self, papers: List[Dict[str, Any]], s3_key: str) -> bool:
        """
        Save papers metadata as JSON to S3.
        
        Args:
            papers: List of paper metadata
            s3_key: S3 object key for metadata file
            
        Returns:
            True if successful, False otherwise
        """
        if self.dry_run:
            logger.info(f"[DRY RUN] Would save metadata to S3: {s3_key}")
            return True
        
        if not self.s3_client:
            return False
        
        try:
            metadata = {
                'scraped_at': datetime.now().isoformat(),
                'total_papers': len(papers),
                'papers': papers
            }
            
            json_content = json.dumps(metadata, indent=2, ensure_ascii=False)
            
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=json_content.encode('utf-8'),
                ContentType='application/json'
            )
            
            logger.info(f"Saved metadata to S3: s3://{self.s3_bucket}/{s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Error saving metadata to S3: {e}")
            return False
    
    def run(self, days_back: int = 7, max_papers: int = 50) -> List[Dict[str, Any]]:
        """
        Run the complete scraping workflow.
        
        Args:
            days_back: Number of days to look back
            max_papers: Maximum number of papers to process
            
        Returns:
            List of processed papers
        """
        logger.info("Starting arXiv AI papers scraping")
        logger.info(f"Parameters: days_back={days_back}, max_papers={max_papers}")
        
        # Build search query
        search_query = self.build_search_query(days_back)
        
        # Fetch papers
        papers = self.fetch_papers(search_query, max_papers)
        
        if not papers:
            logger.warning("No papers found")
            return []
        
        # Process each paper
        processed_papers = []
        local_dir = 'downloads'
        
        for i, paper in enumerate(papers, 1):
            logger.info(f"Processing paper {i}/{len(papers)}: {paper['arxiv_id']}")
            
            # Download PDF
            local_path = self.download_pdf(paper, local_dir)
            
            if local_path and self.s3_bucket:
                # Upload PDF to S3
                s3_pdf_key = f"arxiv-pdfs/{paper['arxiv_id'].replace('/', '_')}.pdf"
                if self.upload_to_s3(local_path, s3_pdf_key):
                    paper['s3_pdf_key'] = s3_pdf_key
                
                # Clean up local file (optional)
                if not self.dry_run and os.path.exists(local_path):
                    try:
                        os.remove(local_path)
                        logger.info(f"Cleaned up local file: {local_path}")
                    except OSError as e:
                        logger.warning(f"Could not remove local file {local_path}: {e}")
            
            processed_papers.append(paper)
            
            # Rate limiting between downloads
            if i < len(papers):
                time.sleep(1)  # Brief pause between downloads
        
        # Save metadata to S3
        if self.s3_bucket:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            metadata_key = f"arxiv-metadata/ai_papers_{timestamp}.json"
            self.save_metadata_to_s3(processed_papers, metadata_key)
        
        # Save local copy of metadata
        local_metadata_path = f"arxiv_ai_papers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(local_metadata_path, 'w', encoding='utf-8') as f:
                json.dump({
                    'scraped_at': datetime.now().isoformat(),
                    'search_query': search_query,
                    'total_papers': len(processed_papers),
                    'papers': processed_papers
                }, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved local metadata: {local_metadata_path}")
        except Exception as e:
            logger.error(f"Error saving local metadata: {e}")
        
        logger.info(f"Scraping completed. Processed {len(processed_papers)} papers")
        return processed_papers


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Scrape AI papers from arXiv')
    parser.add_argument('--days', type=int, default=7, help='Days to look back (default: 7)')
    parser.add_argument('--max-papers', type=int, default=50, help='Maximum papers to fetch (default: 50)')
    parser.add_argument('--s3-bucket', type=str, help='S3 bucket name for storage')
    parser.add_argument('--dry-run', action='store_true', help='Dry run mode (no downloads/uploads)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize scraper
    scraper = ArxivAIScraper(s3_bucket=args.s3_bucket, dry_run=args.dry_run)
    
    try:
        # Run scraper
        papers = scraper.run(days_back=args.days, max_papers=args.max_papers)
        
        if papers:
            print(f"\n✅ Successfully processed {len(papers)} papers")
            print("\nSample papers:")
            for paper in papers[:3]:  # Show first 3 papers
                print(f"  - {paper['arxiv_id']}: {paper['title'][:80]}...")
        else:
            print("❌ No papers found")
            
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main() 