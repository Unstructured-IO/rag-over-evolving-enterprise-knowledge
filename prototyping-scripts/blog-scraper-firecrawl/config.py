"""
Configuration for Firecrawl blog scraper.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from typing import List, Dict, Any

# Load environment variables from the project root (three levels up)
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)

# Environment variables
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY")

# Validate required environment variables
if not FIRECRAWL_API_KEY:
    raise ValueError("FIRECRAWL_API_KEY is required. Please set it in your .env file.")

# Directory paths
SCRIPT_DIR = Path(__file__).parent
SCRAPED_POSTS_DIR = SCRIPT_DIR / "scraped-posts"
OUTPUT_DIR = SCRIPT_DIR / "output"

# Ensure directories exist
SCRAPED_POSTS_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Blog sources configuration
BLOG_SOURCES = [
    {
        'name': 'Hugging Face Blog',
        'key': 'huggingface',
        'url': 'https://huggingface.co/blog',
        'description': 'Latest posts from Hugging Face blog about AI models, datasets, and tools'
    },
    {
        'name': 'DeepLearning.AI Batch',
        'key': 'deeplearning',
        'url': 'https://www.deeplearning.ai/the-batch/',
        'description': 'Weekly newsletter from DeepLearning.AI covering AI news and insights'
    },
    {
        'name': 'Anthropic News',
        'key': 'anthropic',
        'url': 'https://www.anthropic.com/news',
        'description': 'News and updates from Anthropic'
    },
    {
        'name': 'OpenAI News',
        'key': 'openai',
        'url': 'https://openai.com/news/',
        'description': 'Latest news and updates from OpenAI'
    },
    {
        'name': 'Google AI Blog',
        'key': 'google',
        'url': 'https://blog.google/technology/google-deepmind/',
        'description': 'Google DeepMind blog posts about AI research and products'
    }
]

# Scraping configuration
DEFAULT_DAYS_BACK = 7
MAX_POSTS_PER_SOURCE = 20
FIRECRAWL_TIMEOUT = 120000  # 2 minutes
DEFAULT_OUTPUT_FORMATS = ["markdown", "html"]

# Rate limiting
REQUEST_DELAY = 2  # seconds between requests

print(f"✅ Configuration loaded successfully")
print(f"🔥 Firecrawl API Key: {'*' * 20}...{FIRECRAWL_API_KEY[-10:] if FIRECRAWL_API_KEY else 'NOT SET'}")
print(f"📁 Scraped Posts Directory: {SCRAPED_POSTS_DIR}")
print(f"📊 Output Directory: {OUTPUT_DIR}")
print(f"🎯 Target Sources: {len(BLOG_SOURCES)} sources configured") 