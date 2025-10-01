#!/usr/bin/env python3
"""
Executive Summary Generator

Takes the detailed AI weekly newsletter and condenses it into a ~700 word
executive summary highlighting the most industry-relevant developments.
"""

import os
from typing import Optional
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

# Load environment variables
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)


class ExecutiveSummaryGenerator:
    """Generates concise executive summaries from detailed newsletters."""
    
    def __init__(self, model_name: str = "gpt-4o"):
        """
        Initialize the executive summary generator.
        
        Args:
            model_name: OpenAI model to use (using gpt-4o for better synthesis)
        """
        self.model_name = model_name
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0.3,
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        self.newsletters_dir = Path(__file__).parent / "newsletters"
        
        print(f"✅ Executive summary generator initialized with model: {model_name}")
    
    def find_latest_newsletter(self) -> Path:
        """Find the most recent detailed newsletter."""
        newsletter_files = list(self.newsletters_dir.glob("ai_weekly_digest_*.md"))
        
        if not newsletter_files:
            raise FileNotFoundError("No newsletter files found. Please run generate_weekly_newsletter.py first.")
        
        # Get most recent
        latest = max(newsletter_files, key=lambda p: p.stat().st_mtime)
        print(f"📄 Using newsletter: {latest.name}")
        
        return latest
    
    def load_newsletter(self, newsletter_file: Path) -> str:
        """Load the detailed newsletter content."""
        with open(newsletter_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"✅ Loaded newsletter ({len(content):,} characters)")
        
        return content
    
    def create_executive_summary_prompt(self) -> PromptTemplate:
        """Create the prompt for executive summary generation."""
        template = """You are an expert AI industry analyst creating executive summaries for C-suite executives and industry leaders.

You are given a detailed newsletter containing summaries of recent AI research papers and industry developments. Your task is to create a concise executive summary of approximately 700 words that:

1. **Identifies the most significant industry developments** - Focus on breakthroughs that will impact businesses, products, or the competitive landscape
2. **Highlights practical applications** - Emphasize real-world uses and business implications
3. **Notes key performance milestones** - Include impressive benchmark results or technical achievements
4. **Synthesizes trends** - Look for patterns or themes across multiple developments
5. **Maintains accessibility** - Write for business leaders who may not have deep technical expertise

Structure your summary with:
- A brief opening paragraph highlighting the week's most significant theme or development
- 3-4 paragraphs covering the most important individual developments, organized by impact or theme
- A concluding paragraph on what these developments mean for the AI industry going forward

Target length: approximately 700 words. Be selective - only include the most industry-relevant developments.

Detailed Newsletter:
{newsletter_content}

Executive Summary:"""
        
        return PromptTemplate(template=template, input_variables=["newsletter_content"])
    
    def generate_executive_summary(self, newsletter_content: str) -> str:
        """
        Generate executive summary from newsletter content.
        
        Args:
            newsletter_content: Full newsletter text
            
        Returns:
            Executive summary text
        """
        print(f"\n🤖 Generating executive summary...")
        
        prompt = self.create_executive_summary_prompt()
        formatted_prompt = prompt.format(newsletter_content=newsletter_content)
        
        response = self.llm.invoke(formatted_prompt)
        summary = response.content.strip()
        
        word_count = len(summary.split())
        print(f"✅ Generated summary ({word_count} words, {len(summary)} characters)")
        
        return summary
    
    def format_executive_newsletter(self, summary: str) -> str:
        """
        Format the executive summary as a complete newsletter.
        
        Args:
            summary: Executive summary text
            
        Returns:
            Formatted newsletter
        """
        date_str = datetime.now().strftime("%B %d, %Y")
        
        newsletter = f"""# AI Industry Executive Brief
*{date_str}*

---

## Weekly Highlights: Industry-Relevant AI Developments

{summary}

---

## About This Brief

This executive summary is distilled from our comprehensive weekly digest of AI research papers and industry announcements. It highlights the most significant developments with practical business implications.

*Generated on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}*

---

*For detailed technical information, see the full AI Industry Weekly Digest.*
"""
        
        return newsletter
    
    def save_executive_summary(self, content: str) -> Path:
        """
        Save the executive summary newsletter.
        
        Args:
            content: Formatted executive summary
            
        Returns:
            Path to saved file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ai_executive_brief_{timestamp}.md"
        filepath = self.newsletters_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"\n✅ Executive brief saved: {filepath}")
        
        return filepath
    
    def generate(self) -> Path:
        """Main generation function."""
        print("\n" + "="*60)
        print("📊 Generating Executive Summary")
        print("="*60)
        
        # Load latest newsletter
        newsletter_file = self.find_latest_newsletter()
        newsletter_content = self.load_newsletter(newsletter_file)
        
        # Generate executive summary
        summary = self.generate_executive_summary(newsletter_content)
        
        # Format as newsletter
        formatted = self.format_executive_newsletter(summary)
        
        # Save
        output_path = self.save_executive_summary(formatted)
        
        return output_path


def main():
    """Main execution function."""
    print("="*60)
    print("📊 AI Executive Brief Generator")
    print("="*60)
    print("\nThis tool creates a concise ~700 word executive summary")
    print("from the detailed AI weekly newsletter, focusing on the")
    print("most industry-relevant developments.\n")
    
    try:
        generator = ExecutiveSummaryGenerator()
        output_path = generator.generate()
        
        print("\n" + "="*60)
        print("🎉 Executive Summary Complete!")
        print("="*60)
        print(f"📄 File: {output_path.name}")
        print(f"📍 Location: {output_path.parent}")
        print(f"\n💡 This ~700 word summary highlights the most")
        print(f"   industry-relevant AI developments from this week.")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error generating executive summary: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1) 