# arXiv AI Papers Scraper

A production-ready scraper for collecting AI-related research papers from arXiv, with direct S3 streaming and comprehensive metadata extraction.

## 🚀 Features

- **AI-Focused**: Targets 6 key AI categories from arXiv
- **Date Filtering**: Configurable date ranges (default: last 7 days)
- **Direct S3 Streaming**: Streams PDFs directly to cloud storage
- **Rich Metadata**: Extracts comprehensive paper information
- **Rate Limiting**: Respectful API usage with built-in delays
- **Pagination Support**: Handles large result sets automatically
- **Production Ready**: Robust error handling and logging

## 📁 Structure

```
arxiv-scraper/
├── README.md                    # This file
├── arxiv_scraper.py            # Basic arXiv scraper
├── arxiv_complete_scraper.py   # Enhanced scraper with PDF downloads
├── arxiv_s3_scraper.py         # Production scraper with S3 integration
└── sample-outputs/
    ├── papers_metadata_*.json  # Example metadata outputs
    ├── summary_report_*.md     # Human-readable summaries
    └── raw_api_response.xml    # Example arXiv API response
```

## 🎯 Targeted Categories

The scraper focuses on these AI-related arXiv categories:

| Category | Description |
|----------|-------------|
| `cs.AI` | Artificial Intelligence |
| `cs.LG` | Machine Learning |
| `cs.CV` | Computer Vision and Pattern Recognition |
| `cs.CL` | Computation and Language (NLP) |
| `cs.NE` | Neural and Evolutionary Computing |
| `cs.MA` | Multiagent Systems |

## 🔧 Installation

1. **Install Dependencies**:
   ```bash
   pip install requests feedparser boto3 python-dotenv
   ```

2. **Set up Environment** (for S3 integration):
   ```bash
   echo "S3_SOURCE_BUCKET=your-bucket-name" > .env
   ```

## 🚀 Usage

### Production Scraper (Recommended)
```bash
# Basic usage - last 7 days, all papers, with S3 upload
python arxiv_s3_scraper.py

# Custom parameters
python arxiv_s3_scraper.py --days 14 --max-papers 50

# Dry run for testing
python arxiv_s3_scraper.py --dry-run --max-papers 5
```

### Development/Testing Scrapers
```bash
# Basic scraper (local only)
python arxiv_scraper.py --days 3 --max-papers 10

# Enhanced scraper with local PDF downloads
python arxiv_complete_scraper.py --days 7 --max-papers 20
```

### Command Line Options
- `--days N`: Look back N days for papers (default: 7)
- `--max-papers N`: Maximum papers to download (default: all found)
- `--dry-run`: Test mode - no downloads or uploads
- `--verbose`: Enable detailed logging

## 📊 Output

### 1. S3 Storage Structure
```
s3://your-bucket/
└── arxiv/
    ├── papers_metadata_YYYYMMDD_HHMMSS.json  # Complete metadata
    └── papers/
        ├── 2501.12345.pdf                    # Paper PDFs
        ├── 2501.12346.pdf
        └── ...
```

### 2. Local Sample Outputs
```json
{
  "scrape_date": "2025-09-25T14:43:56",
  "query_params": {
    "categories": ["cs.AI", "cs.LG", "cs.CV", "cs.CL", "cs.NE", "cs.MA"],
    "days_back": 7,
    "max_papers": null
  },
  "papers": [
    {
      "arxiv_id": "2501.12345",
      "title": "Advanced AI Techniques for...",
      "authors": ["John Doe", "Jane Smith"],
      "abstract": "This paper presents...",
      "categories": ["cs.AI", "cs.LG"],
      "published": "2025-09-23T09:00:00Z",
      "pdf_url": "http://arxiv.org/pdf/2501.12345.pdf",
      "source": "arxiv",
      "downloaded_at": "2025-09-25T14:44:12"
    }
  ],
  "total_papers": 8,
  "s3_uploads": {
    "pdfs_uploaded": 8,
    "metadata_uploaded": true,
    "bucket": "ai-papers-and-blogs"
  }
}
```

## 🏗️ Architecture

### arXiv API Integration
- **Query Construction**: Builds complex search queries for AI categories
- **Date Filtering**: Uses `submittedDate` parameter for temporal filtering  
- **Pagination**: Automatically handles large result sets with `start` parameter
- **Rate Limiting**: 3-second delays between API calls

### Data Processing
- **XML Parsing**: Uses `feedparser` for robust Atom feed processing
- **Metadata Extraction**: Comprehensive paper information extraction
- **PDF Streaming**: Direct memory-to-S3 streaming without local storage

### S3 Integration  
- **Streaming Uploads**: Efficient memory usage for large files
- **Structured Storage**: Organized folder hierarchy
- **Rich Metadata**: S3 object metadata for each file
- **Error Recovery**: Continues processing even if individual uploads fail

## 🔍 Script Comparison

| Feature | `arxiv_scraper.py` | `arxiv_complete_scraper.py` | `arxiv_s3_scraper.py` |
|---------|-------------------|----------------------------|----------------------|
| **Purpose** | Basic testing | Local development | Production use |
| **PDF Download** | ❌ No | ✅ Local files | ✅ S3 streaming |
| **S3 Integration** | ❌ No | ❌ No | ✅ Yes |
| **Rate Limiting** | ✅ Basic | ✅ Enhanced | ✅ Production |
| **Error Handling** | ✅ Basic | ✅ Good | ✅ Comprehensive |
| **Pagination** | ✅ Yes | ✅ Yes | ✅ Yes |
| **Logging** | ✅ Basic | ✅ Enhanced | ✅ Production |

## 🐛 Troubleshooting

### Common Issues

1. **No papers found**:
   - Check if date range is too restrictive
   - Verify AI categories are publishing papers
   - Try increasing `--days` parameter

2. **S3 upload failures**:
   - Verify AWS credentials are configured
   - Check S3 bucket exists and permissions are correct
   - Ensure `S3_SOURCE_BUCKET` environment variable is set

3. **Rate limiting errors**:
   - Built-in delays should prevent this
   - If issues persist, increase delay in code

### Debugging

Enable verbose logging:
```bash
python arxiv_s3_scraper.py --verbose --dry-run --max-papers 3
```

Check sample outputs:
```bash
ls -la sample-outputs/
cat sample-outputs/papers_metadata_*.json | jq '.total_papers'
```

## 📈 Performance

- **Typical Speed**: ~2-3 papers per minute (including PDF downloads)
- **Memory Usage**: Low - streaming architecture prevents memory buildup
- **API Limits**: Respects arXiv's recommended rate limits
- **Scalability**: Can handle hundreds of papers efficiently

## 🔮 Future Improvements

1. **Enhanced Filtering**: Add subject area and author filtering
2. **Incremental Updates**: Track previously downloaded papers
3. **Content Analysis**: Extract key insights from abstracts
4. **Notification System**: Alert on papers from specific authors/topics
5. **Parallel Processing**: Speed up downloads with concurrent requests

## 📝 Notes

- **Respectful Usage**: Follows arXiv's API guidelines and rate limits
- **Production Ready**: Suitable for automated/scheduled execution
- **Cloud Native**: Designed for serverless and container environments
- **Extensible**: Easy to modify for additional metadata or processing 