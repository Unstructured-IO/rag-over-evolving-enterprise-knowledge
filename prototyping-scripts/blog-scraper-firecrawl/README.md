# Firecrawl Blog Scraper

A modern, efficient blog scraper using Firecrawl API to collect recent AI-related blog posts from DeepLearning.AI, Hugging Face, and OpenAI sources. This scraper replaces the manual blog scraping methods with a more reliable and maintainable solution.

## 🚀 Features

- **Firecrawl Integration**: Uses Firecrawl API for reliable, JavaScript-enabled web scraping
- **Structured Data Extraction**: Automatically extracts blog post metadata using Pydantic schemas
- **Batch Processing**: Supports both individual and batch scraping for efficiency
- **Date Filtering**: Only collects posts from the last N days (configurable)
- **Multiple Output Formats**: Saves content in Markdown, HTML, and JSON formats
- **S3 Integration**: Automatically uploads HTML posts and metadata to S3
- **Dual Storage**: Markdown saved locally, HTML uploaded to cloud storage (when S3 configured)
- **Rate Limiting**: Built-in delays to respect server resources
- **Comprehensive Error Handling**: Robust error handling and fallback mechanisms
- **Clean Architecture**: Modular design with separate client, processor, and scraper components

## 📁 Structure

```
blog-scraper-firecrawl/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── config.py                    # Configuration and settings
├── firecrawl_client.py         # Firecrawl API client wrapper
├── blog_processor.py           # Blog post processing and filtering
├── s3_uploader.py              # S3 upload handler
├── firecrawl_blog_scraper.py   # Main scraper script
├── test_firecrawl.py           # Test suite
├── scraped-posts/              # Individual scraped posts (created automatically)
└── output/                     # Scraping results and metadata (created automatically)
```

## 🎯 Supported Sources

| Source | Status | Description |
|--------|--------|-------------|
| **Hugging Face Blog** | ✅ Active | Latest posts about AI models, datasets, and tools |
| **DeepLearning.AI Batch** | ✅ Active | Weekly newsletter covering AI news and insights |
| **OpenAI News** | ✅ Active | Latest news and updates from OpenAI |

## 🔧 Prerequisites

### Environment Variables

Add the following to your `.env` file in the project root:

```bash
# Firecrawl API Configuration
FIRECRAWL_API_KEY="fc-your-firecrawl-api-key"

# S3 Configuration (optional - for cloud storage)
S3_SOURCE_BUCKET="your-s3-bucket-name"
AWS_REGION="us-east-2"  # Optional, defaults to us-east-2
```

**Firecrawl API Key:**
To get a Firecrawl API key:
1. Visit [Firecrawl.dev](https://firecrawl.dev)
2. Sign up for an account
3. Generate an API key from your dashboard

**S3 Configuration (Optional):**
If you want to upload scraped posts to S3:
1. Set `S3_SOURCE_BUCKET` to your bucket name
2. Ensure AWS credentials are configured (via `~/.aws/credentials` or environment variables)
3. If not set, posts will only be saved locally

### Python Dependencies

Install the required packages:

```bash
pip3 install -r requirements.txt
```

Or install individually:
```bash
pip3 install firecrawl-py>=0.0.16 python-dotenv>=1.0.0 python-dateutil>=2.8.0 pydantic>=2.0.0 requests>=2.31.0 boto3>=1.26.0
```

## 🚀 Usage

### Quick Start

```bash
# Test the setup
python3 test_firecrawl.py

# Basic scraping (directory pages only)
python3 firecrawl_blog_scraper.py

# Full scraping with individual posts
python3 firecrawl_blog_scraper.py --individual
```

### Command Line Options

```bash
# Custom date range
python3 firecrawl_blog_scraper.py --days 14

# Limit posts per source
python3 firecrawl_blog_scraper.py --max-posts 10

# Scrape individual posts (more detailed but slower)
python3 firecrawl_blog_scraper.py --individual

# Scrape only one source
python3 firecrawl_blog_scraper.py --source huggingface

# Verbose logging
python3 firecrawl_blog_scraper.py --verbose

# Combined options
python3 firecrawl_blog_scraper.py --days 7 --individual --verbose
```

### Available Options

- `--days N`: Look for posts from last N days (default: 7)
- `--max-posts N`: Maximum posts to process per source (default: 20)
- `--individual`: Scrape individual blog posts for full content
- `--source SOURCE`: Scrape only specific source (huggingface, deeplearning, openai)
- `--verbose`: Enable detailed logging

## 📊 Output

### 1. Scraping Results (`output/`)

Main results file with comprehensive metadata:

```json
{
  "scrape_date": "2024-09-26T15:30:00",
  "days_back": 7,
  "cutoff_date": "2024-09-19T15:30:00+00:00",
  "sources": {
    "huggingface": {
      "name": "Hugging Face Blog",
      "status": "success",
      "posts": [
        {
          "url": "https://huggingface.co/blog/example-post",
          "title": "Example Blog Post",
          "date_published": "2024-09-25T10:00:00+00:00",
          "author": "Author Name",
          "excerpt": "Brief description...",
          "tags": ["AI", "ML"],
          "source_key": "huggingface"
        }
      ],
      "total_found": 15,
      "recent_count": 8
    }
  },
  "total_posts": 25,
  "successful_sources": 3,
  "failed_sources": 0
}
```

### 2. Individual Posts (`scraped-posts/`)

When using `--individual` flag, full content is saved:

- **Markdown files**: Clean, formatted content
- **HTML files**: Original HTML content
- **Metadata**: Extracted structured data

### 3. S3 Storage Structure (Optional)

When S3 is configured, HTML files are uploaded to:
```
s3://your-bucket/
└── blog-posts/
    ├── metadata.json                    # Scraping metadata
    ├── huggingface/
    │   └── {post-slug}.html
    ├── openai/
    │   └── {post-slug}.html
    └── deeplearning/
        └── {post-slug}.html
```

Files are organized by source for easy retrieval and processing. Markdown files are saved locally only.

### 4. Processing Features

- **Date Filtering**: Only recent posts within specified timeframe
- **Duplicate Removal**: Automatic deduplication of URLs
- **Content Extraction**: Title, date, author, excerpt, and tags
- **Error Recovery**: Continues processing even if individual sources fail

## 🏗️ Architecture

### Components

1. **Config (`config.py`)**: Environment variables and settings
2. **Firecrawl Client (`firecrawl_client.py`)**: API wrapper with blog-specific methods
3. **Blog Processor (`blog_processor.py`)**: Content processing and filtering
4. **Main Scraper (`firecrawl_blog_scraper.py`)**: Orchestrates the scraping process

### Data Flow

1. **Directory Scraping**: Scrape blog directory pages to find post URLs
2. **Link Extraction**: Filter and extract relevant blog post links
3. **Individual Scraping** (optional): Scrape full content of individual posts
4. **Processing**: Extract metadata, filter by date, organize content
5. **Storage**: Save results in multiple formats

## 🔍 Key Advantages Over Manual Scraping

| Feature | Manual Scraper | Firecrawl Scraper |
|---------|---------------|-------------------|
| **JavaScript Support** | Selenium required | Built-in JS rendering |
| **Anti-bot Handling** | Manual proxy setup | Automatic proxy rotation |
| **Structured Data** | Manual parsing | AI-powered extraction |
| **Rate Limiting** | Manual implementation | Built-in smart throttling |
| **Reliability** | Site-specific issues | Robust across sites |
| **Maintenance** | High (site changes) | Low (API handles changes) |
| **Performance** | Slower (browser overhead) | Faster (optimized API) |

## 🧪 Testing

Run the test suite to verify everything is working:

```bash
python3 test_firecrawl.py
```

The test suite checks:
- ✅ Configuration loading
- ✅ Firecrawl API connection
- ✅ Blog post processing
- ✅ Directory scraping functionality

## 🔧 Configuration

### Firecrawl Settings

Modify `config.py` to adjust:

- `DEFAULT_DAYS_BACK`: How many days to look back (default: 7)
- `MAX_POSTS_PER_SOURCE`: Maximum posts per source (default: 20)
- `FIRECRAWL_TIMEOUT`: API timeout in milliseconds (default: 120000)
- `REQUEST_DELAY`: Delay between requests in seconds (default: 2)

### Adding New Sources

To add a new blog source, update `BLOG_SOURCES` in `config.py`:

```python
{
    'name': 'New Blog',
    'key': 'newblog',
    'url': 'https://newblog.com/posts',
    'description': 'Description of the blog'
}
```

Then update the link filtering logic in `firecrawl_client.py`.

## 📈 Performance

### Scraping Modes

1. **Directory Only** (default): Fast, gets post URLs and basic info
2. **Individual Posts** (`--individual`): Slower, gets full content

### Typical Performance

- **Directory scraping**: ~10-30 seconds for all sources
- **Individual posts**: ~2-5 minutes depending on post count
- **Batch scraping**: More efficient for multiple posts

### API Usage

Firecrawl API usage depends on:
- Number of pages scraped
- Content complexity
- Structured data extraction

Monitor your usage at [Firecrawl Dashboard](https://firecrawl.dev/dashboard).

## 🐛 Troubleshooting

### Common Issues

1. **"FIRECRAWL_API_KEY is required"**
   - Add your API key to the `.env` file in the project root
   - Verify the key is correct and active

2. **"Connection test failed"**
   - Check internet connection
   - Verify API key is valid
   - Check Firecrawl service status

3. **"No blog links found"**
   - Source website may have changed structure
   - Check if the source URL is accessible
   - Review link filtering logic for the source

4. **Rate limiting errors**
   - Increase `REQUEST_DELAY` in config
   - Use `--max-posts` to limit scraping volume
   - Consider upgrading Firecrawl plan

### Debug Mode

Enable verbose logging for detailed information:

```bash
python3 firecrawl_blog_scraper.py --verbose
```

### Manual Testing

Test individual components:

```bash
# Test Firecrawl client
python3 -c "from firecrawl_client import test_client; test_client()"

# Test specific source
python3 firecrawl_blog_scraper.py --source huggingface --verbose
```

## 🔮 Future Enhancements

- **Content Analysis**: Extract key topics and themes
- **Scheduling**: Add cron/scheduled execution
- **Email Notifications**: Alert on new posts
- **RSS Feed Generation**: Create RSS feeds from scraped content
- **Database Storage**: Store results in database
- **Web Interface**: Add simple web UI for results

## 📝 Comparison with Manual Scraper

| Aspect | Manual Scraper | Firecrawl Scraper |
|--------|---------------|-------------------|
| Setup Complexity | High (Selenium, drivers) | Low (API key only) |
| Reliability | Medium (site-dependent) | High (API handles issues) |
| Maintenance | High (frequent updates) | Low (API abstracts changes) |
| Performance | Variable | Consistent |
| JavaScript Support | Selenium required | Built-in |
| Structured Data | Manual extraction | AI-powered |
| Cost | Free (but resource-intensive) | API usage fees |

## 📄 License

This code is part of the newsletter scraping and summarization project. 