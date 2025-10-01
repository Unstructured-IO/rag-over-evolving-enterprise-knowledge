#!/usr/bin/env python3
"""
Customizable Newsletter Generator for Notebook

Allows users to specify custom instructions for both:
1. Detailed document summarization from MongoDB
2. Executive brief generation from detailed summaries

This version is designed for integration into the Jupyter notebook.
"""

import os
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv

from pymongo import MongoClient
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

# Load environment variables at module level
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)


class CustomizableNewsletterPipeline:
    """
    Complete newsletter generation pipeline with customizable prompts.
    
    Generates:
    1. Individual document summaries from MongoDB (detailed)
    2. Detailed newsletter from summaries
    3. Executive brief from detailed newsletter (~700 words)
    """
    
    def __init__(
        self,
        summarization_instructions: str = None,
        executive_brief_instructions: str = None,
        summary_model: str = "gpt-4o-mini",
        synthesis_model: str = "gpt-4o"
    ):
        """
        Initialize the newsletter pipeline with custom instructions.
        
        Args:
            summarization_instructions: Custom instructions for document summarization
                                       (default: AI industry-focused, max 12 sentences)
            executive_brief_instructions: Custom instructions for executive brief
                                         (default: ~700 words, industry impact focus)
            summary_model: Model for document summarization (default: gpt-4o-mini)
            synthesis_model: Model for executive synthesis (default: gpt-4o)
        """
        # Set default instructions if not provided
        self.summarization_instructions = summarization_instructions or self._default_summarization_instructions()
        self.executive_brief_instructions = executive_brief_instructions or self._default_executive_brief_instructions()
        
        # Initialize LLMs
        self.summary_llm = ChatOpenAI(
            model=summary_model,
            temperature=0.3,
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        self.synthesis_llm = ChatOpenAI(
            model=synthesis_model,
            temperature=0.3,
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # MongoDB connection details
        self.mongodb_uri = os.getenv("MONGODB_URI")
        self.database_name = os.getenv("MONGODB_DATABASE")
        self.collection_name = os.getenv("MONGODB_COLLECTION")
        
        # Output directories
        self.summaries_dir = Path("publication-summaries")
        self.newsletters_dir = Path("newsletters")
        self.summaries_dir.mkdir(exist_ok=True)
        self.newsletters_dir.mkdir(exist_ok=True)
        
        print("✅ Newsletter pipeline initialized")
        print(f"   Summary model: {summary_model}")
        print(f"   Synthesis model: {synthesis_model}")
        print(f"   Custom summarization: {'Yes' if summarization_instructions else 'No (using defaults)'}")
        print(f"   Custom executive brief: {'Yes' if executive_brief_instructions else 'No (using defaults)'}")
    
    def _default_summarization_instructions(self) -> str:
        """Default instructions for document summarization."""
        return """You are an expert at summarizing AI research papers and industry developments.

Please write a concise, informative summary of the following content, focusing specifically on:
- Novel advancements or breakthroughs in AI/ML
- State-of-the-art techniques or methodologies
- Performance improvements or benchmark results
- Practical applications and industry impact
- Significance to the AI research community

Keep the summary focused and relevant to AI industry professionals. Maximum 12 sentences."""
    
    def _default_executive_brief_instructions(self) -> str:
        """Default instructions for executive brief generation."""
        return """You are an expert AI industry analyst creating executive summaries for C-suite executives and industry leaders.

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

Target length: approximately 700 words. Be selective - only include the most industry-relevant developments."""
    
    # ============================================================
    # STAGE 1: MongoDB Retrieval and Document Summarization
    # ============================================================
    
    def connect_to_mongodb(self):
        """Connect to MongoDB and return collection."""
        print(f"\n🔗 Connecting to MongoDB...")
        print(f"   Database: {self.database_name}")
        print(f"   Collection: {self.collection_name}")
        
        client = MongoClient(self.mongodb_uri)
        db = client[self.database_name]
        collection = db[self.collection_name]
        
        # Test connection
        doc_count = collection.count_documents({"type": "CompositeElement"})
        print(f"✅ Connected successfully")
        print(f"   Total CompositeElement documents: {doc_count}")
        
        return collection
    
    def retrieve_and_group_documents(self, collection) -> Dict[str, List[Dict[str, Any]]]:
        """Retrieve CompositeElements and group by filename."""
        print(f"\n📥 Retrieving and grouping documents...")
        
        query = {"type": "CompositeElement"}
        documents = list(collection.find(query))
        
        # Group by filename
        grouped = defaultdict(list)
        for doc in documents:
            metadata = doc.get("metadata", {})
            filename = metadata.get("filename", "unknown")
            grouped[filename].append(doc)
        
        print(f"✅ Retrieved {len(documents)} documents")
        print(f"✅ Grouped into {len(grouped)} unique files")
        
        return dict(grouped)
    
    def concatenate_by_page_order(self, documents: List[Dict[str, Any]]) -> str:
        """Sort by page_number and concatenate text."""
        # Sort by page_number
        sorted_docs = sorted(
            documents,
            key=lambda d: d.get("metadata", {}).get("page_number", 0)
        )
        
        # Concatenate text
        full_text = "\n\n".join([
            doc.get("text", "") for doc in sorted_docs if doc.get("text")
        ])
        
        return full_text
    
    def create_summary_prompt(self, text: str) -> str:
        """Create prompt for document summarization."""
        return f"""{self.summarization_instructions}

Content:
{text}

Summary:"""
    
    def summarize_document(self, filename: str, text: str) -> str:
        """Generate summary for a single document."""
        if not text or len(text.strip()) == 0:
            print(f"   ⚠️  Empty document, skipping: {filename}")
            return ""
        
        text_length = len(text)
        print(f"   📝 Summarizing: {filename} ({text_length:,} chars)")
        
        try:
            # Truncate if too long
            max_input_chars = 100000
            if text_length > max_input_chars:
                print(f"   ⚠️  Text too long, truncating to {max_input_chars:,} chars")
                text = text[:max_input_chars]
            
            prompt = self.create_summary_prompt(text)
            response = self.summary_llm.invoke(prompt)
            summary = response.content.strip()
            
            print(f"   ✅ Summary created ({len(summary)} chars)")
            return summary
            
        except Exception as e:
            print(f"   ❌ Error summarizing {filename}: {e}")
            return ""
    
    def generate_all_summaries(self) -> Path:
        """
        Generate summaries for all documents in MongoDB.
        
        Returns:
            Path to saved summaries JSON file
        """
        print("\n" + "="*60)
        print("📝 STAGE 1: Document Summarization")
        print("="*60)
        
        # Connect and retrieve
        collection = self.connect_to_mongodb()
        grouped_docs = self.retrieve_and_group_documents(collection)
        
        # Process each file
        print(f"\n📊 Processing {len(grouped_docs)} files...")
        summaries = []
        
        for filename, documents in grouped_docs.items():
            print(f"\n📄 File: {filename}")
            print(f"   Pages: {len(documents)}")
            
            # Concatenate by page order
            full_text = self.concatenate_by_page_order(documents)
            
            # Generate summary
            summary = self.summarize_document(filename, full_text)
            
            if summary:
                # Extract metadata
                first_doc = documents[0]
                metadata = first_doc.get("metadata", {})
                
                summaries.append({
                    "filename": filename,
                    "source": metadata.get("source", "unknown"),
                    "url": metadata.get("url", ""),
                    "summary": summary,
                    "char_count": len(summary),
                    "page_count": len(documents)
                })
        
        # Save summaries
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_data = {
            "generated_at": datetime.now().isoformat(),
            "total_files": len(summaries),
            "summaries": summaries
        }
        
        output_file = self.summaries_dir / f"composite_summaries_{timestamp}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n✅ Summaries saved: {output_file}")
        print(f"📊 Total summaries: {len(summaries)}")
        
        return output_file
    
    # ============================================================
    # STAGE 2: Detailed Newsletter Generation
    # ============================================================
    
    def generate_detailed_newsletter(self, summaries_file: Path = None) -> Path:
        """
        Generate detailed newsletter from summaries.
        
        Args:
            summaries_file: Path to summaries JSON (uses latest if None)
            
        Returns:
            Path to detailed newsletter
        """
        print("\n" + "="*60)
        print("📰 STAGE 2: Detailed Newsletter Generation")
        print("="*60)
        
        # Find latest summaries if not specified
        if summaries_file is None:
            summary_files = list(self.summaries_dir.glob("composite_summaries_*.json"))
            if not summary_files:
                raise FileNotFoundError("No summary files found")
            summaries_file = max(summary_files, key=lambda p: p.stat().st_mtime)
        
        print(f"📄 Using summaries: {summaries_file.name}")
        
        # Load summaries
        with open(summaries_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        summaries = data.get("summaries", [])
        print(f"✅ Loaded {len(summaries)} summaries")
        
        # Group by source
        grouped = defaultdict(list)
        for summary in summaries:
            source = summary.get("source", "unknown")
            grouped[source].append(summary)
        
        # Build newsletter
        newsletter_parts = [self._create_detailed_header()]
        
        # Add sections by source
        source_names = {
            "arxiv": "📄 Research Papers",
            "papers": "📄 Research Papers",
            "huggingface": "🤗 Hugging Face",
            "deeplearning": "📚 DeepLearning.AI",
            "anthropic": "🔬 Anthropic",
            "openai": "🚀 OpenAI",
            "google": "🔍 Google AI"
        }
        
        priority_sources = ["papers", "arxiv"]
        other_sources = [s for s in grouped.keys() if s not in priority_sources]
        
        for source in priority_sources:
            if source in grouped:
                print(f"   📝 Adding {source} section ({len(grouped[source])} items)")
                newsletter_parts.append(self._create_source_section(
                    source, grouped[source], source_names
                ))
        
        for source in sorted(other_sources):
            print(f"   📝 Adding {source} section ({len(grouped[source])} items)")
            newsletter_parts.append(self._create_source_section(
                source, grouped[source], source_names
            ))
        
        # Add footer
        newsletter_parts.append(self._create_detailed_footer(len(summaries)))
        
        # Save
        newsletter_content = "".join(newsletter_parts)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ai_weekly_digest_{timestamp}.md"
        filepath = self.newsletters_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(newsletter_content)
        
        print(f"\n✅ Detailed newsletter saved: {filepath}")
        print(f"📊 Total items: {len(summaries)}")
        
        return filepath
    
    def _create_detailed_header(self) -> str:
        """Create detailed newsletter header."""
        date_str = datetime.now().strftime("%B %d, %Y")
        return f"""# AI Industry Weekly Digest
*{date_str}*

---

## This Week's Highlights

This newsletter provides a curated overview of recent developments in artificial intelligence, covering breakthrough research, industry announcements, and practical applications shaping the future of AI.

---
"""
    
    def _create_source_section(
        self,
        source: str,
        summaries: List[Dict[str, Any]],
        source_names: Dict[str, str]
    ) -> str:
        """Create a section for a specific source."""
        source_name = source_names.get(source, source.title())
        section = f"\n## {source_name}\n\n"
        
        for summary in summaries:
            filename = summary.get("filename", "Unknown")
            summary_text = summary.get("summary", "")
            url = summary.get("url", "")
            
            # Create clean title
            title = filename.replace(".pdf", "").replace(".html", "")
            title = title.replace("_", " ").replace("-", " ").title()
            if len(title) > 80:
                title = title[:77] + "..."
            
            section += f"### {title}\n\n"
            section += f"{summary_text}\n\n"
            
            if url and url.startswith("s3://"):
                readable_url = url.replace("s3://ai-papers-and-blogs/", "")
                section += f"*Source: {readable_url}*\n\n"
            
            section += "---\n\n"
        
        return section
    
    def _create_detailed_footer(self, total_summaries: int) -> str:
        """Create detailed newsletter footer."""
        return f"""
---

## About This Newsletter

This newsletter was automatically generated from {total_summaries} recent publications, including research papers from arXiv and blog posts from leading AI organizations. Summaries focus on novel advancements, state-of-the-art techniques, and practical applications relevant to the AI industry.

*Generated on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}*
"""
    
    # ============================================================
    # STAGE 3: Executive Brief Generation
    # ============================================================
    
    def generate_executive_brief(self, detailed_newsletter_path: Path = None) -> Path:
        """
        Generate executive brief from detailed newsletter.
        
        Args:
            detailed_newsletter_path: Path to detailed newsletter (uses latest if None)
            
        Returns:
            Path to executive brief
        """
        print("\n" + "="*60)
        print("📊 STAGE 3: Executive Brief Generation")
        print("="*60)
        
        # Find latest detailed newsletter if not specified
        if detailed_newsletter_path is None:
            newsletter_files = list(self.newsletters_dir.glob("ai_weekly_digest_*.md"))
            if not newsletter_files:
                raise FileNotFoundError("No detailed newsletters found")
            detailed_newsletter_path = max(newsletter_files, key=lambda p: p.stat().st_mtime)
        
        print(f"📄 Using newsletter: {detailed_newsletter_path.name}")
        
        # Load detailed newsletter
        with open(detailed_newsletter_path, 'r', encoding='utf-8') as f:
            newsletter_content = f.read()
        
        print(f"✅ Loaded newsletter ({len(newsletter_content):,} characters)")
        
        # Generate executive summary
        print(f"\n🤖 Generating executive brief...")
        
        prompt = f"""{self.executive_brief_instructions}

Detailed Newsletter:
{newsletter_content}

Executive Summary:"""
        
        response = self.synthesis_llm.invoke(prompt)
        summary = response.content.strip()
        
        word_count = len(summary.split())
        print(f"✅ Generated brief ({word_count} words, {len(summary)} characters)")
        
        # Format as newsletter
        date_str = datetime.now().strftime("%B %d, %Y")
        formatted = f"""# AI Industry Executive Brief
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
        
        # Save
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ai_executive_brief_{timestamp}.md"
        filepath = self.newsletters_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(formatted)
        
        print(f"\n✅ Executive brief saved: {filepath}")
        
        return filepath
    
    # ============================================================
    # Complete Pipeline
    # ============================================================
    
    def generate_complete_newsletter(self) -> Dict[str, Path]:
        """
        Run the complete newsletter generation pipeline.
        
        Returns:
            Dict with paths to summaries, detailed newsletter, and executive brief
        """
        print("="*60)
        print("🚀 COMPLETE NEWSLETTER PIPELINE")
        print("="*60)
        
        # Stage 1: Generate summaries
        summaries_path = self.generate_all_summaries()
        
        # Stage 2: Generate detailed newsletter
        detailed_path = self.generate_detailed_newsletter(summaries_path)
        
        # Stage 3: Generate executive brief
        brief_path = self.generate_executive_brief(detailed_path)
        
        # Summary
        print("\n" + "="*60)
        print("🎉 PIPELINE COMPLETE!")
        print("="*60)
        print(f"\n📄 Outputs:")
        print(f"   Summaries:    {summaries_path.name}")
        print(f"   Detailed:     {detailed_path.name}")
        print(f"   Executive:    {brief_path.name}")
        
        return {
            "summaries": summaries_path,
            "detailed_newsletter": detailed_path,
            "executive_brief": brief_path
        }


# ============================================================
# Convenience function for notebook
# ============================================================

def generate_newsletters(
    summarization_instructions: Optional[str] = None,
    executive_brief_instructions: Optional[str] = None,
    summary_model: str = "gpt-4o-mini",
    synthesis_model: str = "gpt-4o"
) -> Dict[str, Path]:
    """
    Generate newsletters with custom instructions.
    
    Args:
        summarization_instructions: Custom prompt for document summarization
                                   (None = use defaults)
        executive_brief_instructions: Custom prompt for executive brief
                                     (None = use defaults)
        summary_model: Model for summarization (default: gpt-4o-mini)
        synthesis_model: Model for executive synthesis (default: gpt-4o)
    
    Returns:
        Dictionary with paths to generated files
    
    Example:
        # Use defaults
        outputs = generate_newsletters()
        
        # Custom summarization instructions
        outputs = generate_newsletters(
            summarization_instructions=\"\"\"
            Focus on practical business applications.
            Maximum 8 sentences.
            \"\"\",
            executive_brief_instructions=\"\"\"
            Create a 500-word summary focusing on
            competitive landscape changes.
            \"\"\"
        )
    """
    pipeline = CustomizableNewsletterPipeline(
        summarization_instructions=summarization_instructions,
        executive_brief_instructions=executive_brief_instructions,
        summary_model=summary_model,
        synthesis_model=synthesis_model
    )
    
    return pipeline.generate_complete_newsletter() 