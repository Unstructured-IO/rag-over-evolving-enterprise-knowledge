#!/usr/bin/env python3
"""
Composite Element Summarizer Prototype

Retrieves CompositeElement documents from MongoDB, groups by filename,
sorts by page_number, concatenates text sequentially, and generates summaries.

This prototype assumes:
- Element type is always CompositeElement
- Max character count per chunk is 6000
- Documents should be concatenated by page_number order before summarization
"""

import os
import json
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv

from pymongo import MongoClient
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

# Load environment variables
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)

# Output directory
SUMMARIES_DIR = Path(__file__).parent / "publication-summaries"
SUMMARIES_DIR.mkdir(exist_ok=True)


class CompositeElementSummarizer:
    """Summarizes documents by retrieving CompositeElements, grouping by file, and concatenating by page order."""
    
    def __init__(self, model_name: str = "gpt-4o-mini"):
        """
        Initialize the summarizer.
        
        Args:
            model_name: OpenAI model to use for summarization
        """
        self.model_name = model_name
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0.3,
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # MongoDB connection
        self.mongodb_uri = os.getenv("MONGODB_URI")
        self.database_name = os.getenv("MONGODB_DATABASE")
        self.collection_name = os.getenv("MONGODB_COLLECTION")
        
        print(f"✅ Summarizer initialized with model: {model_name}")
    
    def connect_to_mongodb(self) -> MongoClient:
        """Connect to MongoDB and return collection."""
        print(f"🔗 Connecting to MongoDB...")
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
    
    def retrieve_composite_elements(self, collection) -> List[Dict[str, Any]]:
        """
        Retrieve all CompositeElement documents from MongoDB.
        
        Args:
            collection: MongoDB collection
            
        Returns:
            List of CompositeElement documents
        """
        print(f"\n📥 Retrieving CompositeElement documents...")
        
        query = {"type": "CompositeElement"}
        documents = list(collection.find(query))
        
        print(f"✅ Retrieved {len(documents)} CompositeElement documents")
        
        return documents
    
    def group_by_filename(self, documents: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Group documents by metadata.filename.
        
        Args:
            documents: List of CompositeElement documents
            
        Returns:
            Dictionary mapping filename to list of documents
        """
        print(f"\n📂 Grouping documents by filename...")
        
        grouped = defaultdict(list)
        
        for doc in documents:
            filename = doc.get("metadata", {}).get("filename")
            if filename:
                grouped[filename].append(doc)
        
        print(f"✅ Grouped into {len(grouped)} unique files")
        
        return dict(grouped)
    
    def sort_and_concatenate_by_page(self, documents: List[Dict[str, Any]]) -> str:
        """
        Sort documents by page_number and concatenate their text.
        
        Args:
            documents: List of documents for a single file
            
        Returns:
            Concatenated text string
        """
        # Sort by page_number (default to 0 if missing)
        sorted_docs = sorted(
            documents,
            key=lambda x: x.get("metadata", {}).get("page_number", 0)
        )
        
        # Concatenate text from all documents
        full_text = "\n\n".join([
            doc.get("text", "")
            for doc in sorted_docs
            if doc.get("text", "").strip()
        ])
        
        return full_text
    
    def create_summary_prompt(self) -> PromptTemplate:
        """Create the prompt template for summarization."""
        template = """You are an expert at summarizing AI research papers and industry developments.

Please write a concise, informative summary of the following content, focusing specifically on:
- Novel advancements or breakthroughs in AI/ML
- State-of-the-art techniques or methodologies
- Performance improvements or benchmark results
- Practical applications and industry impact
- Significance to the AI research community

Keep the summary focused and relevant to AI industry professionals. Maximum 12 sentences.

Content:
{text}

Summary:"""
        
        return PromptTemplate(template=template, input_variables=["text"])
    
    def summarize_document(self, text: str, filename: str) -> str:
        """
        Summarize a document's concatenated text.
        
        Args:
            text: Full concatenated text from all pages
            filename: Filename for logging
            
        Returns:
            Summary string
        """
        if not text or len(text.strip()) == 0:
            print(f"   ⚠️  Empty document, skipping: {filename}")
            return ""
        
        text_length = len(text)
        print(f"   📝 Summarizing: {filename} ({text_length:,} chars)")
        
        try:
            # Truncate if too long (safety measure)
            max_input_chars = 100000  # ~25k tokens
            if text_length > max_input_chars:
                print(f"   ⚠️  Text too long ({text_length:,} chars), truncating to {max_input_chars:,} chars")
                text = text[:max_input_chars]
            
            prompt = self.create_summary_prompt()
            formatted_prompt = prompt.format(text=text)
            
            response = self.llm.invoke(formatted_prompt)
            summary = response.content.strip()
            
            print(f"   ✅ Summary created ({len(summary)} chars)")
            return summary
            
        except Exception as e:
            print(f"   ❌ Error summarizing {filename}: {e}")
            return ""
    
    def process_all_files(self) -> List[Dict[str, Any]]:
        """
        Main processing function: retrieve, group, concatenate, and summarize.
        
        Returns:
            List of summary records
        """
        print("\n" + "="*60)
        print("📚 Processing CompositeElement Documents")
        print("="*60)
        
        # Connect to MongoDB
        collection = self.connect_to_mongodb()
        
        # Retrieve all CompositeElement documents
        documents = self.retrieve_composite_elements(collection)
        
        if not documents:
            print("⚠️  No CompositeElement documents found")
            return []
        
        # Group by filename
        grouped_files = self.group_by_filename(documents)
        
        # Process each file
        summaries = []
        
        for i, (filename, file_docs) in enumerate(grouped_files.items(), 1):
            print(f"\n[{i}/{len(grouped_files)}] Processing: {filename}")
            print(f"   📄 {len(file_docs)} CompositeElement documents")
            
            # Sort by page_number and concatenate
            full_text = self.sort_and_concatenate_by_page(file_docs)
            
            # Create summary
            summary = self.summarize_document(full_text, filename)
            
            if not summary:
                continue
            
            # Get metadata from first document
            first_doc = file_docs[0]
            metadata = first_doc.get("metadata", {})
            
            # Create summary record
            summary_record = {
                "filename": filename,
                "source": metadata.get("data_source", {}).get("url", "").split("/")[-2] if "/" in metadata.get("data_source", {}).get("url", "") else "unknown",
                "url": metadata.get("data_source", {}).get("url", ""),
                "filetype": metadata.get("filetype", ""),
                "summary": summary,
                "original_length": len(full_text),
                "summary_length": len(summary),
                "composite_element_count": len(file_docs),
                "page_count": len(set(doc.get("metadata", {}).get("page_number", 0) for doc in file_docs)),
                "created_at": datetime.now().isoformat(),
                "metadata": metadata
            }
            
            summaries.append(summary_record)
        
        print(f"\n✅ Created {len(summaries)} summaries")
        return summaries
    
    def save_summaries(self, summaries: List[Dict[str, Any]], output_file: str = None) -> Path:
        """
        Save summaries to a JSON file.
        
        Args:
            summaries: List of summary records
            output_file: Optional custom filename
            
        Returns:
            Path to saved file
        """
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"composite_summaries_{timestamp}.json"
        
        output_path = SUMMARIES_DIR / output_file
        
        # Create output structure
        output_data = {
            "created_at": datetime.now().isoformat(),
            "total_summaries": len(summaries),
            "method": "composite_element_concatenation",
            "summaries": summaries
        }
        
        # Save to file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Summaries saved to: {output_path}")
        print(f"   Total summaries: {len(summaries)}")
        
        return output_path


def main():
    """Main execution function."""
    print("="*60)
    print("🤖 CompositeElement Summarization Pipeline")
    print("="*60)
    print("\nApproach:")
    print("1. Retrieve all CompositeElement documents from MongoDB")
    print("2. Group by metadata.filename")
    print("3. Sort by metadata.page_number within each file")
    print("4. Concatenate text sequentially")
    print("5. Generate summary for entire document")
    
    try:
        # Initialize summarizer
        summarizer = CompositeElementSummarizer()
        
        # Process all files
        summaries = summarizer.process_all_files()
        
        if not summaries:
            print("\n⚠️  No summaries generated")
            return False
        
        # Save summaries
        output_path = summarizer.save_summaries(summaries)
        
        # Print summary
        print("\n" + "="*60)
        print("📊 Summarization Complete")
        print("="*60)
        print(f"✅ Total summaries created: {len(summaries)}")
        print(f"📁 Output file: {output_path}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error in summarization pipeline: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1) 