# Prototyping Scripts

This directory contains production-ready data collection scripts for AI-related documents.

## 📁 Structure

```
prototyping-scripts/
├── README.md                    # This file
├── requirements.txt            # Python dependencies
├── arxiv-scraper/
│   ├── README.md              # arXiv scraper documentation
│   ├── arxiv_scraper.py       # Basic arXiv scraper
│   ├── arxiv_complete_scraper.py  # Enhanced arXiv scraper
│   ├── arxiv_s3_scraper.py    # Production arXiv scraper
│   └── sample-outputs/        # Example arXiv outputs
└── blog-scraper/
    ├── README.md              # Blog scraper documentation
    ├── directory-pages/       # Downloaded blog directory pages
    ├── sample-outputs/        # Blog scraping results and logs
    └── blog-posts/
        ├── metadata.json      # Generated metadata for all posts
        ├── *.html             # Downloaded blog post HTML files
        └── scripts/           # Modular blog scraper implementation
```

## 🚀 Available Scripts

### 1. arXiv Paper Scrapers (`arxiv-scraper/`)

A comprehensive suite of arXiv scrapers targeting AI research papers:

| Script | Purpose | Features |
|--------|---------|----------|
| `arxiv_scraper.py` | Basic arXiv scraping | Simple API integration, local saves |
| `arxiv_complete_scraper.py` | Enhanced scraping | PDF downloads, metadata extraction |
| `arxiv_s3_scraper.py` | **Production ready** | S3 streaming, rate limiting, robust error handling |

#### Usage:
```bash
cd arxiv-scraper

# Production arXiv scraper (recommended)
python arxiv_s3_scraper.py --days 7 --max-papers 50

# Basic scraper for testing
python arxiv_scraper.py --days 3 --max-papers 5
```

### 2. Blog Scraper System (`blog-scraper/`)

A sophisticated modular blog scraper targeting AI industry blogs:

- **5 AI Blog Sources**: Anthropic, Hugging Face, DeepLearning.AI, Google DeepMind, OpenAI
- **Modular Architecture**: Separate parser for each source
- **S3 Integration**: Automatic upload of HTML posts and metadata
- **Production Ready**: Rate limiting, error handling, Selenium support

#### Usage:
```bash
cd blog-scraper/blog-posts/scripts
python modular_blog_scraper.py --days 7 --max-posts 10
```

## 🔧 Installation

1. **Set up virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment** (for S3 integration):
   ```bash
   echo "S3_SOURCE_BUCKET=your-bucket-name" > .env
   ```

## 📊 Recent Results

### arXiv Scraper (`arxiv-scraper/`)
- Successfully collects AI papers from last 7 days
- Streams PDFs directly to S3 under `arxiv/papers/`
- Generates comprehensive metadata as `arxiv/papers_metadata_*.json`
- **Status**: ✅ Production Ready

### Blog Scraper (`blog-scraper/`)
Latest run collected **7 recent posts**:
- **Hugging Face**: 3 posts (Smol2Operator, Gaia2, community updates)
- **DeepLearning.AI**: 1 post (The Batch Issue 320)
- **OpenAI**: 3 posts (Company, Research, Product categories)
- **Anthropic**: 0 posts (older than 7 days)
- **Google DeepMind**: 0 posts (needs investigation)

Uploads HTML posts to S3 under `blog-posts/{source}/` structure.

**Status**: ✅ Working for most sources

## 🎯 Next Steps

1. **Improve Google DeepMind parser** for better coverage
2. **Integrate with processing pipeline** (Unstructured API)
3. **Set up scheduled execution** for regular data collection
4. **Add content analysis** and summarization features

## 📝 Notes

- All scripts include proper rate limiting and error handling
- Designed for production use with robust logging
- S3 integration ready for cloud deployment
- Modular architecture allows easy extension 