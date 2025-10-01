"""
MongoDB Client for Newsletter Creation

Connects to MongoDB and retrieves processed documents from the collection.
"""

import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from datetime import datetime, timedelta

# Load environment variables
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)

class MongoDBNewsletterClient:
    """Client for retrieving documents from MongoDB for newsletter creation."""
    
    def __init__(self):
        """Initialize MongoDB client."""
        self.mongodb_uri = os.getenv("MONGODB_URI")
        self.database_name = os.getenv("MONGODB_DATABASE")
        self.collection_name = os.getenv("MONGODB_COLLECTION")
        
        if not all([self.mongodb_uri, self.database_name, self.collection_name]):
            raise ValueError("Missing required MongoDB environment variables")
        
        print(f"🔗 Connecting to MongoDB...")
        print(f"   Database: {self.database_name}")
        print(f"   Collection: {self.collection_name}")
        
        self.client = MongoClient(self.mongodb_uri)
        self.db = self.client[self.database_name]
        self.collection = self.db[self.collection_name]
        
        # Test connection
        doc_count = self.collection.count_documents({})
        print(f"✅ Connected successfully")
        print(f"   Total documents: {doc_count}")
    
    def get_all_documents(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieve all documents from the collection.
        
        Args:
            limit: Maximum number of documents to retrieve
            
        Returns:
            List of document dictionaries
        """
        query = {}
        cursor = self.collection.find(query)
        
        if limit:
            cursor = cursor.limit(limit)
        
        documents = list(cursor)
        print(f"📄 Retrieved {len(documents)} documents")
        
        return documents
    
    def get_documents_by_date(self, days_back: int = 7) -> List[Dict[str, Any]]:
        """
        Retrieve documents processed within the last N days.
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            List of document dictionaries
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        cutoff_str = cutoff_date.isoformat()
        
        query = {
            "metadata.processed_at": {"$gte": cutoff_str}
        }
        
        documents = list(self.collection.find(query))
        print(f"📅 Retrieved {len(documents)} documents from last {days_back} days")
        
        return documents
    
    def get_documents_by_source(self, source: str) -> List[Dict[str, Any]]:
        """
        Retrieve documents from a specific source.
        
        Args:
            source: Source identifier (e.g., 'arxiv', 'huggingface')
            
        Returns:
            List of document dictionaries
        """
        query = {
            "metadata.source": source
        }
        
        documents = list(self.collection.find(query))
        print(f"📚 Retrieved {len(documents)} documents from source: {source}")
        
        return documents
    
    def get_documents_by_filename(self, filename: str) -> List[Dict[str, Any]]:
        """
        Retrieve all document elements for a specific filename.
        
        Args:
            filename: The filename to filter by
            
        Returns:
            List of document elements for that file
        """
        query = {
            "metadata.filename": filename
        }
        
        documents = list(self.collection.find(query))
        print(f"📄 Retrieved {len(documents)} elements for file: {filename}")
        
        return documents
    
    def get_unique_filenames(self) -> List[str]:
        """
        Get list of unique filenames in the collection.
        
        Returns:
            List of unique filenames
        """
        filenames = self.collection.distinct("metadata.filename")
        print(f"📂 Found {len(filenames)} unique files")
        
        return filenames
    
    def get_summary_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the document collection.
        
        Returns:
            Dictionary with collection statistics
        """
        total_docs = self.collection.count_documents({})
        
        # Get unique sources
        sources = self.collection.distinct("metadata.source")
        
        # Get unique filenames
        filenames = self.collection.distinct("metadata.filename")
        
        # Get document types
        doc_types = self.collection.distinct("type")
        
        # Count by source
        source_counts = {}
        for source in sources:
            count = self.collection.count_documents({"metadata.source": source})
            source_counts[source] = count
        
        stats = {
            "total_documents": total_docs,
            "unique_files": len(filenames),
            "sources": sources,
            "source_counts": source_counts,
            "document_types": doc_types
        }
        
        print(f"\n📊 Collection Statistics:")
        print(f"   Total documents: {stats['total_documents']}")
        print(f"   Unique files: {stats['unique_files']}")
        print(f"   Sources: {', '.join(stats['sources'])}")
        print(f"   Document types: {', '.join(stats['document_types'])}")
        print(f"\n   Documents by source:")
        for source, count in stats['source_counts'].items():
            print(f"      {source}: {count}")
        
        return stats
    
    def close(self):
        """Close MongoDB connection."""
        self.client.close()
        print("🔌 MongoDB connection closed")


def test_connection():
    """Test MongoDB connection and retrieve sample data."""
    print("="*60)
    print("MongoDB Client Test")
    print("="*60)
    
    try:
        client = MongoDBNewsletterClient()
        
        # Get statistics
        stats = client.get_summary_statistics()
        
        # Get sample document
        print(f"\n📄 Sample Document:")
        sample = client.get_all_documents(limit=1)
        if sample:
            doc = sample[0]
            print(f"   Type: {doc.get('type', 'N/A')}")
            print(f"   Filename: {doc.get('metadata', {}).get('filename', 'N/A')}")
            print(f"   Text length: {len(doc.get('text', ''))} chars")
            print(f"   Text preview: {doc.get('text', '')[:100]}...")
        
        client.close()
        
        print("\n✅ MongoDB connection test successful!")
        return True
        
    except Exception as e:
        print(f"\n❌ MongoDB connection test failed: {e}")
        return False


if __name__ == "__main__":
    test_connection() 