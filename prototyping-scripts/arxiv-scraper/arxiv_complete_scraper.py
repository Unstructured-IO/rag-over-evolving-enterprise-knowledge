#!/usr/bin/env python3
"""
Complete ArXiv AI Papers Scraper and Downloader

Fetches AI-related papers from arXiv API and downloads the PDFs.
Combines both API scraping and PDF downloading in a single workflow.

Usage:
    python arxiv_complete_scraper.py [--max-papers=5] [--days=7] [--output-dir=sample-outputs]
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

import requests
import feedparser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ArxivCompleteProcessor:
    """Complete arXiv AI papers processor - API calls + PDF downloads."""
    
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
        Initialize the processor.
        
        Args:
            output_dir: Directory to save all outputs
        """
        self.output_dir = output_dir
        self.papers_dir = os.path.join(output_dir, "downloaded-papers")
        
        # Create output directories
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        Path(self.papers_dir).mkdir(parents=True, exist_ok=True)
    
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
        
        logger.info(f"Search query: {query}")
        logger.info(f"Date range: {start_date.date()} to {end_date.date()}")
        logger.info(f"AI categories: {', '.join(self.AI_CATEGORIES)}")
        
        return query
    
    def fetch_papers_metadata(self, search_query: str, max_papers: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch papers metadata from arXiv API with pagination.
        
        Args:
            search_query: arXiv search query
            max_papers: Maximum number of papers to fetch
            
        Returns:
            List of paper metadata dictionaries
        """
        papers = []
        start = 0
        
        if max_papers is None:
            logger.info("Starting to fetch all available papers...")
        else:
            logger.info(f"Starting to fetch up to {max_papers} papers...")
        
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
            logger.info(f"Fetching papers {start}-{start + batch_size - 1}")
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
                    logger.info(f"Saved raw API response: {xml_file}")
                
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
                should_continue = (max_papers is None) or (len(papers) < max_papers)
                if should_continue and len(batch_papers) > 0:
                    logger.info(f"Sleeping {self.RATE_LIMIT_DELAY}s (rate limiting)")
                    time.sleep(self.RATE_LIMIT_DELAY)
                
                start += batch_size
                
            except requests.RequestException as e:
                logger.error(f"Error fetching papers: {e}")
                break
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                break
        
        if max_papers is not None:
            final_papers = papers[:max_papers]
        else:
            final_papers = papers
        logger.info(f"Total papers fetched: {len(final_papers)}")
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
                logger.warning(f"Error parsing entry: {e}")
                continue
        
        return papers
    
    def download_paper_pdf(self, paper: Dict[str, Any]) -> Optional[str]:
        """
        Download PDF for a single paper.
        
        Args:
            paper: Paper metadata dictionary
            
        Returns:
            Local file path if successful, None otherwise
        """
        pdf_url = paper.get('pdf_url')
        arxiv_id = paper.get('arxiv_id')
        title = paper.get('title', '').strip()
        
        if not pdf_url or not arxiv_id:
            logger.warning(f"Missing PDF URL or arXiv ID for paper {arxiv_id}")
            return None
        
        # Create safe filename
        safe_title = title.replace('\n', ' ').replace('  ', ' ')[:50]
        safe_title = ''.join(c for c in safe_title if c.isalnum() or c in (' ', '-', '_')).strip()
        filename = f"{arxiv_id.replace('/', '_')}_{safe_title}.pdf"
        filepath = os.path.join(self.papers_dir, filename)
        
        logger.info(f"Downloading PDF: {arxiv_id}")
        logger.debug(f"  Title: {title[:80]}...")
        logger.debug(f"  URL: {pdf_url}")
        logger.debug(f"  Saving to: {filename}")
        
        try:
            # Download with proper headers
            headers = {
                'User-Agent': 'Mozilla/5.0 (compatible; ArXiv-Scraper/1.0; Educational-Research)'
            }
            
            response = requests.get(pdf_url, headers=headers, timeout=60, stream=True)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '')
            if 'pdf' not in content_type.lower():
                logger.warning(f"Unexpected content-type: {content_type}")
            
            # Download in chunks
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            file_size = os.path.getsize(filepath)
            logger.info(f"✅ Downloaded: {filename} ({file_size:,} bytes)")
            
            # Verify PDF magic number
            with open(filepath, 'rb') as f:
                magic = f.read(4)
                if magic != b'%PDF':
                    logger.warning(f"File may not be valid PDF (magic: {magic})")
            
            # Add local file info to paper metadata
            paper['local_pdf_path'] = filepath
            paper['local_pdf_filename'] = filename
            paper['pdf_file_size'] = file_size
            paper['downloaded_at'] = datetime.now().isoformat()
            
            return filepath
            
        except requests.RequestException as e:
            logger.error(f"❌ Download failed for {arxiv_id}: {e}")
            if os.path.exists(filepath):
                os.remove(filepath)
            return None
        except Exception as e:
            logger.error(f"❌ Unexpected error downloading {arxiv_id}: {e}")
            if os.path.exists(filepath):
                os.remove(filepath)
            return None
    
    def save_metadata(self, papers: List[Dict[str, Any]], search_query: str) -> str:
        """
        Save papers metadata as JSON.
        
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
            'papers': papers
        }
        
        try:
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            logger.info(f"📄 Saved metadata: {metadata_file}")
            return metadata_file
            
        except Exception as e:
            logger.error(f"Error saving metadata: {e}")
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
        downloaded_count = sum(1 for paper in papers if paper.get('local_pdf_path'))
        
        content = f"""# ArXiv AI Papers - Processing Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Search Period:** Last {days_back} days
**Total Papers Found:** {len(papers)}
**PDFs Downloaded:** {downloaded_count}
**Total Download Size:** {total_size:,} bytes ({total_size/1024/1024:.1f} MB)

## Papers by Category

"""
        
        for category, count in sorted(category_counts.items()):
            content += f"- **{category}**: {count} papers\n"
        
        content += f"""
## Downloaded Papers

"""
        
        for i, paper in enumerate(papers, 1):
            arxiv_id = paper.get('arxiv_id', 'Unknown')
            title = paper.get('title', '').strip().replace('\n', ' ')
            authors = paper.get('authors', [])
            pdf_size = paper.get('pdf_file_size', 0)
            filename = paper.get('local_pdf_filename', 'Not downloaded')
            
            content += f"""### {i}. {arxiv_id}
**Title:** {title}

**Authors:** {', '.join(authors[:3])}{'...' if len(authors) > 3 else ''}

**Category:** {paper.get('primary_category', 'Unknown')}

**Published:** {paper.get('published', 'Unknown')}

**PDF File:** `{filename}` ({pdf_size:,} bytes)

**Abstract:** {paper.get('abstract', '')[:200]}...

---

"""
        
        content += f"""
## Files Generated

- **Metadata:** `papers_metadata_*.json` - Complete structured data
- **Raw API Response:** `raw_api_response.xml` - Original arXiv API response  
- **PDFs:** `downloaded-papers/*.pdf` - Actual research papers
- **This Report:** `summary_report_*.md` - Human-readable summary

## Integration

These files represent the complete output of the arXiv scraper and are ready for:
1. **Unstructured API processing** (PDFs)
2. **Astra DB storage** (metadata)
3. **TLDDR pipeline** (summarization input)

## API Details

- **Base URL:** {self.BASE_URL}
- **Categories Searched:** {', '.join(self.AI_CATEGORIES)}
- **Rate Limiting:** {self.RATE_LIMIT_DELAY}s between calls
- **Sort Order:** By submission date (newest first)
"""
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"📋 Created summary report: {report_file}")
            return report_file
            
        except Exception as e:
            logger.error(f"Error creating summary report: {e}")
            return None
    
    def process_papers(self, max_papers: Optional[int] = None, days_back: int = 7) -> Dict[str, Any]:
        """
        Complete workflow: fetch papers and download PDFs.
        
        Args:
            max_papers: Maximum number of papers to process
            days_back: Number of days to look back
            
        Returns:
            Dictionary with processing results
        """
        logger.info("🚀 Starting complete arXiv AI papers processing")
        if max_papers is None:
            logger.info(f"Parameters: max_papers=ALL, days_back={days_back}")
        else:
            logger.info(f"Parameters: max_papers={max_papers}, days_back={days_back}")
        logger.info(f"Output directory: {self.output_dir}")
        
        # Step 1: Build search query
        search_query = self.build_search_query(days_back)
        
        # Step 2: Fetch papers metadata
        papers = self.fetch_papers_metadata(search_query, max_papers)
        
        if not papers:
            logger.warning("❌ No papers found")
            return {
                'success': False,
                'papers_found': 0,
                'papers_downloaded': 0,
                'message': 'No papers found for the given criteria'
            }
        
        logger.info(f"📄 Found {len(papers)} papers, starting downloads...")
        
        # Step 3: Download PDFs
        downloaded_count = 0
        failed_count = 0
        
        for i, paper in enumerate(papers, 1):
            logger.info(f"🔄 Processing paper {i}/{len(papers)}: {paper['arxiv_id']}")
            
            result = self.download_paper_pdf(paper)
            
            if result:
                downloaded_count += 1
            else:
                failed_count += 1
            
            # Rate limiting between downloads
            if i < len(papers):
                time.sleep(1)  # Brief pause between downloads
        
        # Step 4: Save metadata
        metadata_file = self.save_metadata(papers, search_query)
        
        # Step 5: Create summary report
        report_file = self.create_summary_report(papers, days_back)
        
        # Step 6: Summary
        logger.info("📊 Processing Summary:")
        logger.info(f"   📄 Papers found: {len(papers)}")
        logger.info(f"   ✅ PDFs downloaded: {downloaded_count}")
        logger.info(f"   ❌ Download failures: {failed_count}")
        logger.info(f"   📁 Output directory: {self.output_dir}")
        
        return {
            'success': True,
            'papers_found': len(papers),
            'papers_downloaded': downloaded_count,
            'download_failures': failed_count,
            'output_directory': self.output_dir,
            'metadata_file': metadata_file,
            'summary_report': report_file,
            'papers': papers
        }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Complete arXiv AI papers scraper and downloader',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python arxiv_complete_scraper.py --max-papers 3 --days 7
  python arxiv_complete_scraper.py --max-papers 10 --days 14 --output-dir results
  python arxiv_complete_scraper.py --verbose
        """
    )
    
    parser.add_argument('--max-papers', type=int, default=None, 
                       help='Maximum number of papers to download (default: all papers found)')
    parser.add_argument('--days', type=int, default=7,
                       help='Number of days to look back (default: 7)')
    parser.add_argument('--output-dir', type=str, default='sample-outputs',
                       help='Output directory (default: sample-outputs)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize processor
    processor = ArxivCompleteProcessor(output_dir=args.output_dir)
    
    try:
        # Run complete processing
        results = processor.process_papers(
            max_papers=args.max_papers,
            days_back=args.days
        )
        
        if results['success']:
            print(f"\n🎉 Processing completed successfully!")
            print(f"📄 Papers found: {results['papers_found']}")
            print(f"✅ PDFs downloaded: {results['papers_downloaded']}")
            
            if results['download_failures'] > 0:
                print(f"⚠️  Download failures: {results['download_failures']}")
            
            print(f"📁 Results saved to: {results['output_directory']}")
            
            # Show sample papers
            if results['papers']:
                print(f"\n📋 Sample papers:")
                for paper in results['papers'][:3]:
                    title = paper['title'][:80] + "..." if len(paper['title']) > 80 else paper['title']
                    print(f"  - {paper['arxiv_id']}: {title}")
                    
        else:
            print(f"❌ Processing failed: {results.get('message', 'Unknown error')}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main() 