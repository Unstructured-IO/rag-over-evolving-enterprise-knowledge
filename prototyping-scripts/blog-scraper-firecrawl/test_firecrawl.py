#!/usr/bin/env python3
"""
Test script for Firecrawl blog scraper functionality.
"""
import sys
from pathlib import Path

# Add the current directory to the Python path
sys.path.append(str(Path(__file__).parent))

def test_configuration():
    """Test configuration loading."""
    print("🧪 Testing configuration...")
    
    try:
        from config import (
            FIRECRAWL_API_KEY,
            BLOG_SOURCES,
            SCRAPED_POSTS_DIR,
            OUTPUT_DIR
        )
        
        print("✅ Configuration loaded successfully")
        print(f"   🔥 Firecrawl API Key: {'*' * 20}...{FIRECRAWL_API_KEY[-10:] if FIRECRAWL_API_KEY else 'NOT SET'}")
        print(f"   🎯 Sources configured: {len(BLOG_SOURCES)}")
        print(f"   📁 Scraped posts dir: {SCRAPED_POSTS_DIR}")
        print(f"   📊 Output dir: {OUTPUT_DIR}")
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_firecrawl_client():
    """Test Firecrawl client connection."""
    print("\n🔥 Testing Firecrawl client...")
    
    try:
        from firecrawl_client import FirecrawlBlogClient
        
        client = FirecrawlBlogClient()
        
        # Test connection
        if client.test_connection():
            print("✅ Firecrawl client test passed")
            return True
        else:
            print("❌ Firecrawl client connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Firecrawl client test failed: {e}")
        return False

def test_blog_processor():
    """Test blog post processor."""
    print("\n📝 Testing blog processor...")
    
    try:
        from blog_processor import BlogPostProcessor
        
        processor = BlogPostProcessor(days_back=7)
        
        # Test with dummy data
        dummy_data = {
            'success': True,
            'source_key': 'test',
            'scraped_at': '2024-01-01T00:00:00',
            'blog_links': ['https://example.com/post1', 'https://example.com/post2'],
            'markdown': '# Test Content\n\nThis is a test.',
            'html': '<h1>Test Content</h1><p>This is a test.</p>'
        }
        
        result = processor.process_scraped_data(dummy_data)
        
        if result.get('success') and result.get('blog_posts'):
            print("✅ Blog processor test passed")
            return True
        else:
            print("❌ Blog processor test failed")
            return False
            
    except Exception as e:
        print(f"❌ Blog processor test failed: {e}")
        return False

def test_directory_scraping():
    """Test directory scraping with one source."""
    print("\n🕷️ Testing directory scraping...")
    
    try:
        from firecrawl_client import FirecrawlBlogClient
        from config import BLOG_SOURCES
        
        client = FirecrawlBlogClient()
        
        # Test with Hugging Face (usually reliable)
        hf_source = next((s for s in BLOG_SOURCES if s['key'] == 'huggingface'), None)
        
        if not hf_source:
            print("❌ Hugging Face source not found")
            return False
        
        print(f"🔍 Testing directory scraping: {hf_source['name']}")
        
        result = client.scrape_blog_directory(hf_source['url'], hf_source['key'])
        
        if result.get('success') and result.get('blog_links'):
            print(f"✅ Directory scraping test passed: found {len(result['blog_links'])} links")
            return True
        else:
            print(f"❌ Directory scraping test failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"❌ Directory scraping test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 FIRECRAWL BLOG SCRAPER TEST SUITE")
    print("=" * 60)
    
    tests = [
        ("Configuration", test_configuration),
        ("Firecrawl Client", test_firecrawl_client),
        ("Blog Processor", test_blog_processor),
        ("Directory Scraping", test_directory_scraping),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 ALL TESTS PASSED!")
        print("✅ Firecrawl blog scraper is ready to use")
        print("\nNext steps:")
        print("   python3 firecrawl_blog_scraper.py")
        print("   python3 firecrawl_blog_scraper.py --individual")
    else:
        print("❌ SOME TESTS FAILED")
        print("⚠️ Please fix the issues above before using the scraper")
    print("=" * 60)
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 