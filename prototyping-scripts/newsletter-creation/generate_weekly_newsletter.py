#!/usr/bin/env python3
"""
Weekly AI Newsletter Generator

Creates a one-page markdown newsletter highlighting recent AI industry developments
from research papers and blog posts.
"""

import json
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime
from collections import defaultdict


class WeeklyNewsletterGenerator:
    """Generates a concise one-page AI industry newsletter."""
    
    def __init__(self):
        """Initialize the newsletter generator."""
        self.summaries_dir = Path(__file__).parent / "publication-summaries"
        self.newsletters_dir = Path(__file__).parent / "newsletters"
        self.newsletters_dir.mkdir(exist_ok=True)
        
        # Source names for display
        self.source_names = {
            "arxiv": "📄 Research Papers",
            "papers": "📄 Research Papers",
            "huggingface": "🤗 Hugging Face",
            "deeplearning": "📚 DeepLearning.AI",
            "anthropic": "🔬 Anthropic",
            "openai": "🚀 OpenAI",
            "google": "🔍 Google AI"
        }
    
    def find_latest_summaries(self) -> Path:
        """Find the most recent summaries file."""
        summary_files = list(self.summaries_dir.glob("composite_summaries_*.json"))
        
        if not summary_files:
            raise FileNotFoundError("No summary files found. Please run composite_element_summarizer.py first.")
        
        # Get most recent
        latest = max(summary_files, key=lambda p: p.stat().st_mtime)
        print(f"📄 Using summaries: {latest.name}")
        
        return latest
    
    def load_summaries(self, summaries_file: Path) -> List[Dict[str, Any]]:
        """Load summaries from JSON file."""
        with open(summaries_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        summaries = data.get("summaries", [])
        print(f"✅ Loaded {len(summaries)} summaries")
        
        return summaries
    
    def group_by_source(self, summaries: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Group summaries by source."""
        grouped = defaultdict(list)
        
        for summary in summaries:
            source = summary.get("source", "unknown")
            grouped[source].append(summary)
        
        return dict(grouped)
    
    def create_newsletter_header(self) -> str:
        """Create the newsletter header."""
        date_str = datetime.now().strftime("%B %d, %Y")
        
        return f"""# AI Industry Weekly Digest
*{date_str}*

---

## This Week's Highlights

This newsletter provides a curated overview of recent developments in artificial intelligence, covering breakthrough research, industry announcements, and practical applications shaping the future of AI.

---
"""
    
    def create_source_section(self, source: str, summaries: List[Dict[str, Any]]) -> str:
        """Create a section for a specific source."""
        source_name = self.source_names.get(source, source.title())
        
        section = f"\n## {source_name}\n\n"
        
        for summary in summaries:
            filename = summary.get("filename", "Unknown")
            summary_text = summary.get("summary", "")
            url = summary.get("url", "")
            
            # Create a clean title from filename
            title = filename.replace(".pdf", "").replace(".html", "")
            title = title.replace("_", " ").replace("-", " ").title()
            
            # Truncate long titles
            if len(title) > 80:
                title = title[:77] + "..."
            
            section += f"### {title}\n\n"
            section += f"{summary_text}\n\n"
            
            # Add source link if available
            if url and url.startswith("s3://"):
                # Extract readable path
                readable_url = url.replace("s3://ai-papers-and-blogs/", "")
                section += f"*Source: {readable_url}*\n\n"
            
            section += "---\n\n"
        
        return section
    
    def create_newsletter_footer(self, total_summaries: int) -> str:
        """Create the newsletter footer."""
        return f"""
---

## About This Newsletter

This newsletter was automatically generated from {total_summaries} recent publications, including research papers from arXiv and blog posts from leading AI organizations. Summaries focus on novel advancements, state-of-the-art techniques, and practical applications relevant to the AI industry.

*Generated on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}*
"""
    
    def generate_newsletter(self) -> Path:
        """Generate the weekly newsletter."""
        print("\n" + "="*60)
        print("📰 Generating Weekly AI Newsletter")
        print("="*60)
        
        # Load summaries
        summaries_file = self.find_latest_summaries()
        summaries = self.load_summaries(summaries_file)
        
        if not summaries:
            print("❌ No summaries found")
            return None
        
        # Group by source
        grouped = self.group_by_source(summaries)
        
        # Build newsletter
        newsletter_parts = [self.create_newsletter_header()]
        
        # Add sections by source (prioritize research papers first)
        priority_sources = ["papers", "arxiv"]
        other_sources = [s for s in grouped.keys() if s not in priority_sources]
        
        for source in priority_sources:
            if source in grouped:
                print(f"   📝 Adding {source} section ({len(grouped[source])} items)")
                newsletter_parts.append(self.create_source_section(source, grouped[source]))
        
        for source in sorted(other_sources):
            print(f"   📝 Adding {source} section ({len(grouped[source])} items)")
            newsletter_parts.append(self.create_source_section(source, grouped[source]))
        
        # Add footer
        newsletter_parts.append(self.create_newsletter_footer(len(summaries)))
        
        # Combine
        newsletter_content = "".join(newsletter_parts)
        
        # Save
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ai_weekly_digest_{timestamp}.md"
        filepath = self.newsletters_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(newsletter_content)
        
        print(f"\n✅ Newsletter saved: {filepath}")
        print(f"📊 Total items: {len(summaries)}")
        print(f"📁 Sources: {len(grouped)}")
        
        return filepath


def main():
    """Main execution function."""
    print("="*60)
    print("📰 AI Weekly Newsletter Generator")
    print("="*60)
    
    try:
        generator = WeeklyNewsletterGenerator()
        newsletter_path = generator.generate_newsletter()
        
        if newsletter_path:
            print("\n" + "="*60)
            print("🎉 Newsletter Generation Complete!")
            print("="*60)
            print(f"📄 File: {newsletter_path.name}")
            print(f"📍 Location: {newsletter_path.parent}")
            return True
        else:
            return False
        
    except Exception as e:
        print(f"\n❌ Error generating newsletter: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1) 