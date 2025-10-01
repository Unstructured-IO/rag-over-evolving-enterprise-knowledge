#!/usr/bin/env python3
"""
Scrape all blog directory pages with Firecrawl to analyze date patterns.
"""

import os
import json
from datetime import datetime
from pathlib import Path
from firecrawl import Firecrawl
from dotenv import load_dotenv

# Load environment variables
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)

# Initialize Firecrawl
api_key = os.getenv("FIRECRAWL_API_KEY")
if not api_key:
    raise ValueError("FIRECRAWL_API_KEY is required")

client = Firecrawl(api_key=api_key)

# Directory sources to scrape
DIRECTORY_SOURCES = [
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
        'name': 'Google AI Blog',
        'key': 'google',
        'url': 'https://blog.google/technology/google-deepmind/',
        'description': 'Google DeepMind blog posts about AI research and products'
    },
    {
        'name': 'OpenAI News',
        'key': 'openai',
        'url': 'https://openai.com/news/',
        'description': 'Latest news and updates from OpenAI'
    }
]

# Output directory
OUTPUT_DIR = Path(__file__).parent / "scraped-directories"
OUTPUT_DIR.mkdir(exist_ok=True)

def scrape_directory(source: dict) -> dict:
    """
    Scrape a directory page with Firecrawl.
    
    Args:
        source: Source configuration dictionary
        
    Returns:
        Result dictionary with scraped data
    """
    print(f"\n🔥 Scraping: {source['name']}")
    print(f"   URL: {source['url']}")
    
    try:
        # Scrape with Firecrawl - request markdown format
        result = client.scrape(
            url=source['url'],
            formats=['markdown', 'html', 'links']
        )
        
        # Convert Document to dict if needed
        if not isinstance(result, dict):
            result_dict = {}
            if hasattr(result, 'markdown'):
                result_dict['markdown'] = result.markdown
            if hasattr(result, 'html'):
                result_dict['html'] = result.html
            if hasattr(result, 'links'):
                result_dict['links'] = result.links if result.links else []
            if hasattr(result, 'metadata'):
                metadata_obj = result.metadata
                if metadata_obj:
                    if isinstance(metadata_obj, dict):
                        result_dict['metadata'] = metadata_obj
                    else:
                        result_dict['metadata'] = vars(metadata_obj) if hasattr(metadata_obj, '__dict__') else {}
                else:
                    result_dict['metadata'] = {}
            result = result_dict
        
        # Save markdown
        md_file = OUTPUT_DIR / f"{source['key']}_directory.md"
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(result.get('markdown', ''))
        
        # Save HTML
        html_file = OUTPUT_DIR / f"{source['key']}_directory.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(result.get('html', ''))
        
        # Save links
        links_file = OUTPUT_DIR / f"{source['key']}_links.json"
        with open(links_file, 'w', encoding='utf-8') as f:
            json.dump(result.get('links', []), f, indent=2)
        
        print(f"   ✅ Saved markdown: {md_file.name}")
        print(f"   ✅ Saved HTML: {html_file.name}")
        print(f"   ✅ Saved links: {links_file.name}")
        print(f"   📊 Found {len(result.get('links', []))} links")
        
        return {
            'status': 'success',
            'markdown_file': md_file.name,
            'html_file': html_file.name,
            'links_file': links_file.name,
            'link_count': len(result.get('links', [])),
            'scraped_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return {
            'status': 'error',
            'error': str(e),
            'scraped_at': datetime.now().isoformat()
        }

def main():
    """Main execution function."""
    print("=" * 60)
    print("🔥 FIRECRAWL DIRECTORY SCRAPER")
    print("=" * 60)
    print(f"📁 Output directory: {OUTPUT_DIR}")
    print(f"🎯 Scraping {len(DIRECTORY_SOURCES)} directory pages")
    
    results = {
        'scrape_date': datetime.now().isoformat(),
        'total_sources': len(DIRECTORY_SOURCES),
        'sources': {}
    }
    
    # Scrape each directory
    for source in DIRECTORY_SOURCES:
        result = scrape_directory(source)
        results['sources'][source['key']] = {
            'name': source['name'],
            'url': source['url'],
            'description': source['description'],
            **result
        }
    
    # Save metadata
    metadata_file = OUTPUT_DIR / "directories_metadata.json"
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    
    print("\n" + "=" * 60)
    print("📊 SCRAPING SUMMARY")
    print("=" * 60)
    
    successful = sum(1 for s in results['sources'].values() if s['status'] == 'success')
    failed = sum(1 for s in results['sources'].values() if s['status'] == 'error')
    
    print(f"✅ Successful: {successful}")
    print(f"❌ Failed: {failed}")
    print(f"💾 Metadata saved: {metadata_file.name}")
    print("\n🎉 Scraping completed!")
    print("\n📋 Next step: Analyze the markdown files to identify date patterns")

if __name__ == '__main__':
    main() 