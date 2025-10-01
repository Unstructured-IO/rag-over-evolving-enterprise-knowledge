"""
Document Summarizer for Newsletter Creation

Uses LangChain to create concise summaries of documents from MongoDB.
Handles both short and long documents with intelligent chunking.
"""

import os
import json
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.prompts import PromptTemplate
from langchain.chains.summarize import load_summarize_chain

from mongodb_client import MongoDBNewsletterClient

# Load environment variables
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)

# Output directory
SUMMARIES_DIR = Path(__file__).parent / "publication-summaries"
SUMMARIES_DIR.mkdir(exist_ok=True)


class DocumentSummarizer:
    """Summarizes documents using LangChain and OpenAI."""
    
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
        
        # Text splitter for large documents
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=4000,
            chunk_overlap=200,
            length_function=len
        )
        
        print(f"✅ Summarizer initialized with model: {model_name}")
    
    def _create_summary_prompt(self) -> PromptTemplate:
        """Create the prompt template for summarization."""
        template = """You are an expert at summarizing technical documents and research papers.

Please write a concise, informative summary of the following content.
Focus on the key insights, main findings, and practical implications.
Keep the summary to 2-3 sentences that capture the essence of the content.

Content:
{text}

Summary:"""
        
        return PromptTemplate(template=template, input_variables=["text"])
    
    def _create_combine_prompt(self) -> PromptTemplate:
        """Create the prompt for combining multiple summaries."""
        template = """You are combining multiple summaries of different sections from the same document.

Please create a unified, coherent summary that captures the main points from all sections.
The final summary should be 2-3 sentences that provide a complete overview.

Section summaries:
{text}

Combined summary:"""
        
        return PromptTemplate(template=template, input_variables=["text"])
    
    def summarize_short_document(self, text: str) -> str:
        """
        Summarize a short document (under 4000 characters).
        
        Args:
            text: Document text to summarize
            
        Returns:
            Summary string
        """
        prompt = self._create_summary_prompt()
        formatted_prompt = prompt.format(text=text)
        
        response = self.llm.invoke(formatted_prompt)
        summary = response.content.strip()
        
        return summary
    
    def summarize_long_document(self, text: str) -> str:
        """
        Summarize a long document by chunking and combining summaries.
        
        Args:
            text: Document text to summarize
            
        Returns:
            Summary string
        """
        # Split text into chunks
        chunks = self.text_splitter.split_text(text)
        
        print(f"   📄 Document split into {len(chunks)} chunks")
        
        # Create chain for summarization
        map_prompt = self._create_summary_prompt()
        combine_prompt = self._create_combine_prompt()
        
        # Use map-reduce summarization
        chain = load_summarize_chain(
            llm=self.llm,
            chain_type="map_reduce",
            map_prompt=map_prompt,
            combine_prompt=combine_prompt,
            verbose=False
        )
        
        # Create documents for chain
        from langchain.docstore.document import Document
        docs = [Document(page_content=chunk) for chunk in chunks]
        
        # Run summarization
        result = chain.invoke({"input_documents": docs})
        summary = result["output_text"].strip()
        
        return summary
    
    def summarize_document(self, text: str, filename: str) -> str:
        """
        Summarize a document, choosing the appropriate method based on length.
        
        Args:
            text: Document text to summarize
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
            if text_length < 4000:
                summary = self.summarize_short_document(text)
            else:
                summary = self.summarize_long_document(text)
            
            print(f"   ✅ Summary created ({len(summary)} chars)")
            return summary
            
        except Exception as e:
            print(f"   ❌ Error summarizing {filename}: {e}")
            return ""
    
    def summarize_file(self, documents: List[Dict[str, Any]], filename: str) -> Dict[str, Any]:
        """
        Summarize all elements from a single file.
        
        Args:
            documents: List of document elements from the same file
            filename: The filename
            
        Returns:
            Dictionary with file summary and metadata
        """
        # Combine all text from the file
        all_text = "\n\n".join([
            doc.get("text", "")
            for doc in documents
            if doc.get("text", "").strip()
        ])
        
        if not all_text:
            print(f"   ⚠️  No text content found for: {filename}")
            return None
        
        # Create summary
        summary = self.summarize_document(all_text, filename)
        
        if not summary:
            return None
        
        # Get metadata from first document
        first_doc = documents[0]
        metadata = first_doc.get("metadata", {})
        
        # Create summary record
        summary_record = {
            "filename": filename,
            "source": metadata.get("source", "unknown"),
            "url": metadata.get("url", ""),
            "date_published": metadata.get("date_published", ""),
            "summary": summary,
            "original_length": len(all_text),
            "summary_length": len(summary),
            "element_count": len(documents),
            "created_at": datetime.now().isoformat(),
            "metadata": metadata
        }
        
        return summary_record
    
    def process_all_documents(self, mongodb_client: MongoDBNewsletterClient) -> List[Dict[str, Any]]:
        """
        Process all documents from MongoDB and create summaries.
        
        Args:
            mongodb_client: MongoDB client instance
            
        Returns:
            List of summary records
        """
        print("\n" + "="*60)
        print("📚 Processing Documents for Summarization")
        print("="*60)
        
        # Get all unique filenames
        filenames = mongodb_client.get_unique_filenames()
        print(f"\n📂 Found {len(filenames)} files to process")
        
        summaries = []
        
        for i, filename in enumerate(filenames, 1):
            print(f"\n[{i}/{len(filenames)}] Processing: {filename}")
            
            # Get all elements for this file
            documents = mongodb_client.get_documents_by_filename(filename)
            
            # Create summary
            summary_record = self.summarize_file(documents, filename)
            
            if summary_record:
                summaries.append(summary_record)
            
            # Rate limiting
            if i < len(filenames):
                time.sleep(1)
        
        print(f"\n✅ Created {len(summaries)} summaries")
        return summaries
    
    def save_summaries(self, summaries: List[Dict[str, Any]], output_file: Optional[str] = None) -> Path:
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
            output_file = f"summaries_{timestamp}.json"
        
        output_path = SUMMARIES_DIR / output_file
        
        # Create output structure
        output_data = {
            "created_at": datetime.now().isoformat(),
            "total_summaries": len(summaries),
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
    print("🤖 Document Summarization Pipeline")
    print("="*60)
    
    try:
        # Initialize MongoDB client
        print("\n1️⃣ Connecting to MongoDB...")
        mongodb_client = MongoDBNewsletterClient()
        
        # Get statistics
        mongodb_client.get_summary_statistics()
        
        # Initialize summarizer
        print("\n2️⃣ Initializing summarizer...")
        summarizer = DocumentSummarizer()
        
        # Process documents
        print("\n3️⃣ Processing documents...")
        summaries = summarizer.process_all_documents(mongodb_client)
        
        # Save summaries
        print("\n4️⃣ Saving summaries...")
        output_path = summarizer.save_summaries(summaries)
        
        # Print summary
        print("\n" + "="*60)
        print("📊 Summarization Complete")
        print("="*60)
        print(f"✅ Total summaries created: {len(summaries)}")
        print(f"📁 Output file: {output_path}")
        
        # Close connection
        mongodb_client.close()
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error in summarization pipeline: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1) 