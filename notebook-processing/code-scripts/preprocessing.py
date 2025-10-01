def verify_collection_exists():
    """Verify that the MongoDB collection exists and is properly configured."""
    print(f"🔍 Verifying collection '{MONGODB_COLLECTION}' exists...")
    
    try:
        from pymongo import MongoClient
        
        # Initialize MongoDB client
        client = MongoClient(MONGODB_URI)
        db = client[MONGODB_DATABASE]
        
        # Check if collection exists
        existing_collections = db.list_collection_names()
        
        if MONGODB_COLLECTION not in existing_collections:
            print(f"❌ Collection '{MONGODB_COLLECTION}' does not exist!")
            return False
        
        # Get collection info to verify configuration
        try:
            collection = db[MONGODB_COLLECTION]
            
            # Count documents (optional check)
            doc_count = collection.count_documents({})
            print(f"✅ Collection '{MONGODB_COLLECTION}' exists and is accessible")
            print(f"📄 Current document count: {doc_count}")
                
            return True
            
        except Exception as collection_error:
            print(f"⚠️ Collection exists but may have access issues: {collection_error}")
            return True  # Don't fail if we can't get detailed info
        
    except ImportError:
        print("⚠️ MongoDB client not available - collection verification skipped")
        return True
        
    except Exception as e:
        print(f"⚠️ Warning: Could not verify collection: {e}")
        return True  # Don't fail the pipeline for verification issues

def initialize_mongodb_collection():
    """Initialize MongoDB collection - create database and collection if needed, then clear existing data for fresh start."""
    print("🏗️ Initializing MongoDB collection...")
    
    try:
        from pymongo import MongoClient
        
        # Initialize client
        client = MongoClient(MONGODB_URI)
        
        # Access database (will be created automatically if it doesn't exist)
        db = client[MONGODB_DATABASE]
        print(f"✅ Connected to database '{MONGODB_DATABASE}'")
        
        # List existing collections
        existing_collections = db.list_collection_names()
        
        # Step 1: Ensure collection exists (create if needed)
        if MONGODB_COLLECTION not in existing_collections:
            print(f"📝 Creating collection '{MONGODB_COLLECTION}'...")
            
            # Create the collection (MongoDB creates it automatically on first write)
            db.create_collection(MONGODB_COLLECTION)
            print(f"✅ Created collection '{MONGODB_COLLECTION}'")
        else:
            print(f"✅ Collection '{MONGODB_COLLECTION}' already exists")
        
        # Step 2: Clear existing data
        collection = db[MONGODB_COLLECTION]
        delete_result = collection.delete_many({})
        
        deleted_count = delete_result.deleted_count
        print(f"🗑️ Cleared {deleted_count} existing documents")
            
        print(f"✅ Collection '{MONGODB_COLLECTION}' is ready for document processing")
        return True
        
    except ImportError:
        print("⚠️ MongoDB client not available - install with: pip install pymongo")
        return False
        
    except Exception as e:
        print(f"❌ Error initializing MongoDB collection: {e}")
        print("💡 Troubleshooting:")
        print("   1. Verify your MONGODB_URI connection string is correct")
        print("   2. Ensure your MongoDB cluster allows connections from your IP")
        print("   3. Check that your database user has appropriate permissions")
        print(f"   4. Verify database name '{MONGODB_DATABASE}' and collection '{MONGODB_COLLECTION}'")
        return False

def run_mongodb_preprocessing():
    """Validate MongoDB configuration and initialize collection for fresh processing."""
    print("🔧 Running MongoDB preprocessing...")
    
    try:
        # Validate required environment variables
        required_vars = [
            ("MONGODB_URI", MONGODB_URI),
            ("MONGODB_DATABASE", MONGODB_DATABASE),
            ("MONGODB_COLLECTION", MONGODB_COLLECTION)
        ]
        
        for var_name, var_value in required_vars:
            if not var_value:
                raise ValueError(f"{var_name} is required")
        
        # Basic URI validation
        if not MONGODB_URI.startswith("mongodb"):
            raise ValueError("MONGODB_URI must be a valid MongoDB connection string (mongodb:// or mongodb+srv://)")
        
        print(f"🔍 MongoDB Configuration:")
        print(f"  • Database: {MONGODB_DATABASE}")
        print(f"  • Collection: {MONGODB_COLLECTION}")
        print("✅ MongoDB configuration validation completed successfully")
        
        # Initialize collection (create if needed + clear existing data)
        if not initialize_mongodb_collection():
            raise Exception("Failed to initialize MongoDB collection")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during MongoDB preprocessing: {e}")
        return False
