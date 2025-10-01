#!/usr/bin/env python3
"""
Newsletter Creation Pipeline

Main orchestrator script that runs the complete pipeline:
1. Retrieves documents from MongoDB
2. Generates summaries using LangChain
3. Creates formatted newsletters

Usage:
    python3 run_newsletter_pipeline.py              # Run full pipeline
    python3 run_newsletter_pipeline.py --summaries-only    # Only generate summaries
    python3 run_newsletter_pipeline.py --newsletters-only  # Only generate newsletters
    python3 run_newsletter_pipeline.py --test-connection   # Test MongoDB connection
"""

import argparse
import sys
from pathlib import Path

from mongodb_client import MongoDBNewsletterClient
from summarizer import DocumentSummarizer
from newsletter_generator import NewsletterGenerator


def test_connections():
    """Test all connections."""
    print("="*60)
    print("🔍 Testing Connections")
    print("="*60)
    
    # Test MongoDB
    print("\n1️⃣ Testing MongoDB connection...")
    try:
        client = MongoDBNewsletterClient()
        stats = client.get_summary_statistics()
        client.close()
        print("✅ MongoDB connection successful")
        mongodb_ok = True
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        mongodb_ok = False
    
    # Test OpenAI
    print("\n2️⃣ Testing OpenAI connection...")
    try:
        summarizer = DocumentSummarizer()
        test_text = "This is a test document."
        result = summarizer.summarize_short_document(test_text)
        print(f"✅ OpenAI connection successful (response: {len(result)} chars)")
        openai_ok = True
    except Exception as e:
        print(f"❌ OpenAI connection failed: {e}")
        openai_ok = False
    
    print("\n" + "="*60)
    if mongodb_ok and openai_ok:
        print("✅ All connections successful")
        return True
    else:
        print("❌ Some connections failed")
        return False


def run_summarization():
    """Run document summarization."""
    print("\n" + "="*60)
    print("📚 STEP 1: Document Summarization")
    print("="*60)
    
    try:
        # Initialize clients
        mongodb_client = MongoDBNewsletterClient()
        summarizer = DocumentSummarizer()
        
        # Get statistics
        stats = mongodb_client.get_summary_statistics()
        
        if stats["total_documents"] == 0:
            print("\n⚠️  No documents found in MongoDB. Please run the data pipeline first.")
            mongodb_client.close()
            return None
        
        # Process documents
        summaries = summarizer.process_all_documents(mongodb_client)
        
        if not summaries:
            print("\n⚠️  No summaries generated. Check document content.")
            mongodb_client.close()
            return None
        
        # Save summaries
        output_path = summarizer.save_summaries(summaries)
        
        # Close connection
        mongodb_client.close()
        
        print(f"\n✅ Summarization complete: {len(summaries)} summaries created")
        return output_path
        
    except Exception as e:
        print(f"\n❌ Error during summarization: {e}")
        import traceback
        traceback.print_exc()
        return None


def run_newsletter_generation(enhanced: bool = True):
    """Run newsletter generation."""
    print("\n" + "="*60)
    print("📰 STEP 2: Newsletter Generation")
    print("="*60)
    
    try:
        # Initialize generator
        generator = NewsletterGenerator()
        
        # Find latest summaries
        summaries_file = generator.find_latest_summaries()
        
        if not summaries_file:
            print("\n❌ No summaries file found. Please run summarization first.")
            return None
        
        # Load summaries
        summaries = generator.load_summaries(summaries_file)
        
        if not summaries:
            print("\n❌ No summaries found in file.")
            return None
        
        # Generate newsletters
        generated_files = generator.generate_newsletters(summaries, enhanced=enhanced)
        
        print(f"\n✅ Newsletter generation complete: {len(generated_files)} newsletters created")
        return generated_files
        
    except Exception as e:
        print(f"\n❌ Error during newsletter generation: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description="Generate newsletters from MongoDB documents"
    )
    parser.add_argument(
        "--summaries-only",
        action="store_true",
        help="Only run document summarization"
    )
    parser.add_argument(
        "--newsletters-only",
        action="store_true",
        help="Only run newsletter generation (requires existing summaries)"
    )
    parser.add_argument(
        "--test-connection",
        action="store_true",
        help="Test connections and exit"
    )
    parser.add_argument(
        "--no-enhancement",
        action="store_true",
        help="Disable AI enhancement of newsletters"
    )
    
    args = parser.parse_args()
    
    print("="*60)
    print("🚀 Newsletter Creation Pipeline")
    print("="*60)
    
    # Test connections if requested
    if args.test_connection:
        success = test_connections()
        return 0 if success else 1
    
    # Run appropriate pipeline steps
    if args.summaries_only:
        # Only summarization
        output_path = run_summarization()
        success = output_path is not None
        
    elif args.newsletters_only:
        # Only newsletter generation
        enhanced = not args.no_enhancement
        generated_files = run_newsletter_generation(enhanced=enhanced)
        success = generated_files is not None
        
    else:
        # Full pipeline
        print("\n🔄 Running full pipeline (summarization + newsletter generation)\n")
        
        # Step 1: Summarization
        output_path = run_summarization()
        
        if not output_path:
            print("\n❌ Pipeline failed at summarization step")
            return 1
        
        # Step 2: Newsletter generation
        enhanced = not args.no_enhancement
        generated_files = run_newsletter_generation(enhanced=enhanced)
        
        if not generated_files:
            print("\n❌ Pipeline failed at newsletter generation step")
            return 1
        
        success = True
    
    # Final summary
    print("\n" + "="*60)
    if success:
        print("🎉 Pipeline Complete!")
        print("="*60)
        
        # Show output locations
        summaries_dir = Path(__file__).parent / "publication-summaries"
        newsletters_dir = Path(__file__).parent / "newsletters"
        
        print(f"\n📁 Output Locations:")
        print(f"   Summaries: {summaries_dir}")
        print(f"   Newsletters: {newsletters_dir}")
        
        return 0
    else:
        print("❌ Pipeline Failed")
        print("="*60)
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 