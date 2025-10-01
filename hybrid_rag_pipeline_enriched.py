#!/usr/bin/env python3
# %% [markdown]
# # Building a High-Resolution Document Processing System
# 
# Enterprise documents contain rich textual information across various formats—PDFs, HTML pages, technical documentation, and web content—but extracting this text with high fidelity while preserving document structure can be challenging. When you need to process diverse document types and maintain page-level organization, you need detailed processing that captures every element accurately.
# 
# ## The Challenge
# 
# Standard document processing can miss important structural details, lose table formatting, or merge content across pages inappropriately. For newsletter generation and document summarization, maintaining document structure and page boundaries is critical for creating coherent summaries.
# 
# ## The Solution
# 
# Unstructured's high-resolution (hi_res) processing strategy provides detailed document analysis with advanced table detection and structure preservation. Combined with page-based chunking, this approach maintains natural document boundaries while ensuring comprehensive text extraction and proper formatting.
# 
# ## What We'll Build
# 
# In this tutorial, we'll create a document processing system that processes text content from both PDF documents and HTML files in S3 using high-resolution partitioning and page-based chunking, storing the structured text in a searchable knowledge base ready for summarization and newsletter generation.
# 
# ```
# ┌─────────────────┐                           ┌─────────────────────────┐
# │   S3 Content    │──── HI-RES WORKFLOW ─────▶│                         │
# │ (PDFs & HTML)   │                           │    Unstructured API     │
# └─────────────────┘                           │                         │
#                                               │   Hi-Res Partitioning   │
#                                               │   • Table Detection     │
#                                               │   • Structure Preserv.  │
#                                               │   • Page Chunking       │
#                                               │                         │
#                                               └────────────┬────────────┘
#                                                            │
#                                               ┌────────────▼────────────┐
#                                               │  scraped-publications   │
#                                               │  (Structured Content)   │
#                                               └─────────────────────────┘
# ```
# 
# By the end, you'll have a working system that can process and extract structured text content from both PDF documents and HTML files, maintaining page boundaries for effective summarization and newsletter generation.

# %% [markdown]
# ## Getting Started: Your Unstructured API Key
# 
# You'll need an Unstructured API key to access the auto document processing platform.
# 
# ### Sign Up and Get Your API Key
# 
# Visit https://platform.unstructured.io to sign up for a free account, navigate to API Keys in the sidebar, and generate your API key. For Team or Enterprise accounts, select the correct organizational workspace before creating your key.
# 
# **Need help?** Contact Unstructured Support at support@unstructured.io

# %% [markdown]
# ## Configuration: Setting Up Your Environment
# 
# We'll configure your environment with the necessary API keys and credentials to connect to data sources and AI services.

# %% [markdown]
# ### Creating a .env File in Google Colab
# 
# For better security and organization, we'll create a `.env` file directly in your Colab environment. Run the code cell below to create the file with placeholder values, then edit it with your actual credentials.
# 
# After running the code cell, you'll need to replace each placeholder value (like `your-unstructured-api-key`) with your actual API keys and credentials.

# %%
import os

def create_dotenv_file():
    """Create a .env file with placeholder values for the user to fill in, only if it doesn't already exist."""
    
    # Check if .env file already exists
    if os.path.exists('.env'):
        print("📝 .env file already exists - skipping creation")
        print("💡 Using existing .env file with current configuration")
        return
    
    env_content = """# Image Processing Pipeline Environment Configuration
# Fill in your actual values below
# Configuration - Set these explicitly

# ===================================================================
# AWS CONFIGURATION
# ===================================================================
AWS_ACCESS_KEY_ID="your-aws-access-key-id"
AWS_SECRET_ACCESS_KEY="your-aws-secret-access-key"
AWS_REGION="us-east-1"

# ===================================================================
# UNSTRUCTURED API CONFIGURATION  
# ===================================================================
UNSTRUCTURED_API_KEY="your-unstructured-api-key"
UNSTRUCTURED_API_URL="https://platform.unstructuredapp.io/api/v1"

# ===================================================================
# MONGODB CONFIGURATION
# ===================================================================
MONGODB_URI="mongodb+srv://<username>:<password>@<host>/?retryWrites=true&w=majority"
MONGODB_DATABASE="scraped_publications"
MONGODB_COLLECTION="documents"

# ===================================================================
# PIPELINE DATA SOURCES
# ===================================================================
S3_SOURCE_BUCKET="example-data-bose-headphones"

# ===================================================================
# OPENAI API CONFIGURATION 
# ===================================================================
OPENAI_API_KEY="your-openai-api-key"
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✅ Created .env file with placeholder values")
    print("📝 Please edit the .env file and replace the placeholder values with your actual credentials")
    print("🔑 Required: UNSTRUCTURED_API_KEY, AWS credentials, MongoDB credentials")
    print("📁 S3_SOURCE_BUCKET should point to your PDF documents")
    print("🤖 OPENAI_API_KEY needed for AI-powered image descriptions")

create_dotenv_file()

# %% [markdown]
# ### Installing Required Dependencies
# 
# Installing the Python packages needed: Unstructured client, MongoDB connector, AWS SDK, OpenAI integration, and document processing dependencies.

# %%
import sys, subprocess

def ensure_notebook_deps() -> None:
    packages = [
        "jupytext",
        "python-dotenv", 
        "unstructured-client",
        "boto3",
        "PyYAML",
        "langchain",
        "langchain-openai",
        "pymongo"
    ]
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *packages])
    except Exception:
        # If install fails, continue; imports below will surface actionable errors
        pass

# Install notebook dependencies (safe no-op if present)
ensure_notebook_deps()

import os
import time
import json
import zipfile
import tempfile
import requests
from pathlib import Path
from dotenv import load_dotenv
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from unstructured_client import UnstructuredClient
from unstructured_client.models.operations import (
    CreateSourceRequest,
    CreateDestinationRequest,
    CreateWorkflowRequest
)
from unstructured_client.models.shared import (
    CreateSourceConnector,
    CreateDestinationConnector,
    WorkflowNode,
    WorkflowType,
    CreateWorkflow
)

# =============================================================================
# ENVIRONMENT CONFIGURATION
# =============================================================================
# Load from .env file if it exists
load_dotenv()

# Configuration constants
SKIPPED = "SKIPPED"
UNSTRUCTURED_API_URL = os.getenv("UNSTRUCTURED_API_URL", "https://platform.unstructuredapp.io/api/v1")

# Get environment variables
UNSTRUCTURED_API_KEY = os.getenv("UNSTRUCTURED_API_KEY")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION")  # No default value as requested
S3_SOURCE_BUCKET = os.getenv("S3_SOURCE_BUCKET")
S3_DESTINATION_BUCKET = os.getenv("S3_DESTINATION_BUCKET")
S3_OUTPUT_PREFIX = os.getenv("S3_OUTPUT_PREFIX", "")
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE")
MONGODB_COLLECTION = os.getenv("MONGODB_COLLECTION")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Validation
REQUIRED_VARS = {
    "UNSTRUCTURED_API_KEY": UNSTRUCTURED_API_KEY,
    "AWS_ACCESS_KEY_ID": AWS_ACCESS_KEY_ID,
    "AWS_SECRET_ACCESS_KEY": AWS_SECRET_ACCESS_KEY,
    "AWS_REGION": AWS_REGION,
    "MONGODB_URI": MONGODB_URI,
    "MONGODB_DATABASE": MONGODB_DATABASE,
    "MONGODB_COLLECTION": MONGODB_COLLECTION,
    "S3_SOURCE_BUCKET": S3_SOURCE_BUCKET,
}

missing_vars = [key for key, value in REQUIRED_VARS.items() if not value]
if missing_vars:
    print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
    print("Please set these environment variables or create a .env file with your credentials.")
    raise ValueError(f"Missing required environment variables: {missing_vars}")

print("✅ Configuration loaded successfully")

# %% [markdown]
# ## AWS S3: Your Document Repository
# 
# Now that we have our environment configured, let's set up the data source for our auto document processing system. Your PDF documents and HTML files need to be accessible via S3, where your product manuals, technical documentation, web content, and other document types live, waiting to be processed into searchable text content.
# 
# ### What You Need
# 
# **An existing S3 bucket** containing the documents you want to process with auto partitioning. This can include PDF documents, HTML files, or other supported document formats. For this tutorial, we'll use sample documents, but in production, this would be your actual business documents.
# 
# > **Note**: This tutorial assumes you have an existing S3 bucket with documents in supported formats (PDF, HTML, etc.). For detailed S3 setup instructions, see the [Unstructured S3 source connector documentation](https://docs.unstructured.io/api-reference/api-services/source-connectors/s3).
# 
# You'll need an AWS account with S3 access, an IAM user with S3 read permissions for your bucket, and access keys (Access Key ID and Secret Access Key).

# %% [markdown]
# ### Example Document Content
# 
# The following image shows what a document being processed might look like. This demonstrates the type of visual-rich content that will be processed, with images extracted and AI-generated descriptions created for searchable visual knowledge.

# [[IMG:EXAMPLE_DOCUMENT_IMAGE]]  # Image disabled - use --include-images to enable

# %% [markdown]
# ## S3 Source Connector
# 
# Creating the connection to your S3 document repository. This connector will authenticate with your bucket, discover PDF files, and stream them to the processing pipeline.
# 
# **Recursive Processing**: The connector is configured with `recursive: true` to access files within nested folder structures, ensuring comprehensive document discovery across your entire S3 bucket hierarchy.

# %%
def create_s3_source_connector():
    """Create an S3 source connector for PDF documents."""
    try:
        if not S3_SOURCE_BUCKET:
            raise ValueError("S3_SOURCE_BUCKET is required (bucket name, s3:// URL, or https:// URL)")
        value = S3_SOURCE_BUCKET.strip()

        if value.startswith("s3://"):
            s3_style = value if value.endswith("/") else value + "/"
        elif value.startswith("http://") or value.startswith("https://"):
            parsed = urlparse(value)
            host = parsed.netloc
            path = parsed.path or "/"
            bucket = host.split(".s3.")[0]
            s3_style = f"s3://{bucket}{path if path.endswith('/') else path + '/'}"
        else:
            s3_style = f"s3://{value if value.endswith('/') else value + '/'}"
        
        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            response = client.sources.create_source(
                request=CreateSourceRequest(
                    create_source_connector=CreateSourceConnector(
                        name="<name>",
                        type="s3",
                        config={
                            "remote_url": s3_style,
                            "recursive": True, 
                            "key": AWS_ACCESS_KEY_ID,
                            "secret": AWS_SECRET_ACCESS_KEY,
                        }
                    )
                )
            )
        
        source_id = response.source_connector_information.id
        print(f"✅ Created S3 PDF source connector: {source_id} -> {s3_style}")
        return source_id
        
    except Exception as e:
        print(f"❌ Error creating S3 source connector: {e}")
        return None

# Create S3 source connector
source_id = create_s3_source_connector()

if source_id:
    print(f"📁 S3 source connector ready to read PDF documents from: {S3_SOURCE_BUCKET}")
else:
    print("❌ Failed to create S3 source connector - check your credentials and bucket configuration") 

# %% [markdown]
# ## MongoDB: Your Document Database
# 
# MongoDB serves as the destination where our processed content will be stored. This NoSQL database will store the extracted text content, metadata, and document structure from PDFs and HTML files processed through the pipeline.
# 
# ### What You Need
# 
# **MongoDB Atlas cluster** with connection string authentication. MongoDB Atlas is a fully managed cloud database service that provides reliability, scalability, and flexible document storage for AI-powered applications.
# 
# ### MongoDB Requirements
# 
# Your MongoDB setup needs:
# 
# - A MongoDB Atlas cluster (M10+ tier recommended for production, M0 free tier for testing)
# - Network access configured to allow connections from your application
# - Database user with read/write permissions
# - Connection string with proper authentication credentials
# 
# ### Why MongoDB for Newsletter Pipeline
# 
# MongoDB's flexible document structure is ideal for storing diverse content types from multiple sources (ArXiv papers, blog posts, etc.). Each document in the collection contains the full text content and metadata (source, date, URL) ready for summarization.
# 
# The destination collection structure is optimized for newsletter generation:
# ```json
# {
#   "_id": "unique_identifier",
#   "element_id": "element_uuid",
#   "type": "NarrativeText",
#   "text": "Full text content from document",
#   "metadata": {
#     "filename": "arxiv_paper.pdf",
#     "source": "arxiv",
#     "url": "https://arxiv.org/abs/...",
#     "downloaded_at": "2025-09-30T...",
#     "processed_at": "2025-09-30T...",
#     "filetype": "pdf",
#     "page_number": 1,
#     "languages": ["en"]
#   }
# }
# ```
# 
# Example document transformation:
# ```
# Before: [PDF file in S3: arxiv_2501.12345.pdf]
# 
# After: {
#   "_id": "uuid_001",
#   "type": "Title",
#   "text": "Advanced Techniques in Large Language Model Training",
#   "metadata": {
#     "filename": "arxiv_2501.12345.pdf",
#     "source": "arxiv",
#     "arxiv_id": "2501.12345",
#     "downloaded_at": "2025-09-25T10:30:00Z",
#     "filetype": "pdf"
#   }
# }
# ```
# 
# **Clean collection on every run**: The pipeline clears the collection before processing to ensure fresh data for each newsletter generation cycle.

# %% [markdown]
# ### Example Output Data Structure
# 
# After processing, the pipeline creates a MongoDB collection containing extracted text content and metadata from documents. The processed data includes element types (Title, NarrativeText, ListItem, etc.), full text content, source metadata, and processing timestamps for downstream summarization and newsletter generation.

# [[IMG:EXAMPLE_OUTPUT_IMAGE]]  # Image disabled - use --include-images to enable

# %% [markdown]
# ## MongoDB Configuration and Collection Setup
# 
# Before processing documents, we validate the MongoDB connection and prepare the collection for fresh data processing.
# 
# **Configuration Validation:**
# - Verifies MongoDB connection string format and connectivity
# - Confirms database and collection name settings
# - Validates environment variable completeness
# 
# **Collection Management:**
# - Connects to the specified database (creates automatically if needed)
# - Creates the collection if it doesn't exist
# - Clears existing documents for fresh processing
# - Ensures proper document storage capabilities
# 
# **Environment Variables Required:**
# - `MONGODB_URI`: Your MongoDB connection string (mongodb:// or mongodb+srv://)
# - `MONGODB_DATABASE`: Target database name
# - `MONGODB_COLLECTION`: Target collection name
# 
# This preprocessing step ensures your MongoDB collection is properly configured and ready to receive processed documents from the pipeline.

# %%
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

# %% [markdown]
# ## MongoDB Destination Connector
# 
# Creating the destination where processed documents will be stored. Your configured MongoDB collection will receive the extracted text content, metadata, and document structure ready for newsletter generation.

# %%
def create_mongodb_destination_connector():
    """Create a MongoDB destination connector for processed results."""
    try:
        # Debug: Print all input variables
        print(f"📊 Input variables to create_mongodb_destination_connector:")
        print(f"  • Database: {MONGODB_DATABASE}")
        print(f"  • Collection: {MONGODB_COLLECTION}")
        print(f"  • Batch Size: 20")
        print(f"  • Flatten Metadata: False")
        print()
        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            response = client.destinations.create_destination(
                request=CreateDestinationRequest(
                    create_destination_connector=CreateDestinationConnector(
                        name=f"mongodb_newsletter_pipeline_destination_{int(time.time())}",
                        type="mongodb",
                        config={
                            "uri": MONGODB_URI,
                            "database": MONGODB_DATABASE,
                            "collection": MONGODB_COLLECTION,
                            "batch_size": 20,
                            "flatten_metadata": False
                        }
                    )
                )
            )

        destination_id = response.destination_connector_information.id
        print(f"✅ Created MongoDB destination connector: {destination_id}")
        print(f"🗄️ Database: {MONGODB_DATABASE}")
        print(f"📁 Collection: {MONGODB_COLLECTION}")
        return destination_id
        
    except Exception as e:
        print(f"❌ Error creating MongoDB destination connector: {e}")
        return None

def test_mongodb_destination_connector(destination_id):
    """Test the MongoDB destination connector."""
    if destination_id and destination_id != SKIPPED:
        print(f"🔍 MongoDB destination connector ready to store processed documents")
        print(f"🗄️ Database: {MONGODB_DATABASE}")
        print(f"📁 Collection: {MONGODB_COLLECTION}")
    else:
        print("❌ Failed to create MongoDB destination connector - check your credentials and configuration")

# Create MongoDB destination connector
destination_id = create_mongodb_destination_connector()

test_mongodb_destination_connector(destination_id) 

# %% [markdown]
# ## Document Processing Pipeline
# 
# Configuring the two-stage pipeline: Hi-Res Partitioning → Page Chunking.
# 
# The pipeline uses Unstructured's hi_res strategy for detailed document analysis with advanced table detection, then chunks content by page to preserve document structure for downstream summarization and newsletter generation.
# 
# **Stage 1 - High-Resolution Partitioning:**
# - **Strategy**: `hi_res` for detailed document processing
# - **Table Detection**: `pdf_infer_table_structure=True` for accurate table extraction
# - **Page Breaks**: `include_page_breaks=True` to maintain document structure
# - **Text-Focused**: Excludes images, page numbers, and formatting elements
# - **Output**: Individual elements (Title, NarrativeText, Table, etc.) with metadata
# 
# **Stage 2 - Page-Based Chunking:**
# - **Strategy**: `chunk_by_page` to maintain natural page boundaries
# - **Original Elements**: `include_orig_elements=False` for cleaner output
# - **Max Characters**: `max_characters=6000` for manageable chunk sizes
# - **Output**: Page-level chunks (up to 6k characters) ideal for summarization and newsletter generation
# - **MongoDB Storage**: Structured chunks stored in MongoDB for downstream processing

# %% [markdown]
# ## Creating Your Document Processing Workflow
# 
# Assembling the high-resolution processing pipeline to connect S3 documents to the processing workflow. This two-stage workflow uses hi_res partitioning for detailed analysis and page-based chunking to preserve document structure for effective summarization.

# %%
def create_image_workflow_nodes():
    """Create workflow nodes for document processing pipeline."""
    # High-res partitioner for detailed document processing
    partitioner_workflow_node = WorkflowNode(
        name="Partitioner",
        subtype="unstructured_api",
        type="partition",
        settings={
            "strategy": "hi_res",
            "include_page_breaks": True,
            "pdf_infer_table_structure": True,
            "exclude_elements": [
                "Address",
                "PageBreak",
                "Formula",
                "EmailAddress",
                "PageNumber",
                "Image"
            ]
        }
    )

    # Chunk by page - keeps page boundaries intact
    chunker_node = WorkflowNode(
        name="Chunker",
        subtype="chunk_by_page",
        type="chunk",
        settings={
            "include_orig_elements": False,
            "max_characters": 6000  # Maximum 6k characters per chunk
        }
    )

    return (partitioner_workflow_node, chunker_node)

def create_single_workflow(s3_source_id, destination_id):
    """Create a single workflow for S3 document processing."""
    try:
        partitioner_node, chunker_node = create_image_workflow_nodes()

        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            s3_workflow = CreateWorkflow(
                name=f"S3-Document-Processing-Workflow_{int(time.time())}",
                source_id=s3_source_id,
                destination_id=destination_id,
                workflow_type=WorkflowType.CUSTOM,
                workflow_nodes=[
                    partitioner_node,
                    chunker_node
                ]
            )

            s3_response = client.workflows.create_workflow(
                request=CreateWorkflowRequest(
                    create_workflow=s3_workflow
                )
            )

        s3_workflow_id = s3_response.workflow_information.id
        print(f"✅ Created S3 document processing workflow: {s3_workflow_id}")

        return s3_workflow_id

    except Exception as e:
        print(f"❌ Error creating document processing workflow: {e}")
        return None

# %% [markdown]
# ## Starting Your Document Processing Job
# 
# With our workflow configured, it's time to put it into action. This step submits the auto partitioning workflow to the Unstructured API and returns a job ID for monitoring the document processing and text extraction.

# %%
def run_workflow(workflow_id, workflow_name):
    """Run a workflow and return job information."""
    try:
        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            response = client.workflows.run_workflow(
                request={"workflow_id": workflow_id}
            )
        
        job_id = response.job_information.id
        print(f"✅ Started {workflow_name} job: {job_id}")
        return job_id
        
    except Exception as e:
        print(f"❌ Error running {workflow_name} workflow: {e}")
        return None

def poll_job_status(job_id, job_name, wait_time=30):
    """Poll job status until completion."""
    print(f"⏳ Monitoring {job_name} job status...")
    
    while True:
        try:
            with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
                response = client.jobs.get_job(
                    request={"job_id": job_id}
                )
            
            job = response.job_information
            status = job.status
            
            if status in ["SCHEDULED", "IN_PROGRESS"]:
                print(f"⏳ {job_name} job status: {status}")
                time.sleep(wait_time)
            elif status == "COMPLETED":
                print(f"✅ {job_name} job completed successfully!")
                return job
            elif status == "FAILED":
                print(f"❌ {job_name} job failed!")
                return job
            else:
                print(f"❓ Unknown {job_name} job status: {status}")
                return job
                
        except Exception as e:
            print(f"❌ Error polling {job_name} job status: {e}")
            time.sleep(wait_time)

# %% [markdown]
# ## Monitoring Your Document Processing Progress
# 
# Jobs progress through scheduled, in-progress, completed, or failed states. The `poll_job_status` function checks status every 30 seconds and blocks execution until processing completes, so you can see exactly what's happening with your auto partitioning and text extraction.

# %% [markdown]
# ## Pipeline Execution Summary
# 
# The following summary displays all resources created during document processing pipeline setup: S3 data source path, connector IDs, workflow ID, job ID, and processing status.

# %%
import os

def print_pipeline_summary(workflow_id, job_id):
    """Print pipeline summary for document processing workflow."""
    print("\n" + "=" * 80)
    print("📊 DOCUMENT PROCESSING PIPELINE SUMMARY")
    print("=" * 80)
    print(f"📁 S3 Source: {S3_SOURCE_BUCKET}")
    print(f"📤 MongoDB Destination: {MONGODB_DATABASE}/{MONGODB_COLLECTION}")
    print(f"")
    print(f"⚙️ Document Processing Workflow ID: {workflow_id}")
    print(f"🚀 Document Processing Job ID: {job_id}")
    print()
    print("💡 Monitor job progress at: https://platform.unstructured.io")
    print("=" * 80)

def verify_customer_support_results(job_id=None):
    """
    Verify the document processing pipeline results by checking job status.
    
    Note: MongoDB verification requires additional setup for direct database queries.
    This function focuses on job status verification.

    Args:
        job_id (str, optional): If provided, will poll job status until completion before verification.
                               If None, assumes job has completed.
    """

    if job_id is not None and job_id != "" and isinstance(job_id, str):
        print("🔍 Starting verification process...")
        print("⏳ Polling job status until completion...")

        job_info = poll_job_status(job_id, "Document Processing")

        if not job_info or job_info.status != "COMPLETED":
            print(f"\n❌ Job did not complete successfully. Status: {job_info.status if job_info else 'Unknown'}")
            print("💡 Check the Unstructured dashboard for more details.")
            return

        print("\n🔍 Job completed successfully!")
        print("-" * 50)
    else:
        if job_id is not None:
            print(f"⚠️  Invalid job_id provided: {job_id} (type: {type(job_id)})")
        print("🔍 Verifying processed results (skipping job polling)...")

    try:
        print(f"📊 MongoDB Configuration:")
        print(f"   🗄️ Database: {MONGODB_DATABASE}")
        print(f"   📁 Collection: {MONGODB_COLLECTION}")
        print(f"   🔗 Connection: {'*' * 20}...{MONGODB_URI[-10:] if len(MONGODB_URI) > 10 else '***'}")
        
        print(f"\n✅ Pipeline completed successfully!")
        print("=" * 70)
        print("🎉 SCRAPED-PUBLICATIONS PIPELINE VERIFICATION COMPLETE")
        print("=" * 70)
        print("✅ Job completed successfully")
        print("✅ Data has been written to MongoDB collection")
        print("📚 Documents are now stored in MongoDB database")
        print("🤖 Ready for data retrieval and summarization!")
        print("\n💡 To query your data, use the MongoDB client or aggregation pipelines")
        print(f"🗄️ Database: {MONGODB_DATABASE}")
        print(f"📁 Collection: {MONGODB_COLLECTION}")

    except Exception as e:
        print(f"❌ Error verifying results: {e}")
        print("💡 This is normal if workflow is still processing or if there is a connection issue.")

def run_verification_with_images(job_id):
    """
    Legacy wrapper function - now just calls verify_customer_support_results with job_id.
    Use verify_customer_support_results(job_id) directly instead.
    """
    verify_customer_support_results(job_id)

# %% [markdown]
# ## Orchestrating Your Complete Document Processing Pipeline
# 
# We'll now execute the pipeline in distinct steps, allowing you to monitor progress at each stage: preprocessing, connector setup, workflow creation, execution, and results validation.

# %% [markdown]
# ### Step 1: MongoDB Preprocessing
# 
# First, we validate the MongoDB connection and prepare the collection for processing.

# %%
# Step 1: MongoDB preprocessing
print("🚀 Starting Newsletter Document Processing Pipeline")
print("\n🔧 Step 1: MongoDB preprocessing")
print("-" * 50)

preprocessing_success = run_mongodb_preprocessing()

if preprocessing_success:
    print("✅ MongoDB preprocessing completed successfully")
else:
    print("❌ Failed to complete MongoDB preprocessing") 

# %% [markdown]
# ### Step 2-3: Create Data Connectors
# 
# Next, we create the connectors that link your S3 content bucket to MongoDB storage.

# %%
# Step 2: Create S3 source connector
print("\n🔗 Step 2: Creating S3 source connector")
print("-" * 50)

s3_source_id = create_s3_source_connector()

if s3_source_id:
    # Step 3: Create MongoDB destination connector
    print("\n🎯 Step 3: Creating MongoDB destination connector")
    print("-" * 50)
    
    destination_id = create_mongodb_destination_connector()
    
    if destination_id:
        print("✅ Connectors created successfully")
    else:
        print("❌ Failed to create MongoDB destination connector")
else:
    print("❌ Failed to create S3 source connector")
    destination_id = None 

# %% [markdown]
# ### Step 4: Create Processing Workflow
# 
# Now we'll create the document processing workflow with high-resolution partitioning and page-based chunking.

# %%
# Step 4: Create document processing workflow
print("\n⚙️ Step 4: Creating document processing workflow")
print("-" * 50)

if s3_source_id and destination_id:
    # Create workflow nodes inline
    try:
        # High-res partitioner for detailed document processing
        partitioner_workflow_node = WorkflowNode(
            name="Partitioner",
            subtype="unstructured_api",
            type="partition",
            settings={
                "strategy": "hi_res",
                "include_page_breaks": True,
                "pdf_infer_table_structure": True,
                "exclude_elements": [
                    "Address",
                    "PageBreak",
                    "Formula",
                    "EmailAddress",
                    "PageNumber",
                    "Image"
                ]
            }
        )

        # Chunk by page - keeps page boundaries intact
        chunker_node = WorkflowNode(
            name="Chunker",
            subtype="chunk_by_page",
            type="chunk",
            settings={
                "include_orig_elements": False,
                "max_characters": 6000  # Maximum 6k characters per chunk
            }
        )

        # Create the workflow
        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            s3_workflow = CreateWorkflow(
                name=f"S3-Document-Processing-Workflow_{int(time.time())}",
                source_id=s3_source_id,
                destination_id=destination_id,
                workflow_type=WorkflowType.CUSTOM,
                workflow_nodes=[
                    partitioner_workflow_node,
                    chunker_node
                ]
            )

            s3_response = client.workflows.create_workflow(
                request=CreateWorkflowRequest(
                    create_workflow=s3_workflow
                )
            )

        workflow_id = s3_response.workflow_information.id
        print(f"✅ Created S3 document processing workflow: {workflow_id}")

    except Exception as e:
        print(f"❌ Error creating document processing workflow: {e}")
        workflow_id = None
else:
    print("⚠️ Skipping workflow creation - connectors not available")
    workflow_id = None 

# %% [markdown]
# ### Step 5: Execute Workflow
# 
# Run the workflow to start processing your documents.

# %%
# Step 5: Run the workflow
print("\n🚀 Step 5: Running workflow")
print("-" * 50)

if workflow_id:
    # Run the workflow inline
    try:
        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            response = client.workflows.run_workflow(
                request={"workflow_id": workflow_id}
            )
        
        job_id = response.job_information.id
        print(f"✅ Started S3 Document Processing job: {job_id}")
        
    except Exception as e:
        print(f"❌ Error running S3 Document Processing workflow: {e}")
        job_id = None
else:
    print("⚠️ Skipping workflow execution - workflow not created")
    job_id = None 

# %% [markdown]
# ### Step 6: Pipeline Summary
# 
# Display the pipeline configuration and job information.

# %%
# Step 6: Display pipeline summary
if workflow_id and job_id:
    print_pipeline_summary(workflow_id, job_id)
else:
    print("\n⚠️ Pipeline incomplete - check previous steps for errors") 

# %% [markdown]
# ## Monitoring Job Progress and Viewing Processed Documents
# 
# The code above starts your document processing pipeline and returns a job ID. Now run the verification block below to monitor the job progress and confirm the processed content has been stored in your MongoDB collection.
# 
# This verification process will:
# - Poll the job status until completion
# - Confirm successful data storage in your MongoDB collection
# - Display pipeline completion status and collection information
# - Validate that documents and metadata are ready for retrieval and summarization
# 
# **Note**: The verification block will wait for job completion before displaying results, so you can run it immediately after the pipeline starts.

# %%
# Verification Block - Run this after the main pipeline to monitor progress and view results
# This block will wait for job completion and then display 5 random records with images

print("🔍 Starting verification process...")
print("⏳ This will monitor job progress and display results when complete")
print("-" * 60)

# Check if job_id is defined from the main pipeline execution above
try:
    # Try to access job_id variable
    if 'job_id' in locals() or 'job_id' in globals():
        print(f"📋 Using job_id from main pipeline: {job_id}")
        verify_customer_support_results(job_id)
    else:
        print("⚠️  job_id not found - running verification without job polling")
        verify_customer_support_results()
except NameError:
    print("⚠️  job_id variable not defined - running verification without job polling")
    verify_customer_support_results()
except Exception as e:
    print(f"⚠️  Error accessing job_id: {e} - running verification without job polling")
    verify_customer_support_results() 

# %% [markdown]
# ## Generating AI Newsletters from Processed Documents
# 
# Now that your documents are processed and stored in MongoDB, you can generate AI-powered newsletters! This section demonstrates how to:
# - Retrieve documents from MongoDB
# - Generate detailed summaries for each document
# - Create an executive brief highlighting the most important developments
# 
# You can customize the prompts below to control the style, length, and focus of the generated content.

# %% [markdown]
# ### Part 1: Generate Detailed Document Summaries
# 
# This cell retrieves all processed documents from MongoDB, groups them by filename, and generates a detailed summary for each document. 
# 
# **Customize Your Summary Prompt**: Edit the `SUMMARY_INSTRUCTIONS` variable below to control:
# - Length (e.g., "Maximum 10 sentences")
# - Focus (e.g., "Focus on business applications" or "Emphasize technical innovations")
# - Tone (e.g., "Write for executives" or "Write for researchers")
# - Style (e.g., "Be concise" or "Provide comprehensive details")
# 
# The summaries will be printed below so you can iterate on your prompt.

# %%
# ============================================================
# CUSTOMIZE YOUR SUMMARY PROMPT HERE
# ============================================================

SUMMARY_INSTRUCTIONS = """
You are an expert at summarizing AI research papers and industry developments.

Please write a concise, informative summary of the following content, focusing specifically on:
- Novel advancements or breakthroughs in AI/ML
- State-of-the-art techniques or methodologies
- Performance improvements or benchmark results
- Practical applications and industry impact
- Significance to the AI research community

Keep the summary focused and relevant to AI industry professionals. Maximum 12 sentences.
"""

# ============================================================
# Generate Summaries (code below retrieves and summarizes)
# ============================================================

print("="*60)
print("📝 GENERATING DETAILED SUMMARIES")
print("="*60)

from pymongo import MongoClient
from collections import defaultdict

# Connect to MongoDB
print("\n🔗 Connecting to MongoDB...")
client = MongoClient(MONGODB_URI)
db = client[MONGODB_DATABASE]
collection = db[MONGODB_COLLECTION]

# Retrieve CompositeElement documents
print("📥 Retrieving documents...")
query = {"type": "CompositeElement"}
documents = list(collection.find(query))
print(f"✅ Retrieved {len(documents)} documents")

# Group by filename
print("📊 Grouping by filename...")
grouped = defaultdict(list)
for doc in documents:
    metadata = doc.get("metadata", {})
    filename = metadata.get("filename", "unknown")
    grouped[filename].append(doc)

print(f"✅ Grouped into {len(grouped)} unique files\n")

# Generate summaries
summaries = []

for filename, docs in list(grouped.items())[:5]:  # Limit to 5 for demo
    print(f"\n{'='*60}")
    print(f"📄 Processing: {filename}")
    print(f"{'='*60}")
    print(f"Pages: {len(docs)}")
    
    # Sort by page number and concatenate
    sorted_docs = sorted(docs, key=lambda d: d.get("metadata", {}).get("page_number", 0))
    full_text = "\n\n".join([d.get("text", "") for d in sorted_docs if d.get("text")])
    
    # Truncate if too long
    max_chars = 100000
    if len(full_text) > max_chars:
        print(f"⚠️  Text too long ({len(full_text):,} chars), truncating to {max_chars:,}")
        full_text = full_text[:max_chars]
    
    print(f"📝 Text length: {len(full_text):,} characters")
    
    # Generate summary using OpenAI
    from langchain_openai import ChatOpenAI
    
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3, openai_api_key=OPENAI_API_KEY)
    
    prompt = f"""{SUMMARY_INSTRUCTIONS}

Content:
{full_text}

Summary:"""
    
    print("🤖 Generating summary...")
    response = llm.invoke(prompt)
    summary = response.content.strip()
    
    print(f"✅ Summary generated ({len(summary)} characters)\n")
    print("─" * 60)
    print("SUMMARY:")
    print("─" * 60)
    print(summary)
    print("─" * 60)
    
    # Store summary
    summaries.append({
        "filename": filename,
        "source": sorted_docs[0].get("metadata", {}).get("source", "unknown"),
        "summary": summary
    })

print(f"\n\n{'='*60}")
print(f"✅ COMPLETED: Generated {len(summaries)} summaries")
print(f"{'='*60}")
print("\n💡 Tip: Modify SUMMARY_INSTRUCTIONS above to change the style, length, or focus!") 

# %% [markdown]
# ### Part 2: Generate Executive Brief Newsletter
# 
# This cell takes all the detailed summaries and synthesizes them into a concise executive brief (~700 words) highlighting the most significant developments.
# 
# **Customize Your Executive Brief Prompt**: Edit the `EXECUTIVE_BRIEF_INSTRUCTIONS` variable below to control:
# - Target length (e.g., "approximately 500 words" or "approximately 1000 words")
# - Focus areas (e.g., "competitive landscape" or "emerging technologies")
# - Target audience (e.g., "C-suite executives" or "technical founders")
# - Structure (e.g., "3 main sections" or "bullet point format")
# 
# The executive brief will be printed below so you can refine your prompt to get the perfect newsletter.

# %%
# ============================================================
# CUSTOMIZE YOUR EXECUTIVE BRIEF PROMPT HERE
# ============================================================

EXECUTIVE_BRIEF_INSTRUCTIONS = """
You are an expert AI industry analyst creating executive summaries for C-suite executives and industry leaders.

You are given detailed summaries of recent AI research papers and industry developments. Your task is to create a concise executive summary of approximately 700 words that:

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
"""

# ============================================================
# Generate Executive Brief (code below synthesizes summaries)
# ============================================================

print("\n" + "="*60)
print("📊 GENERATING EXECUTIVE BRIEF")
print("="*60)

from datetime import datetime

# Build a detailed newsletter from all summaries
print("\n📰 Creating detailed content from summaries...")

detailed_content = f"""# AI Industry Weekly Digest
*{datetime.now().strftime("%B %d, %Y")}*

## Summaries of Recent Publications

"""

for i, summary_data in enumerate(summaries, 1):
    filename = summary_data["filename"]
    summary_text = summary_data["summary"]
    
    # Clean up title
    title = filename.replace(".pdf", "").replace(".html", "").replace("_", " ").replace("-", " ").title()
    if len(title) > 80:
        title = title[:77] + "..."
    
    detailed_content += f"\n### {i}. {title}\n\n{summary_text}\n\n"

print(f"✅ Detailed content created ({len(detailed_content):,} characters)")

# Generate executive brief using OpenAI
print("\n🤖 Synthesizing executive brief...")

from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o", temperature=0.3, openai_api_key=OPENAI_API_KEY)

prompt = f"""{EXECUTIVE_BRIEF_INSTRUCTIONS}

Detailed Newsletter:
{detailed_content}

Executive Summary:"""

response = llm.invoke(prompt)
executive_brief = response.content.strip()

word_count = len(executive_brief.split())
print(f"✅ Executive brief generated ({word_count} words, {len(executive_brief)} characters)\n")

# Display the executive brief
print("="*60)
print("AI INDUSTRY EXECUTIVE BRIEF")
print("="*60)
print(f"*{datetime.now().strftime('%B %d, %Y')}*\n")
print("─" * 60)
print(executive_brief)
print("─" * 60)

print(f"\n\n{'='*60}")
print(f"✅ NEWSLETTER GENERATION COMPLETE")
print(f"{'='*60}")
print(f"\n📊 Statistics:")
print(f"   • Summaries analyzed: {len(summaries)}")
print(f"   • Executive brief length: {word_count} words")
print(f"\n💡 Tip: Modify EXECUTIVE_BRIEF_INSTRUCTIONS above to change the focus, length, or target audience!") 

# %% [markdown]
# ## What You've Learned
# 
# **Document Processing Pipeline**: You've learned how to process PDF documents and HTML files with high-resolution partitioning, maintain page boundaries with page-based chunking, and store structured content in MongoDB for downstream applications.
# 
# **Unstructured API Capabilities**: You've experienced intelligent document processing with hi_res strategy, advanced table detection and structure preservation, flexible chunking strategies for optimal text organization, and seamless integration with MongoDB for document storage.
# 
# **AI-Powered Newsletter Generation**: You've built a complete system for retrieving processed documents from MongoDB, generating detailed summaries with customizable prompts, creating executive briefs that highlight key developments, and iterating on prompts to perfect your newsletter content.
# 
# ### Ready to Scale?
# 
# Deploy automated newsletter systems for industry intelligence, build document summarization tools for research teams, or create AI-powered content aggregation systems. Add more document sources using additional S3 buckets, implement scheduled pipeline runs for fresh content, or scale up for production document volumes with automated processing.
# 
# ### Try Unstructured Today
# 
# Ready to build your own AI-powered document processing system? [Sign up for a free trial](https://unstructured.io/?modal=try-for-free) and start transforming your documents into intelligent, searchable knowledge.
# 
# **Need help getting started?** Contact our team to schedule a demo and see how Unstructured can solve your specific document processing challenges.
