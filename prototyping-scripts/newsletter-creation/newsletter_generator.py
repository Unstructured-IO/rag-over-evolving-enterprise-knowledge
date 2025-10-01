"""
Newsletter Generator

Creates formatted newsletters from document summaries.
Generates both per-source newsletters and combined weekly digests.
"""

import os
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

# Load environment variables
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)

# Output directory
NEWSLETTERS_DIR = Path(__file__).parent / "newsletters"
NEWSLETTERS_DIR.mkdir(exist_ok=True)

# Source display names
SOURCE_NAMES = {
    "arxiv": "ArXiv Research Papers",
    "huggingface": "Hugging Face Blog",
    "deeplearning": "DeepLearning.AI The Batch",
    "anthropic": "Anthropic News",
    "openai": "OpenAI News",
    "google": "Google AI Blog"
}


class NewsletterGenerator:
    """Generates formatted newsletters from document summaries."""
    
    def __init__(self, model_name: str = "gpt-4o-mini"):
        """
        Initialize the newsletter generator.
        
        Args:
            model_name: OpenAI model to use for newsletter generation
        """
        self.model_name = model_name
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0.5,
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        print(f"✅ Newsletter generator initialized with model: {model_name}")
    
    def load_summaries(self, summaries_file: Path) -> List[Dict[str, Any]]:
        """
        Load summaries from JSON file.
        
        Args:
            summaries_file: Path to summaries JSON file
            
        Returns:
            List of summary dictionaries
        """
        with open(summaries_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        summaries = data.get("summaries", [])
        print(f"📄 Loaded {len(summaries)} summaries from {summaries_file.name}")
        
        return summaries
    
    def group_by_source(self, summaries: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Group summaries by source.
        
        Args:
            summaries: List of summary dictionaries
            
        Returns:
            Dictionary mapping source to list of summaries
        """
        grouped = defaultdict(list)
        
        for summary in summaries:
            source = summary.get("source", "unknown")
            grouped[source].append(summary)
        
        return dict(grouped)
    
    def create_simple_newsletter(self, summaries: List[Dict[str, Any]], title: str) -> str:
        """
        Create a simple formatted newsletter from summaries.
        
        Args:
            summaries: List of summary dictionaries
            title: Newsletter title
            
        Returns:
            Markdown formatted newsletter
        """
        date_str = datetime.now().strftime("%B %d, %Y")
        
        # Build newsletter header
        newsletter_parts = [
            f"# {title}",
            f"*Generated on {date_str}*",
            "",
            "---",
            ""
        ]
        
        # Group by source if multiple sources
        grouped = self.group_by_source(summaries)
        
        if len(grouped) > 1:
            # Multiple sources - organize by source
            newsletter_parts.append("## Recent Publications by Source")
            newsletter_parts.append("")
            
            for source, source_summaries in grouped.items():
                source_name = SOURCE_NAMES.get(source, source.title())
                newsletter_parts.append(f"### {source_name}")
                newsletter_parts.append(f"*{len(source_summaries)} publications*")
                newsletter_parts.append("")
                
                for summary in source_summaries:
                    self._add_summary_to_newsletter(newsletter_parts, summary)
                
                newsletter_parts.append("")
        else:
            # Single source
            newsletter_parts.append("## Key Insights")
            newsletter_parts.append("")
            
            for summary in summaries:
                self._add_summary_to_newsletter(newsletter_parts, summary)
        
        # Add footer
        newsletter_parts.extend([
            "---",
            "",
            f"*This newsletter was generated from {len(summaries)} document summaries using AI analysis.*"
        ])
        
        return "\n".join(newsletter_parts)
    
    def _add_summary_to_newsletter(self, parts: List[str], summary: Dict[str, Any]):
        """Add a single summary to the newsletter parts list."""
        filename = summary.get("filename", "Unknown")
        summary_text = summary.get("summary", "")
        url = summary.get("url", "")
        date_published = summary.get("date_published", "")
        
        # Format title
        title = filename.replace(".pdf", "").replace(".html", "")
        title = title.replace("_", " ").replace("-", " ").title()
        
        parts.append(f"#### {title}")
        
        # Add date if available
        if date_published:
            try:
                date_obj = datetime.fromisoformat(date_published.replace('Z', '+00:00'))
                date_str = date_obj.strftime("%B %d, %Y")
                parts.append(f"*Published: {date_str}*")
            except:
                pass
        
        parts.append("")
        parts.append(summary_text)
        
        # Add URL if available
        if url:
            parts.append(f"\n[Read more]({url})")
        
        parts.append("")
    
    def create_ai_enhanced_newsletter(self, summaries: List[Dict[str, Any]], title: str) -> str:
        """
        Create an AI-enhanced newsletter with better narrative flow.
        
        Args:
            summaries: List of summary dictionaries
            title: Newsletter title
            
        Returns:
            Markdown formatted newsletter
        """
        # First create the simple version
        simple_newsletter = self.create_simple_newsletter(summaries, title)
        
        # Create prompt for enhancement
        prompt_template = """You are an expert newsletter writer for the AI/ML industry.

Below is a newsletter draft with individual document summaries. Please rewrite it to:
1. Add a brief introductory paragraph highlighting the key themes
2. Maintain all the individual summaries and their structure
3. Add smooth transitions between sections
4. Add a concluding paragraph about what these developments mean for the field

Keep all the original summaries, URLs, and metadata. Just enhance the narrative flow.

Draft newsletter:
{newsletter_draft}

Enhanced newsletter:"""
        
        prompt = PromptTemplate(template=prompt_template, input_variables=["newsletter_draft"])
        formatted_prompt = prompt.format(newsletter_draft=simple_newsletter)
        
        try:
            response = self.llm.invoke(formatted_prompt)
            enhanced = response.content.strip()
            return enhanced
        except Exception as e:
            print(f"   ⚠️  Error enhancing newsletter, using simple version: {e}")
            return simple_newsletter
    
    def generate_newsletters(self, summaries: List[Dict[str, Any]], enhanced: bool = True) -> Dict[str, Path]:
        """
        Generate newsletters from summaries.
        
        Args:
            summaries: List of summary dictionaries
            enhanced: Whether to use AI enhancement
            
        Returns:
            Dictionary mapping newsletter type to file path
        """
        print("\n" + "="*60)
        print("📰 Generating Newsletters")
        print("="*60)
        
        generated_files = {}
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Group by source
        grouped = self.group_by_source(summaries)
        
        # Generate per-source newsletters
        print(f"\n📝 Generating source-specific newsletters...")
        for source, source_summaries in grouped.items():
            source_name = SOURCE_NAMES.get(source, source.title())
            print(f"   • {source_name} ({len(source_summaries)} summaries)")
            
            title = f"{source_name} - Recent Updates"
            
            if enhanced and len(source_summaries) > 1:
                content = self.create_ai_enhanced_newsletter(source_summaries, title)
            else:
                content = self.create_simple_newsletter(source_summaries, title)
            
            filename = f"newsletter_{source}_{timestamp}.md"
            filepath = NEWSLETTERS_DIR / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            generated_files[source] = filepath
            print(f"   ✅ Saved: {filename}")
        
        # Generate weekly combined newsletter (PRIMARY OUTPUT)
        print(f"\n📰 Generating weekly newsletter (primary output)...")
        title = "AI/ML Weekly Newsletter"
        
        if enhanced and len(summaries) > 1:
            content = self.create_ai_enhanced_newsletter(summaries, title)
        else:
            content = self.create_simple_newsletter(summaries, title)
        
        filename = f"newsletter_weekly_{timestamp}.md"
        filepath = NEWSLETTERS_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        generated_files["weekly"] = filepath
        print(f"   ✅ Saved: {filename}")
        print(f"   ⭐ This is your main weekly newsletter!")
        
        return generated_files
    
    def find_latest_summaries(self) -> Optional[Path]:
        """
        Find the most recent summaries file.
        
        Returns:
            Path to latest summaries file or None
        """
        summaries_dir = Path(__file__).parent / "publication-summaries"
        
        if not summaries_dir.exists():
            return None
        
        summary_files = list(summaries_dir.glob("summaries_*.json"))
        
        if not summary_files:
            return None
        
        # Sort by modification time
        latest = max(summary_files, key=lambda p: p.stat().st_mtime)
        
        return latest


def main():
    """Main execution function."""
    print("="*60)
    print("📰 Newsletter Generation Pipeline")
    print("="*60)
    
    try:
        generator = NewsletterGenerator()
        
        # Find latest summaries file
        print("\n1️⃣ Finding summaries file...")
        summaries_file = generator.find_latest_summaries()
        
        if not summaries_file:
            print("❌ No summaries file found. Please run summarizer.py first.")
            return False
        
        # Load summaries
        print("\n2️⃣ Loading summaries...")
        summaries = generator.load_summaries(summaries_file)
        
        if not summaries:
            print("❌ No summaries found in file.")
            return False
        
        # Generate newsletters
        print("\n3️⃣ Generating newsletters...")
        generated_files = generator.generate_newsletters(summaries, enhanced=True)
        
        # Print summary
        print("\n" + "="*60)
        print("📊 Newsletter Generation Complete")
        print("="*60)
        print(f"✅ Generated {len(generated_files)} newsletters:")
        for newsletter_type, filepath in generated_files.items():
            print(f"   • {newsletter_type}: {filepath.name}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error in newsletter generation: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1) 