#!/usr/bin/env python3
"""
ArXiv AI Papers Scraper with Direct S3 Upload

Fetches AI-related papers from arXiv API and streams PDFs directly to S3.
Uses S3_SOURCE_BUCKET from .env file for storage.

Usage:
    python arxiv_s3_scraper.py [--days=7] [--output-dir=sample-outputs]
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
from pathlib import Path
from io import BytesIO

import requests
import feedparser
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from dotenv import load_dotenv

# Load environment variables
load_dotenv(dotenv_path="../../.env")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ArxivS3Processor:
    """ArXiv AI papers processor with direct S3 streaming."""
    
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
    
    def __init__(self, output_dir: str = "sample-outputs"):
        """
        Initialize the processor with S3 configuration.
        
        Args:
            output_dir: Directory to save metadata outputs
        """
        self.output_dir = output_dir
        
        # Get S3 bucket from environment
        self.s3_bucket = os.getenv('S3_SOURCE_BUCKET')
        if not self.s3_bucket:
            raise ValueError("S3_SOURCE_BUCKET not found in environment variables")
        
        # Create output directory for metadata
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        
        # Initialize S3 client
        try:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
                region_name=os.getenv('AWS_REGION', 'us-east-1')
            )
            # Test S3 connection
            self.s3_client.head_bucket(Bucket=self.s3_bucket)
            logger.info(f"✅ Connected to S3 bucket: {self.s3_bucket}")
        except NoCredentialsError:
            logger.error("❌ AWS credentials not found in environment variables")
            sys.exit(1)
        except ClientError as e:
            logger.error(f"❌ Error connecting to S3 bucket {self.s3_bucket}: {e}")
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
        query = f'({category_query}) AND submittedDate:[{start_str}* TO {end_str}*]'
        
        logger.info(f"🔍 Search query: {query}")
        logger.info(f"📅 Date range: {start_date.date()} to {end_date.date()}")
        logger.info(f"🏷️  AI categories: {', '.join(self.AI_CATEGORIES)}")
        
        return query
    
    def fetch_papers_metadata(self, search_query: str, max_papers: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch papers metadata from arXiv API with pagination.
        
        Args:
            search_query: arXiv search query
            max_papers: Maximum number of papers to fetch (None = all)
            
        Returns:
            List of paper metadata dictionaries
        """
        papers = []
        start = 0
        
        if max_papers is None:
            logger.info("📄 Starting to fetch all available papers...")
        else:
            logger.info(f"📄 Starting to fetch up to {max_papers} papers...")
        
        while True:
            # Calculate how many results to fetch in this batch
            if max_papers is None:
                batch_size = self.MAX_RESULTS_PER_QUERY
            else:
                if len(papers) >= max_papers:
                    break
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
            logger.info(f"🌐 Fetching papers {start}-{start + batch_size - 1}")
            logger.debug(f"API URL: {url}")
            
            try:
                # Make API request
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                
                # Save raw XML response for first batch (documentation)
                if start == 0:
                    xml_file = os.path.join(self.output_dir, "raw_api_response.xml")
                    with open(xml_file, 'w', encoding='utf-8') as f:
                        f.write(response.text)
                    logger.info(f"💾 Saved raw API response: {xml_file}")
                
                # Parse XML response
                feed = feedparser.parse(response.content)
                
                # Check for errors
                if hasattr(feed, 'bozo') and feed.bozo:
                    logger.warning(f"⚠️  Feed parsing warning: {feed.bozo_exception}")
                
                # Extract papers from this batch
                batch_papers = self._parse_feed_entries(feed.entries)
                
                if not batch_papers:
                    logger.info("🏁 No more papers found")
                    break
                
                papers.extend(batch_papers)
                logger.info(f"✅ Fetched {len(batch_papers)} papers (total: {len(papers)})")
                
                # Rate limiting
                should_continue = (max_papers is None) or (len(papers) < max_papers)
                if should_continue and len(batch_papers) > 0:
                    logger.info(f"⏸️  Sleeping {self.RATE_LIMIT_DELAY}s (rate limiting)")
                    time.sleep(self.RATE_LIMIT_DELAY)
                
                start += batch_size
                
            except requests.RequestException as e:
                logger.error(f"❌ Error fetching papers: {e}")
                break
            except Exception as e:
                logger.error(f"❌ Unexpected error: {e}")
                break
        
        if max_papers is not None:
            final_papers = papers[:max_papers]
        else:
            final_papers = papers
        logger.info(f"📊 Total papers fetched: {len(final_papers)}")
        return final_papers
    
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
                    'scraped_at': datetime.now().isoformat(),
                }
                
                papers.append(paper)
                
            except Exception as e:
                logger.warning(f"⚠️  Error parsing entry: {e}")
                continue
        
        return papers
    
    def stream_pdf_to_s3(self, paper: Dict[str, Any]) -> bool:
        """
        Stream PDF directly from arXiv to S3 without local storage.
        
        Args:
            paper: Paper metadata dictionary
            
        Returns:
            True if successful, False otherwise
        """
        pdf_url = paper.get('pdf_url')
        arxiv_id = paper.get('arxiv_id')
        title = paper.get('title', '').strip()
        
        if not pdf_url or not arxiv_id:
            logger.warning(f"⚠️  Missing PDF URL or arXiv ID for paper {arxiv_id}")
            return False
        
        # Create S3 key (path) under arxiv folder
        safe_filename = f"{arxiv_id.replace('/', '_')}.pdf"
        s3_key = f"arxiv/papers/{safe_filename}"
        
        logger.info(f"📤 Streaming to S3: {arxiv_id}")
        logger.debug(f"   Title: {title[:80]}...")
        logger.debug(f"   PDF URL: {pdf_url}")
        logger.debug(f"   S3 Key: s3://{self.s3_bucket}/{s3_key}")
        
        try:
            # Download PDF with streaming
            headers = {
                'User-Agent': 'Mozilla/5.0 (compatible; ArXiv-Scraper/1.0; Educational-Research)'
            }
            
            response = requests.get(pdf_url, headers=headers, timeout=60, stream=True)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '')
            if 'pdf' not in content_type.lower():
                logger.warning(f"⚠️  Unexpected content-type: {content_type}")
            
            # Get content length for progress tracking
            content_length = int(response.headers.get('content-length', 0))
            
            # Stream directly to S3
            pdf_buffer = BytesIO()
            downloaded_bytes = 0
            
            # Read the response in chunks
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    pdf_buffer.write(chunk)
                    downloaded_bytes += len(chunk)
            
            # Reset buffer position
            pdf_buffer.seek(0)
            
            # Verify PDF magic number
            magic = pdf_buffer.read(4)
            if magic != b'%PDF':
                logger.warning(f"⚠️  File may not be valid PDF (magic: {magic})")
                return False
            
            # Reset buffer for upload
            pdf_buffer.seek(0)
            
            # Upload to S3
            self.s3_client.upload_fileobj(
                pdf_buffer,
                self.s3_bucket,
                s3_key,
                ExtraArgs={
                    'ContentType': 'application/pdf',
                    'Metadata': {
                        'arxiv_id': arxiv_id,
                        'title': title[:100],  # Truncate for metadata
                        'source': 'arxiv',
                        'uploaded_at': datetime.now().isoformat(),
                        'primary_category': paper.get('primary_category', ''),
                        'published': paper.get('published', '')
                    }
                }
            )
            
            logger.info(f"✅ Uploaded: s3://{self.s3_bucket}/{s3_key} ({downloaded_bytes:,} bytes)")
            
            # Add S3 info to paper metadata
            paper['s3_bucket'] = self.s3_bucket
            paper['s3_key'] = s3_key
            paper['s3_url'] = f"s3://{self.s3_bucket}/{s3_key}"
            paper['pdf_file_size'] = downloaded_bytes
            paper['uploaded_at'] = datetime.now().isoformat()
            
            return True
            
        except requests.RequestException as e:
            logger.error(f"❌ Download failed for {arxiv_id}: {e}")
            return False
        except ClientError as e:
            logger.error(f"❌ S3 upload failed for {arxiv_id}: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Unexpected error uploading {arxiv_id}: {e}")
            return False
        finally:
            if 'pdf_buffer' in locals():
                pdf_buffer.close()
    
    def save_metadata_to_s3(self, papers: List[Dict[str, Any]], search_query: str) -> str:
        """
        Save papers metadata as JSON to S3.
        
        Args:
            papers: List of paper metadata
            search_query: The search query used
            
        Returns:
            S3 key of saved metadata file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        s3_key = f"arxiv/papers_metadata_{timestamp}.json"
        
        metadata = {
            'scraped_at': datetime.now().isoformat(),
            'search_query': search_query,
            'total_papers': len(papers),
            'ai_categories': self.AI_CATEGORIES,
            's3_bucket': self.s3_bucket,
            'papers': papers
        }
        
        try:
            json_content = json.dumps(metadata, indent=2, ensure_ascii=False)
            
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=json_content.encode('utf-8'),
                ContentType='application/json',
                Metadata={
                    'type': 'arxiv_metadata',
                    'created_at': datetime.now().isoformat(),
                    'total_papers': str(len(papers))
                }
            )
            
            logger.info(f"💾 Saved metadata to S3: s3://{self.s3_bucket}/{s3_key}")
            return s3_key
            
        except ClientError as e:
            logger.error(f"❌ Error saving metadata to S3: {e}")
            return None
    
    def save_local_metadata(self, papers: List[Dict[str, Any]], search_query: str) -> str:
        """
        Save papers metadata as JSON locally for reference.
        
        Args:
            papers: List of paper metadata
            search_query: The search query used
            
        Returns:
            Path to saved metadata file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        metadata_file = os.path.join(self.output_dir, f"papers_metadata_{timestamp}.json")
        
        metadata = {
            'scraped_at': datetime.now().isoformat(),
            'search_query': search_query,
            'total_papers': len(papers),
            'ai_categories': self.AI_CATEGORIES,
            's3_bucket': self.s3_bucket,
            'papers': papers
        }
        
        try:
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            logger.info(f"💾 Saved local metadata: {metadata_file}")
            return metadata_file
            
        except Exception as e:
            logger.error(f"❌ Error saving local metadata: {e}")
            return None
    
    def create_summary_report(self, papers: List[Dict[str, Any]], days_back: int) -> str:
        """
        Create a human-readable summary report.
        
        Args:
            papers: List of paper metadata
            days_back: Number of days searched
            
        Returns:
            Path to summary report file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = os.path.join(self.output_dir, f"summary_report_{timestamp}.md")
        
        # Count papers by category
        category_counts = {}
        for paper in papers:
            cat = paper.get('primary_category', 'Unknown')
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        # Calculate total file sizes
        total_size = sum(paper.get('pdf_file_size', 0) for paper in papers)
        uploaded_count = sum(1 for paper in papers if paper.get('s3_key'))
        
        content = f"""# ArXiv AI Papers - S3 Processing Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Search Period:** Last {days_back} days
**Total Papers Found:** {len(papers)}
**PDFs Uploaded to S3:** {uploaded_count}
**S3 Bucket:** `{self.s3_bucket}`
**Total Upload Size:** {total_size:,} bytes ({total_size/1024/1024:.1f} MB)

## Papers by Category

"""
        
        for category, count in sorted(category_counts.items()):
            content += f"- **{category}**: {count} papers\n"
        
        content += f"""
## Uploaded Papers

"""
        
        for i, paper in enumerate(papers, 1):
            arxiv_id = paper.get('arxiv_id', 'Unknown')
            title = paper.get('title', '').strip().replace('\n', ' ')
            authors = paper.get('authors', [])
            pdf_size = paper.get('pdf_file_size', 0)
            s3_key = paper.get('s3_key', 'Not uploaded')
            
            content += f"""### {i}. {arxiv_id}
**Title:** {title}

**Authors:** {', '.join(authors[:3])}{'...' if len(authors) > 3 else ''}

**Category:** {paper.get('primary_category', 'Unknown')}

**Published:** {paper.get('published', 'Unknown')}

**S3 Location:** `s3://{self.s3_bucket}/{s3_key}` ({pdf_size:,} bytes)

**Abstract:** {paper.get('abstract', '')[:200]}...

---

"""
        
        content += f"""
## Files Generated

- **Local Metadata:** `papers_metadata_*.json` - Complete structured data
- **S3 Metadata:** `s3://{self.s3_bucket}/arxiv/papers_metadata_*.json`
- **Raw API Response:** `raw_api_response.xml` - Original arXiv API response  
- **PDFs in S3:** `s3://{self.s3_bucket}/arxiv/papers/*.pdf` - Research papers
- **This Report:** `summary_report_*.md` - Human-readable summary

## S3 Structure

```
{self.s3_bucket}/
└── arxiv/                  # ArXiv data
    ├── papers/             # PDF files
    │   ├── 2509.15225v1.pdf
    │   ├── 2509.15226v1.pdf
    │   └── ...
    └── papers_metadata_YYYYMMDD_HHMMSS.json  # Metadata files
```

## Integration

These S3-stored files are ready for:
1. **Unstructured API processing** (S3 input connector)
2. **Astra DB storage** (metadata from S3)
3. **TLDDR pipeline** (S3-based workflow)

## API Details

- **Base URL:** {self.BASE_URL}
- **Categories Searched:** {', '.join(self.AI_CATEGORIES)}
- **Rate Limiting:** {self.RATE_LIMIT_DELAY}s between calls
- **Sort Order:** By submission date (newest first)
- **Storage:** Direct streaming to S3 (no local files)
"""
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"📋 Created summary report: {report_file}")
            return report_file
            
        except Exception as e:
            logger.error(f"❌ Error creating summary report: {e}")
            return None
    
    def process_papers(self, max_papers: Optional[int] = None, days_back: int = 7) -> Dict[str, Any]:
        """
        Complete workflow: fetch papers and upload PDFs to S3.
        
        Args:
            max_papers: Maximum number of papers to process (None = all)
            days_back: Number of days to look back
            
        Returns:
            Dictionary with processing results
        """
        logger.info("🚀 Starting arXiv AI papers processing with S3 streaming")
        if max_papers is None:
            logger.info(f"📊 Parameters: max_papers=ALL, days_back={days_back}")
        else:
            logger.info(f"📊 Parameters: max_papers={max_papers}, days_back={days_back}")
        logger.info(f"🪣 S3 Bucket: {self.s3_bucket}")
        logger.info(f"📁 Local output: {self.output_dir}")
        
        # Step 1: Build search query
        search_query = self.build_search_query(days_back)
        
        # Step 2: Fetch papers metadata
        papers = self.fetch_papers_metadata(search_query, max_papers)
        
        if not papers:
            logger.warning("❌ No papers found")
            return {
                'success': False,
                'papers_found': 0,
                'papers_uploaded': 0,
                'message': 'No papers found for the given criteria'
            }
        
        logger.info(f"📄 Found {len(papers)} papers, starting S3 uploads...")
        
        # Step 3: Stream PDFs to S3
        uploaded_count = 0
        failed_count = 0
        
        for i, paper in enumerate(papers, 1):
            logger.info(f"🔄 Processing paper {i}/{len(papers)}: {paper['arxiv_id']}")
            
            result = self.stream_pdf_to_s3(paper)
            
            if result:
                uploaded_count += 1
            else:
                failed_count += 1
            
            # Rate limiting between uploads
            if i < len(papers):
                time.sleep(1)  # Brief pause between uploads
        
        # Step 4: Save metadata to S3
        s3_metadata_key = self.save_metadata_to_s3(papers, search_query)
        
        # Step 5: Save local metadata for reference
        local_metadata_file = self.save_local_metadata(papers, search_query)
        
        # Step 6: Create summary report
        report_file = self.create_summary_report(papers, days_back)
        
        # Step 7: Summary
        logger.info("📊 Processing Summary:")
        logger.info(f"   📄 Papers found: {len(papers)}")
        logger.info(f"   ✅ PDFs uploaded to S3: {uploaded_count}")
        logger.info(f"   ❌ Upload failures: {failed_count}")
        logger.info(f"   🪣 S3 bucket: {self.s3_bucket}")
        logger.info(f"   📁 Local output: {self.output_dir}")
        
        return {
            'success': True,
            'papers_found': len(papers),
            'papers_uploaded': uploaded_count,
            'upload_failures': failed_count,
            's3_bucket': self.s3_bucket,
            'output_directory': self.output_dir,
            'local_metadata_file': local_metadata_file,
            's3_metadata_key': s3_metadata_key,
            'summary_report': report_file,
            'papers': papers
        }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='ArXiv AI papers scraper with direct S3 upload',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python arxiv_s3_scraper.py --days 7
  python arxiv_s3_scraper.py --max-papers 10 --days 14 --output-dir results
  python arxiv_s3_scraper.py --verbose

Environment Variables Required:
  S3_SOURCE_BUCKET - S3 bucket name for PDF storage
  AWS_ACCESS_KEY_ID - AWS access key
  AWS_SECRET_ACCESS_KEY - AWS secret key
  AWS_REGION - AWS region (optional, defaults to us-east-1)
        """
    )
    
    parser.add_argument('--max-papers', type=int, default=None, 
                       help='Maximum number of papers to download (default: all papers found)')
    parser.add_argument('--days', type=int, default=7,
                       help='Number of days to look back (default: 7)')
    parser.add_argument('--output-dir', type=str, default='sample-outputs',
                       help='Local output directory for metadata (default: sample-outputs)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Initialize processor
        processor = ArxivS3Processor(output_dir=args.output_dir)
        
        # Run complete processing
        results = processor.process_papers(
            max_papers=args.max_papers,
            days_back=args.days
        )
        
        if results['success']:
            print(f"\n🎉 Processing completed successfully!")
            print(f"📄 Papers found: {results['papers_found']}")
            print(f"✅ PDFs uploaded to S3: {results['papers_uploaded']}")
            
            if results['upload_failures'] > 0:
                print(f"⚠️  Upload failures: {results['upload_failures']}")
            
            print(f"🪣 S3 bucket: {results['s3_bucket']}")
            print(f"📁 Local results: {results['output_directory']}")
            
            # Show sample papers
            if results['papers']:
                print(f"\n📋 Sample papers uploaded:")
                for paper in results['papers'][:3]:
                    title = paper['title'][:80] + "..." if len(paper['title']) > 80 else paper['title']
                    s3_key = paper.get('s3_key', 'Upload failed')
                    print(f"  - {paper['arxiv_id']}: {title}")
                    print(f"    S3: s3://{results['s3_bucket']}/{s3_key}")
                    
        else:
            print(f"❌ Processing failed: {results.get('message', 'Unknown error')}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main() 