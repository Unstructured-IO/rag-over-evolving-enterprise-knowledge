# Modular Blog Scraper

A sophisticated, modular blog scraper that collects recent AI-related blog posts from multiple sources using source-specific parsers.

## 🚀 Features

- **Modular Architecture**: Separate parser for each blog source
- **Date Filtering**: Only collects posts from the last N days (configurable)
- **Selenium Support**: Handles JavaScript-heavy sites with dynamic content
- **Rate Limiting**: Respectful scraping with built-in delays
- **Metadata Generation**: Automatic JSON metadata file creation
- **S3 Integration**: Automatically uploads HTML posts and metadata to S3
- **Dual Storage**: Saves files locally AND uploads to cloud storage
- **Robust Error Handling**: Continues scraping even if individual sources fail

## 📁 Structure

```
blog-scraper/
├── README.md                    # This file
├── directory-pages/             # Downloaded directory pages
├── sample-outputs/              # Scraping results and logs
└── blog-posts/
    ├── metadata.json           # Generated metadata for all posts
    ├── *.html                  # Downloaded blog post HTML files
    └── scripts/
        ├── modular_blog_scraper.py    # Main scraper script
        └── blog_parsers/
            ├── __init__.py
            ├── base_parser.py         # Base parser class
            ├── anthropic_parser.py    # Anthropic News parser
            ├── huggingface_parser.py  # Hugging Face Blog parser
            ├── openai_parser.py       # OpenAI News parser
            ├── deeplearning_parser.py # DeepLearning.AI Batch parser
            └── google_parser.py       # Google DeepMind Blog parser
```

## 🎯 Supported Sources

| Source | Status | Parser Type | Notes |
|--------|--------|-------------|-------|
| **Hugging Face Blog** | ✅ Working | HTML + Individual Page Check | Excellent coverage |
| **DeepLearning.AI Batch** | ✅ Working | HTML + Individual Page Check | Weekly newsletter format |
| **OpenAI News** | ✅ Working | Next.js JSON + Fallback HTML | Category-based extraction |
| **Anthropic News** | ⚠️ Partial | Next.js JSON | Working but posts often older than 7 days |
| **Google DeepMind** | ⚠️ Needs Work | Selenium + HTML | Requires investigation |

## 🔧 Installation

1. **Install Dependencies**:
   ```bash
   pip install requests beautifulsoup4 lxml selenium webdriver-manager python-dateutil python-dotenv boto3
   ```

2. **Set up Environment** (optional for S3):
   ```bash
   echo "S3_SOURCE_BUCKET=your-bucket-name" > .env
   ```

## 🚀 Usage

### Basic Usage
```bash
cd blog-posts/scripts
python modular_blog_scraper.py
```

### Advanced Options
```bash
# Custom date range and post limits
python modular_blog_scraper.py --days 14 --max-posts 10

# Verbose logging
python modular_blog_scraper.py --verbose

# Help
python modular_blog_scraper.py --help
```

### Command Line Options
- `--days N`: Look for posts from last N days (default: 7)
- `--max-posts N`: Maximum posts to check per source (default: 10)
- `--verbose`: Enable verbose logging

### S3 Configuration
Set your S3 bucket in the environment:
```bash
export S3_SOURCE_BUCKET=your-bucket-name
# OR create a .env file with:
echo "S3_SOURCE_BUCKET=your-bucket-name" > .env
```

If no S3 bucket is configured, files are saved locally only.

## 📊 Output

The scraper generates several outputs:

### 1. Metadata File (`blog-posts/metadata.json`)
```json
{
  "scrape_date": "2025-09-25T16:14:47.531000",
  "days_back": 7,
  "cutoff_date": "2025-09-18T20:14:47.531000+00:00",
  "sources": {
    "huggingface": {
      "name": "Hugging Face Blog",
      "status": "success",
      "posts": [...],
      "total_found": 18,
      "recent_count": 3
    }
  },
  "total_posts": 7,
  "successful_sources": 5,
  "failed_sources": 0
}
```

### 2. Sample Results (`sample-outputs/recent_blog_posts_*.json`)
Detailed results with full post information and scraping statistics.

### 3. Directory Pages (`directory-pages/`)
Cached HTML of blog directory pages for debugging and analysis.

### 4. S3 Storage Structure
When S3 is configured, files are uploaded to:
```
s3://your-bucket/
└── blog-posts/
    ├── metadata.json                    # Scraping metadata
    ├── anthropic-news/
    │   └── {post-slug}.html
    ├── hugging-face-blog/
    │   └── {post-slug}.html
    ├── openai-news/
    │   └── {post-slug}.html
    ├── deeplearningai-batch/
    │   └── {post-slug}.html
    └── google-ai-blog/
        └── {post-slug}.html
```

## 🏗️ Architecture

### Base Parser Class
All parsers inherit from `BaseParser` which provides:
- Date parsing and timezone handling
- URL cleaning and slug extraction  
- Recent post filtering
- Common utility methods

### Parser Interface
Each parser implements:
- `can_parse(html_content)`: Detect if parser can handle content
- `extract_posts(html_content)`: Extract blog post data

### Main Scraper Flow
1. **Download** directory pages (with Selenium if needed)
2. **Parse** using appropriate parser for each source
3. **Check dates** by fetching individual post pages
4. **Filter** posts by date range
5. **Generate** metadata and save results

## 🔍 Parser Details

### Anthropic Parser
- **Format**: Next.js JSON embedded in HTML
- **Method**: Extracts from `self.__next_f.push()` calls
- **Challenge**: Complex nested JSON structure

### Hugging Face Parser  
- **Format**: Standard HTML with `/blog/[slug]` links
- **Method**: Regex pattern matching + individual page checks
- **Reliability**: High - simple, consistent structure

### OpenAI Parser
- **Format**: Next.js JSON + fallback HTML parsing
- **Method**: JSON extraction + link pattern matching
- **Note**: Handles 404 pages gracefully

### DeepLearning.AI Parser
- **Format**: HTML with `/the-batch/` links
- **Method**: Link pattern matching + individual page checks
- **Content**: Weekly newsletter format

### Google Parser
- **Format**: JavaScript-heavy with Selenium required
- **Method**: Dynamic content loading + link extraction
- **Status**: Needs investigation for better coverage

## 🐛 Troubleshooting

### Common Issues

1. **Timezone Errors**:
   - Fixed with proper timezone-aware datetime handling
   - All comparisons use consistent timezone

2. **Selenium Issues**:
   - Automatic ChromeDriver management via webdriver-manager
   - Headless mode for server environments

3. **Rate Limiting**:
   - Built-in delays between requests
   - Respectful scraping practices

4. **Parser Detection**:
   - Each parser has specific detection logic
   - Fallback mechanisms for edge cases

### Debugging

Enable verbose logging:
```bash
python modular_blog_scraper.py --verbose
```

Check individual parsers:
```python
from blog_parsers.huggingface_parser import HuggingFaceParser
# Test parser logic
```

## 🔮 Future Improvements

1. **Enhanced Google Parser**: Better handling of dynamic content
2. **More Sources**: Add additional AI blog sources
3. **Content Analysis**: Extract and analyze blog post content
4. **Scheduling**: Add cron/scheduled execution support
5. **Notifications**: Alert on new posts from key sources

## 📝 Notes

- **Respectful Scraping**: Built-in rate limiting and error handling
- **Timezone Aware**: All date comparisons handle timezones properly  
- **Extensible**: Easy to add new blog sources
- **Robust**: Continues even if individual sources fail
- **Production Ready**: Suitable for automated/scheduled execution 