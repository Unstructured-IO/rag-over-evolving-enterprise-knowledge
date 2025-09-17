#!/usr/bin/env python3
# %% [markdown]
# # Building a Hybrid RAG System: From Fragmented Data to Unified Intelligence
# 
# Picture this: You're a customer support agent, and a customer calls about a product issue. To help them effectively, you need to pull information from multiple sources - product manuals stored as PDFs in cloud storage, their purchase history in your sales database, and previous support interactions scattered across different systems. Each piece of information lives in a different format, in a different system, with different access methods.
# 
# This is the reality for most enterprises today, and it's exactly the challenge we're going to solve together.
# 
# ## The Enterprise Data Challenge
# 
# Enterprise data rarely lives in one place or format. Critical information is fragmented across unstructured documents like PDFs and manuals in cloud storage, structured records like sales data in databases, and different formats requiring different processing approaches. Traditional RAG systems work well with homogeneous data but struggle when you need to query across diverse data sources simultaneously.
# 
# ## Why This Matters
# 
# When data is scattered, customer support becomes inefficient, decision-making lacks context, and valuable insights remain hidden. A customer asking about a product issue shouldn't require you to manually search through multiple systems to piece together a complete picture.
# 
# ## The Solution: Unstructured's Complete Gen AI Data Layer
# 
# Unstructured isn't just another data processing tool—it's a complete Gen AI data layer solution that transforms how organizations handle unstructured data at scale. Unlike building custom solutions or using fragmented tools, Unstructured provides a unified platform that connects to 30+ data sources, processes 65+ file types with intelligent partitioning and chunking, automatically enriches content with metadata and context, and delivers to 30+ destinations—all while maintaining enterprise-grade security and compliance.
# 
# The platform eliminates the complexity of managing multiple tools, custom integrations, and manual data preparation, allowing teams to focus on building AI applications rather than wrestling with data infrastructure. With flexible deployment options from SaaS to bare metal, Unstructured adapts to any infrastructure while providing the observability, automation, and reliability that enterprise AI projects demand.
# 
# ## What We'll Build Together
# 
# In this tutorial, we'll create a hybrid RAG system that processes two different data sources simultaneously: product documentation from S3 and sales records from Elasticsearch. Both will flow through the same intelligent processing pipeline and land in a unified, searchable knowledge base.
# 
# ```
# ┌─────────────────┐                           ┌─────────────────────────┐
# │   S3 PDFs       │──── WORKFLOW 1 ──────────▶│                         │
# │ (Product Docs)  │                           │    Unstructured API     │
# └─────────────────┘                           │                         │
#                                               │  Partition → Chunk →    │
# ┌─────────────────┐                           │  Embed → NER → Store    │
# │ Elasticsearch   │──── WORKFLOW 2 ──────────▶│                         │
# │ (Sales Records) │                           │                         │
# └─────────────────┘                           └────────────┬────────────┘
#                                                            │
#                                               ┌────────────▼────────────┐
#                                               │    customer-support     │
#                                               │   (Unified Index)       │
#                                               └─────────────────────────┘
# ```
# 
# By the end of this tutorial, you'll have a working system that can answer complex questions by pulling information from both your product documentation and customer data simultaneously.

# %% [markdown]
# ## Getting Started: Your Unstructured API Key
# 
# To follow along with this tutorial, you'll need an Unstructured API key. This gives you access to the complete Gen AI data layer that will process your documents and create your unified knowledge base.
# 
# ### Sign Up and Get Your API Key
# 
# Visit https://platform.unstructured.io to sign up for a free account, navigate to API Keys in the sidebar, generate your API key, and save it for the configuration step below. For Team or Enterprise accounts, make sure you've selected the correct organizational workspace before creating your API key.
# 
# **Need help?** Contact Unstructured Support at support@unstructured.io

# %% [markdown]
# ## Configuration: Setting Up Your Environment
# 
# Now we'll configure your environment with the necessary API keys and credentials. This step ensures your system can connect to all the data sources and services we'll be using.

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
# ELASTICSEARCH CONFIGURATION
# ===================================================================
ELASTICSEARCH_HOST="https://your-cluster.es.io:443"
ELASTICSEARCH_API_KEY="your-elasticsearch-api-key"

# ===================================================================
# PIPELINE DATA SOURCES
# ===================================================================
S3_SOURCE_BUCKET="example-data-bose-headphones"
ELASTICSEARCH_INDEX="image-pipeline"

# ===================================================================
# OPENAI API CONFIGURATION 
# ===================================================================
OPENAI_API_KEY="your-openai-api-key"
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✅ Created .env file with placeholder values")
    print("📝 Please edit the .env file and replace the placeholder values with your actual credentials")
    print("🔒 The .env file will be loaded automatically by the pipeline")

# Create the .env file only if it doesn't exist
create_dotenv_file()

# %% [markdown]
# ### Installing Required Dependencies
# 
# The following code installs the Python packages needed for this tutorial: the Unstructured client, Elasticsearch connector, AWS SDK, and other dependencies.

# %%
import sys, subprocess

def ensure_notebook_deps() -> None:
    packages = [
        "jupytext",
        "python-dotenv", 
        "unstructured-client",
        "elasticsearch",
        "boto3",
        "PyYAML",
        "langchain",
        "langchain-elasticsearch",
        "langchain-openai"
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
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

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
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_SOURCE_BUCKET = os.getenv("S3_SOURCE_BUCKET")
S3_DESTINATION_BUCKET = os.getenv("S3_DESTINATION_BUCKET")
S3_OUTPUT_PREFIX = os.getenv("S3_OUTPUT_PREFIX", "")
ELASTICSEARCH_HOST = os.getenv("ELASTICSEARCH_HOST")
ELASTICSEARCH_API_KEY = os.getenv("ELASTICSEARCH_API_KEY")
ELASTICSEARCH_INDEX = os.getenv("ELASTICSEARCH_INDEX", "sales-records-consolidated")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Validation
REQUIRED_VARS = {
    "UNSTRUCTURED_API_KEY": UNSTRUCTURED_API_KEY,
    "AWS_ACCESS_KEY_ID": AWS_ACCESS_KEY_ID,
    "AWS_SECRET_ACCESS_KEY": AWS_SECRET_ACCESS_KEY,
    "ELASTICSEARCH_HOST": ELASTICSEARCH_HOST,
    "ELASTICSEARCH_API_KEY": ELASTICSEARCH_API_KEY,
    "S3_SOURCE_BUCKET": S3_SOURCE_BUCKET,
}

missing_vars = [key for key, value in REQUIRED_VARS.items() if not value]
if missing_vars:
    print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
    print("Please set these environment variables or create a .env file with your credentials.")
    raise ValueError(f"Missing required environment variables: {missing_vars}")

print("✅ Configuration loaded successfully")

# %% [markdown]
# ## AWS S3: Your Document Storage
# 
# Now that we have our environment configured, let's set up the data sources for our hybrid RAG system. First up: your unstructured documents. These PDFs, manuals, and reports need to be accessible via S3, where your product documentation and other unstructured content lives, waiting to be processed into searchable knowledge.
# 
# ### What You Need
# 
# **An existing S3 bucket** containing the documents you want to process. For this tutorial, we'll use sample product manuals, but in production, this would be your actual business documents.
# 
# > **Note**: This tutorial assumes you have an existing S3 bucket with documents. For detailed S3 setup instructions, see the [Unstructured S3 source connector documentation](https://docs.unstructured.io/api-reference/api-services/source-connectors/s3).
# 
# You'll need an AWS account with S3 access, an IAM user with S3 read permissions for your bucket, and access keys (Access Key ID and Secret Access Key).

# %% [markdown]
# ## Elasticsearch: Your Business Data Hub
# 
# While S3 holds your unstructured documents, Elasticsearch serves a dual purpose in our pipeline. It's both a source of structured business data (your sales records, customer information) and the destination where our unified, processed results will be stored for RAG queries.
# 
# ### What You Need
# 
# **Elasticsearch cluster** with API key authentication from Elastic Cloud (managed service). This gives you the reliability and scalability needed for enterprise applications.
# 
# The pipeline uses two indices: `sales-records-consolidated` as the source containing your business data, and `customer-support` as the destination for your unified knowledge base. Both are created automatically by the pipeline.
# 
# ### Why Consolidated Data Format Matters
# 
# Traditional databases store information in separate fields (customer_name, product_id, purchase_date). For RAG applications, we consolidate this into a long-form text field that provides full context in each search result. This approach ensures that when someone searches for "John's headphone purchase," they get the complete story in one result.
# 
# Example transformation:
# ```
# Before: {customer: "John Doe", product: "BH-001", date: "2024-01-15"}
# After: "customer: John Doe\nproduct: BH-001\ndate: 2024-01-15"
# ```
# 
# ### API Key Permissions
# 
# Your Elasticsearch API key needs these permissions:
# 
# ```json
# {
#   "sales-records-full-access": {
#     "cluster": [],
#     "indices": [
#       {
#         "names": [
#           "sales-records",
#           "sales-records-consolidated",
#           "customer-support"
#         ],
#         "privileges": [
#           "create_index",
#           "delete_index",
#           "manage",
#           "write",
#           "read",
#           "view_index_metadata",
#           "monitor"
#         ],
#         "allow_restricted_indices": false
#       }
#     ],
#     "applications": [],
#     "run_as": [],
#     "metadata": {},
#     "transient_metadata": {
#       "enabled": true
#     }
#   }
# }
# ```
# 
# **Don't have Elasticsearch data yet?** The pipeline includes automatic data setup that creates sample sales records for demonstration. This is done by downloading .ZIP files from github and unzipping them.

# %% [markdown]
# ## Data Preparation: Setting Up Your Demo Environment
# 
# With our infrastructure configured, let's prepare the actual data that will flow through our hybrid RAG system. For this demonstration, we've created realistic sample data that represents a typical enterprise scenario, giving you a working example without requiring you to set up your own data sources first.
# 
# **Elasticsearch Sales Data**: 100 synthetic sales records with customer information, with consolidated fields optimized for vector search. This represents the kind of structured business data you'd find in any enterprise system.
# 
# **S3 Product Documentation**: 9 product manuals downloaded from manufacturer websites and stored in your S3 bucket. These represent the unstructured documents that contain critical product information.
# 
# This combination mimics real enterprise scenarios where structured data (sales records) and unstructured documents (manuals) need to be searchable together for effective customer support. The magic happens when we can answer questions like "What issues have customers reported with the BH-900 headphones?" by pulling from both the sales records and the product manual simultaneously.

# %%
# Data preparation functions

def download_file(url: str, local_path: str) -> bool:
    """Download a file from URL to local path."""
    try:
        print(f"📥 Downloading {url}...")
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(local_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f"✅ Downloaded to {local_path}")
        return True
        
    except Exception as e:
        print(f"❌ Error downloading {url}: {e}")
        return False

# Commented out - no longer needed for image processing pipeline
# def setup_elasticsearch_data():
#     """Download and load sales data into Elasticsearch index."""
#     print("🔧 Setting up Elasticsearch sales data...")
#     
#     try:
#         es = Elasticsearch(
#             ELASTICSEARCH_HOST,
#             api_key=ELASTICSEARCH_API_KEY,
#             request_timeout=60,
#             max_retries=3,
#             retry_on_timeout=True
#         )
#         
#         index_name = "sales-records-consolidated"
#         
#         sales_data_url = "https://github.com/Unstructured-IO/rag-over-hybrid-data-sources/raw/feature/hybrid-rag-pipeline/source_data/sales_records_consolidated.zip"
#         
#         with tempfile.NamedTemporaryFile(suffix='.zip', delete=False) as tmp_file:
#             if not download_file(sales_data_url, tmp_file.name):
#                 return False
#             
#             with zipfile.ZipFile(tmp_file.name, 'r') as zipf:
#                 # Load mapping
#                 with zipf.open('mapping.json') as f:
#                     mapping_data = json.loads(f.read().decode('utf-8'))
#                 
#                 # Load documents
#                 with zipf.open('documents.json') as f:
#                     documents = json.loads(f.read().decode('utf-8'))
#             
#             # Always delete existing index if present and reload from zip
#             if es.indices.exists(index=index_name):
#                 print(f"🗑️ Deleting existing index '{index_name}' to reload fresh data...")
#                 es.indices.delete(index=index_name)
#             
#             # Create index with mapping
#             index_mapping = mapping_data[index_name] if index_name in mapping_data else mapping_data[list(mapping_data.keys())[0]]
#             es.indices.create(index=index_name, body=index_mapping)
#             print(f"🔧 Created index '{index_name}' with mapping")
#             
#             # Prepare documents for bulk insert
#             def generate_docs():
#                 for doc in documents:
#                     yield {
#                         "_index": index_name,
#                         "_id": doc["_id"],
#                         "_source": doc["_source"]
#                     }
#             
#             # Bulk insert documents
#             success_count, failed_items = bulk(es, generate_docs(), chunk_size=100)
#             print(f"📝 Inserted {success_count} documents")
#             
#             # Refresh index and verify
#             es.indices.refresh(index=index_name)
#             count_response = es.count(index=index_name)
#             count_data = count_response.body if hasattr(count_response, 'body') else count_response
#             doc_count = count_data['count']
#             
#             if doc_count > 0:
#                 print(f"✅ Successfully loaded {doc_count} documents into '{index_name}' index")
#                 return True
#             else:
#                 print(f"❌ Index '{index_name}' is empty after loading")
#                 return False
#             
#     except Exception as e:
#         print(f"❌ Error setting up Elasticsearch data: {e}")
#         return False
#     
#     finally:
#         # Clean up temp file
#         try:
#             os.unlink(tmp_file.name)
#         except:
#             pass

def setup_s3_data():
    """Check if S3 bucket has existing data - no longer loads from zip files."""
    print("🔧 Checking S3 data availability...")
    
    try:
        # Initialize S3 client
        s3 = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        bucket_name = S3_SOURCE_BUCKET
        if not bucket_name:
            print("❌ S3_SOURCE_BUCKET not configured")
            return False
        
        # Check if bucket exists and has data
        try:
            response = s3.list_objects_v2(Bucket=bucket_name, MaxKeys=1)
            if response.get('KeyCount', 0) > 0:
                # Count total objects
                response = s3.list_objects_v2(Bucket=bucket_name)
                object_count = len(response.get('Contents', []))
                print(f"✅ Bucket '{bucket_name}' exists with {object_count} files")
                return True
            else:
                print(f"❌ Bucket '{bucket_name}' exists but is empty")
                return False
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                print(f"❌ Bucket '{bucket_name}' does not exist")
                return False
            else:
                raise e
            
    except NoCredentialsError:
        print("❌ AWS credentials not found. Please check your .env file.")
        return False
    except Exception as e:
        print(f"❌ Error checking S3 data: {e}")
        return False

# Commented out - zip file loading no longer needed
# def setup_s3_data():
#     """Download and load PDF files into S3 bucket."""
#     print("🔧 Setting up S3 PDF data...")
#     
#     try:
#         # Initialize S3 client
#         s3 = boto3.client(
#             's3',
#             aws_access_key_id=AWS_ACCESS_KEY_ID,
#             aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
#             region_name=AWS_REGION
#         )
#         
#         bucket_name = S3_SOURCE_BUCKET
#         if not bucket_name:
#             print("❌ S3_SOURCE_BUCKET not configured")
#             return False
#         
#         # Check if bucket exists and has data
#         try:
#             response = s3.list_objects_v2(Bucket=bucket_name, MaxKeys=1)
#             if response.get('KeyCount', 0) > 0:
#                 # Count total objects
#                 response = s3.list_objects_v2(Bucket=bucket_name)
#                 object_count = len(response.get('Contents', []))
#                 print(f"✅ Bucket '{bucket_name}' already exists with {object_count} files")
#                 return True
#         except ClientError as e:
#             if e.response['Error']['Code'] != '404':
#                 raise e
#         
#         # Download S3 PDFs zip file
#         s3_data_url = "https://github.com/Unstructured-IO/rag-over-hybrid-data-sources/raw/feature/hybrid-rag-pipeline/source_data/s3_pdfs.zip"
#         
#         with tempfile.NamedTemporaryFile(suffix='.zip', delete=False) as tmp_file:
#             if not download_file(s3_data_url, tmp_file.name):
#                 return False
#             
#             # Create bucket if it doesn't exist
#             try:
#                 s3.head_bucket(Bucket=bucket_name)
#                 print(f"📦 Using existing bucket '{bucket_name}'")
#             except ClientError as e:
#                 if e.response['Error']['Code'] == '404':
#                     print(f"🔧 Creating bucket '{bucket_name}'...")
#                     try:
#                         if AWS_REGION == "us-east-1":
#                             s3.create_bucket(Bucket=bucket_name)
#                         else:
#                             s3.create_bucket(
#                                 Bucket=bucket_name,
#                                 CreateBucketConfiguration={'LocationConstraint': AWS_REGION}
#                             )
#                         print(f"✅ Created bucket '{bucket_name}'")
#                     except ClientError as create_error:
#                         if 'BucketAlreadyOwnedByYou' in str(create_error):
#                             print(f"📦 Bucket '{bucket_name}' already exists and is owned by you")
#                         else:
#                             raise create_error
#                 else:
#                     raise e
#             
#             # Clear existing files in bucket
#             print(f"🗑️ Clearing existing files from bucket '{bucket_name}'...")
#             try:
#                 response = s3.list_objects_v2(Bucket=bucket_name)
#                 if 'Contents' in response:
#                     objects_to_delete = [{'Key': obj['Key']} for obj in response['Contents']]
#                     if objects_to_delete:
#                         s3.delete_objects(
#                             Bucket=bucket_name,
#                             Delete={'Objects': objects_to_delete}
#                         )
#                         print(f"🗑️ Deleted {len(objects_to_delete)} existing files")
#                     else:
#                         print("📁 Bucket was already empty")
#                 else:
#                     print("📁 Bucket was already empty")
#             except ClientError as e:
#                 print(f"⚠️ Could not clear bucket (continuing anyway): {e}")
#             
#             # Extract and upload files from zip
#             uploaded_count = 0
#             with zipfile.ZipFile(tmp_file.name, 'r') as zipf:
#                 file_list = zipf.namelist()
#                 pdf_files = [f for f in file_list if f.lower().endswith('.pdf')]
#                 
#                 print(f"📊 Found {len(pdf_files)} PDF files in zip")
#                 
#                 for file_name in pdf_files:
#                     try:
#                         # Extract file data
#                         file_data = zipf.read(file_name)
#                         
#                         # Upload to S3
#                         s3.put_object(
#                             Bucket=bucket_name,
#                             Key=file_name,
#                             Body=file_data,
#                             ContentType='application/pdf'
#                         )
#                         
#                         print(f"  📤 Uploaded: {file_name}")
#                         uploaded_count += 1
#                         
#                     except Exception as e:
#                         print(f"  ❌ Failed to upload {file_name}: {e}")
#             
#             # Verify upload
#             response = s3.list_objects_v2(Bucket=bucket_name)
#             actual_count = len(response.get('Contents', []))
#             
#             if actual_count > 0:
#                 print(f"✅ Successfully uploaded {uploaded_count} PDFs to bucket '{bucket_name}'")
#                 print(f"📊 Bucket now contains {actual_count} files")
#                 return True
#             else:
#                 print(f"❌ Bucket '{bucket_name}' is empty after upload")
#                 return False
#             
#     except NoCredentialsError:
#         print("❌ AWS credentials not found. Please check your .env file.")
#         return False
#     except Exception as e:
#         print(f"❌ Error setting up S3 data: {e}")
#         return False
#     
#     finally:
#         # Clean up temp file
#         try:
#             os.unlink(tmp_file.name)
#         except:
#             pass

def prepare_data_sources():
    """Check S3 data source availability (no longer sets up Elasticsearch or loads zip files)."""
    print("🚀 Checking data source availability...")
    print("=" * 50)
    
    # Check S3 data availability
    if not setup_s3_data():
        print("❌ S3 data source not available")
        return False
    
    print()
    print("✅ S3 data source is ready!")
    print("=" * 50)
    return True

# Keep old prepare_data_sources function commented for reference
# def prepare_data_sources():
#     """Prepare both Elasticsearch and S3 data sources."""
#     print("🚀 Preparing data sources...")
#     print("=" * 50)
#     
#     # Setup Elasticsearch data
#     if not setup_elasticsearch_data():
#         print("❌ Failed to setup Elasticsearch data")
#         return False
#     
#     print()  # Add spacing
#     
#     # Setup S3 data
#     if not setup_s3_data():
#         print("❌ Failed to setup S3 data")
#         return False
#     
#     print()
#     print("✅ All data sources prepared successfully!")
#     print("=" * 50)
#     return True 

# %% [markdown]
# ## S3 Source Connector
# 
# Now we'll create the connections that link our data sources to Unstructured's processing pipeline. First, let's establish the connection to your S3 bucket containing PDF documents for processing.

# %% [markdown]
# ### Example Product Manual Content
# 
# The following image shows a sample page from one of the product manuals stored in your S3 bucket. This demonstrates the type of unstructured content that will be processed and made searchable through our RAG system.

# [[IMG:PRODUCT_MANUAL_EXAMPLE]]  # Image disabled - use --include-images to enable

# %% [markdown]
# ## Elasticsearch Source Connector
# 
# Next, we'll connect to your Elasticsearch index containing structured sales data, completing our dual-source setup.

# %% [markdown]
# ### Sales Records Data Structure
# 
# The image below shows the structure of the consolidated sales records in your Elasticsearch index. This data represents customer transactions and will be processed alongside the product manuals to create a unified knowledge base.

# [[IMG:SALES_RECORDS_CONSOLIDATED_INDEX]]  # Image disabled - use --include-images to enable

# %% [markdown]
# ## Elasticsearch Destination Connector
# 
# Finally, we'll create the destination where both data streams will converge: the unified `customer-support` index where all processed data will be stored.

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

# Commented out - no longer needed for image processing pipeline
# def create_elasticsearch_source_connector():
#     """Create an Elasticsearch source connector for sales data."""
#     try:
#         with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
#             response = client.sources.create_source(
#                 request=CreateSourceRequest(
#                     create_source_connector=CreateSourceConnector(
#                         name=f"elasticsearch_sales_source_{int(time.time())}",
#                         type="elasticsearch",
#                         config={
#                             "hosts": [ELASTICSEARCH_HOST],
#                             "es_api_key": ELASTICSEARCH_API_KEY,
#                             "index_name": ELASTICSEARCH_INDEX
#                         }
#                     )
#                 )
#             )
#         
#         source_id = response.source_connector_information.id
#         print(f"✅ Created Elasticsearch sales source connector: {source_id}")
#         return source_id
#     
#     except Exception as e:
#         print(f"❌ Error creating Elasticsearch source connector: {e}")
#         return None

def create_elasticsearch_destination_connector():
    """Create an Elasticsearch destination connector for processed results."""
    try:
        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            response = client.destinations.create_destination(
                request=CreateDestinationRequest(
                    create_destination_connector=CreateDestinationConnector(
                        name=f"elasticsearch_image_pipeline_destination_{int(time.time())}",
                        type="elasticsearch",
                        config={
                            "hosts": [ELASTICSEARCH_HOST],
                            "es_api_key": ELASTICSEARCH_API_KEY,
                            "index_name": "image-pipeline"
                        }
                    )
                )
            )

        destination_id = response.destination_connector_information.id
        print(f"✅ Created Elasticsearch destination connector: {destination_id}")
        return destination_id
        
    except Exception as e:
        print(f"❌ Error creating Elasticsearch destination connector: {e}")
        return None

# %% [markdown]
# ## Processing Pipeline Configuration
# 
# With our connectors in place, we can now configure the intelligent processing pipeline that will transform both data sources. This four-stage pipeline (VLM → Chunker → Embedder → NER) will be applied to both workflows, ensuring consistent processing regardless of data source.

# %%
def create_image_workflow_nodes():
    """Create workflow nodes for image processing pipeline."""
    fast_partitioner_workflow_node = WorkflowNode(
        name="Partitioner",
        subtype="unstructured_api",
        type="partition",
        settings={
            "strategy": "hi_res",
            "exclude_elements": [
                # "NarrativeText",
                # "ListItem",
                # "Title",
                "Address",
                # "Table",
                "PageBreak",
                # "Header",
                # "Footer",
                # "UncategorizedText",
                "Formula",
                "EmailAddress",
                "PageNumber"
            ],
            "extract_image_block_types": [
                "image",
            ],
        }
    )

    image_description_enrichment_workflow_node = WorkflowNode(
        name="Enrichment",
        subtype="openai_image_description",
        type="prompter",
        settings={}
    )

    # Chunking node commented out - keeping original Image elements instead of converting to CompositeElements
    # chunk_node = WorkflowNode(
    #     name="Chunker_Node",
    #     subtype="chunk_by_title",
    #     type="chunk",
    #     settings={
    #         "new_after_n_chars": 1500,
    #         "max_characters": 2048,
    #         "overlap": 0
    #     }
    # )

    embedder_node = WorkflowNode(
        name="Embedder_Node",
        subtype="openai",
        type="embed",
        settings={
            "model_name": "text-embedding-3-small"
        }
    )

    return fast_partitioner_workflow_node, image_description_enrichment_workflow_node, embedder_node

def create_single_workflow(s3_source_id, destination_id):
    """Create a single workflow for S3 image processing."""
    try:
        fast_partitioner_node, image_enrichment_node, embedder_node = create_image_workflow_nodes()

        # Create single workflow for S3 images
        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            s3_workflow = CreateWorkflow(
                name=f"S3-Image-Processing-Workflow_{int(time.time())}",
                source_id=s3_source_id,
                destination_id=destination_id,
                workflow_type=WorkflowType.CUSTOM,
                workflow_nodes=[
                    fast_partitioner_node,
                    image_enrichment_node,
                    # chunk_node,  # Commented out - no chunking
                    embedder_node
                ]
            )

            s3_response = client.workflows.create_workflow(
                request=CreateWorkflowRequest(
                    create_workflow=s3_workflow
                )
            )

        s3_workflow_id = s3_response.workflow_information.id
        print(f"✅ Created S3 image processing workflow: {s3_workflow_id}")

        return s3_workflow_id

    except Exception as e:
        print(f"❌ Error creating image processing workflow: {e}")
        return None

# Keep old functions commented for reference
# def create_workflow_nodes():
#     """Create shared processing nodes for workflows."""
#     vlm_partition_node = WorkflowNode(
#         name="VLM_Partitioner",
#         subtype="vlm",
#         type="partition",
#         settings={
#             "provider": "openai",
#             "model": "gpt-4o",
#         }
#     )
#
#     chunk_node = WorkflowNode(
#         name="Chunker_Node",
#         subtype="chunk_by_title",
#         type="chunk",
#         settings={
#             "new_after_n_chars": 1500,
#             "max_characters": 2048,
#             "overlap": 0
#         }
#     )
#
#     embedder_node = WorkflowNode(
#         name="Embedder_Node",
#         subtype="openai",
#         type="embed",
#         settings={
#             "model_name": "text-embedding-3-small"
#         }
#     )
#
#     ner_enrichment_node = WorkflowNode(
#         name="NER_Enrichment",
#         type="prompter",
#         subtype="openai_ner",
#         settings={}
#     )
#
#     return vlm_partition_node, chunk_node, embedder_node, ner_enrichment_node

# def create_parallel_workflows(s3_source_id, elasticsearch_source_id, destination_id):
#     """Create separate workflows for S3 PDFs and Elasticsearch data that run in parallel."""
#     try:
#         vlm_partition_node, chunk_node, embedder_node, ner_enrichment_node = create_workflow_nodes()
#
#         # Create workflow for S3 PDFs
#         s3_workflow_id = None
#         if s3_source_id:
#             with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
#                 s3_workflow = CreateWorkflow(
#                     name=f"S3-PDFs-Parallel-Workflow_{int(time.time())}",
#                     source_id=s3_source_id,
#                     destination_id=destination_id,
#                     workflow_type=WorkflowType.CUSTOM,
#                     workflow_nodes=[
#                         vlm_partition_node,
#                         chunk_node,
#                         embedder_node,
#                         ner_enrichment_node
#                     ]
#                 )
#
#                 s3_response = client.workflows.create_workflow(
#                     request=CreateWorkflowRequest(
#                         create_workflow=s3_workflow
#                     )
#                 )
#
#             s3_workflow_id = s3_response.workflow_information.id
#             print(f"✅ Created S3 PDF workflow: {s3_workflow_id}")
#
#         # Create workflow for Elasticsearch sales data
#         with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
#             es_workflow = CreateWorkflow(
#                 name=f"Elasticsearch-Sales-Parallel-Workflow_{int(time.time())}",
#                 source_id=elasticsearch_source_id,
#                 destination_id=destination_id,
#                 workflow_type=WorkflowType.CUSTOM,
#                 workflow_nodes=[
#                     vlm_partition_node,
#                     chunk_node,
#                     embedder_node,
#                     ner_enrichment_node
#                 ]
#             )
#
#             es_response = client.workflows.create_workflow(
#                 request=CreateWorkflowRequest(
#                     create_workflow=es_workflow
#                 )
#             )
#
#         es_workflow_id = es_response.workflow_information.id
#         print(f"✅ Created Elasticsearch sales workflow: {es_workflow_id}")
#
#         return s3_workflow_id, es_workflow_id
#
#     except Exception as e:
#         print(f"❌ Error creating parallel workflows: {e}")
#         return None, None

# %% [markdown]
# ## Creating Parallel Processing Workflows
# 
# Now we'll assemble everything into the two parallel workflows shown in our architecture diagram above, connecting each data source to the processing pipeline and unified destination.

# %% [markdown]
# ## Starting Your Processing Jobs
# 
# With our workflows configured, it's time to put them into action. This step submits both workflows to the Unstructured API and returns job IDs for monitoring.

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
# ## Monitoring Your Processing Progress
# 
# Jobs progress through scheduled, in-progress, completed, or failed states. The `poll_job_status` function checks status every 30 seconds and blocks execution until jobs complete, so you can see exactly what's happening with your data processing.

# %% [markdown]
# ## Preparing Your Elasticsearch Environment
# 
# Before processing begins, we recreate the `image-pipeline` index fresh for each run. This preparation step ensures a clean environment and prevents any issues from previous runs, giving you consistent results every time.
# 
# ### Index Mapping
# 
# The destination index uses this structure optimized for image processing and RAG applications:
# ```json
# {
#   "element_id": "keyword",      // Unique element identifier
#   "type": "keyword",            // Document type (e.g., "Image")
#   "text": "text",              // AI-generated image descriptions
#   "metadata": {
#     "filename": "keyword",      // Source document filename
#     "page_number": "integer",   // Page number from PDF
#     "image_base64": "text",     // Base64-encoded image data
#     "image_mime_type": "keyword", // Image format (jpeg, png, etc.)
#     "filetype": "keyword",      // Source file type
#     "languages": "keyword"      // Detected languages
#   },
#   "embeddings": "dense_vector"  // Vector embeddings for similarity search
# }
# ```

# %%
def run_elasticsearch_preprocessing():
    """Check and manage Elasticsearch indices for the image processing pipeline."""
    print("🔧 Running Elasticsearch preprocessing...")
    
    try:
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )
        
        # Handle image-pipeline index - delete and recreate for fresh runs
        image_index = "image-pipeline"
        print(f"🔍 Checking {image_index} index...")
        
        if es.indices.exists(index=image_index):
            print(f"🗑️ Deleting existing {image_index} index for fresh run...")
            es.indices.delete(index=image_index)
        
        # Create fresh image-pipeline index
        print(f"🔧 Creating fresh {image_index} index...")
        mapping = {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 1
            },
            "mappings": {
                "properties": {
                    "element_id": {"type": "keyword"},
                    "type": {"type": "keyword"},
                    "text": {"type": "text", "analyzer": "standard"},
                    "metadata": {
                        "type": "object",
                        "properties": {
                            "filename": {"type": "keyword"},
                            "page_number": {"type": "integer"},
                            "image_base64": {"type": "text", "index": False},
                            "image_mime_type": {"type": "keyword"},
                            "filetype": {"type": "keyword"},
                            "languages": {"type": "keyword"}
                        }
                    },
                    "embeddings": {"type": "dense_vector", "dims": 1536}
                }
            }
        }
        
        es.indices.create(index=image_index, body=mapping)
        es.indices.refresh(index=image_index)
        
        print(f"✅ Successfully created fresh {image_index} index")
        print("✅ Elasticsearch preprocessing completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error during Elasticsearch preprocessing: {e}")
        return False

# Keep old preprocessing function commented for reference
# def run_elasticsearch_preprocessing():
#     """Check and manage Elasticsearch indices for the pipeline."""
#     print("🔧 Running Elasticsearch preprocessing...")
#     
#     try:
#         es = Elasticsearch(
#             ELASTICSEARCH_HOST,
#             api_key=ELASTICSEARCH_API_KEY,
#             request_timeout=60,
#             max_retries=3,
#             retry_on_timeout=True
#         )
#         
#         sales_index = "sales-records-consolidated"
#         print(f"📊 Checking {sales_index} index...")
#         
#         if not es.indices.exists(index=sales_index):
#             raise ValueError(f"❌ Index '{sales_index}' does not exist. There is no data to use.")
#         
#         count_response = es.count(index=sales_index)
#         doc_count = count_response['count']
#         
#         if doc_count == 0:
#             raise ValueError(f"❌ Index '{sales_index}' is empty. There is no data to use.")
#         
#         print(f"✅ Found {doc_count} records in {sales_index}")
#         
#         # Handle customer-support index
#         support_index = "customer-support"
#         print(f"🔍 Checking {support_index} index...")
#         
#         if es.indices.exists(index=support_index):
#             print(f"🗑️ Deleting existing {support_index} index...")
#             es.indices.delete(index=support_index)
#         
#         # Create fresh customer-support index
#         print(f"🔧 Creating fresh {support_index} index...")
#         mapping = {
#             "settings": {
#                 "number_of_shards": 1,
#                 "number_of_replicas": 1
#             },
#             "mappings": {
#                 "properties": {
#                     "id": {"type": "keyword"},
#                     "timestamp": {"type": "date"},
#                     "text": {"type": "text", "analyzer": "standard"},
#                     "metadata": {"type": "object"}
#                 }
#             }
#         }
#         
#         es.indices.create(index=support_index, body=mapping)
#         es.indices.refresh(index=support_index)
#         
#         print(f"✅ Successfully created fresh {support_index} index")
#         print("✅ Elasticsearch preprocessing completed successfully")
#         return True
#         
#     except ValueError as e:
#         print(str(e))
#         return False
#     except Exception as e:
#         print(f"❌ Error during Elasticsearch preprocessing: {e}")
#         return False

# %% [markdown]
# ## Pipeline Execution Summary
# 
# The following summary displays all resources created during pipeline setup: data source paths, connector IDs, workflow IDs, job IDs, and processing status.

# %%
import os

def print_pipeline_summary(workflow_id, job_id):
    """Print comprehensive pipeline summary."""
    print("\n" + "=" * 80)
    print("📊 IMAGE PROCESSING PIPELINE SUMMARY")
    print("=" * 80)
    print(f"📁 S3 Source: {S3_SOURCE_BUCKET}")
    print(f"📤 Elasticsearch Destination: {ELASTICSEARCH_HOST}/image-pipeline")
    print(f"")
    print(f"⚙️ Image Processing Workflow ID: {workflow_id}")
    print(f"🚀 Image Processing Job ID: {job_id}")

def verify_customer_support_results(job_id=None):
    """
    Pull 5 random records of type "Image" from the image-pipeline index and prettyprint them.
    Display the extracted base64 images and their AI-generated text descriptions.
    
    Args:
        job_id (str, optional): If provided, will poll job status until completion before verification.
                               If None, assumes job has completed and goes directly to verification.
    """
    import pprint
    import base64
    from IPython.display import Image, display
    from io import BytesIO

    # If job_id is provided and valid, poll for completion first
    if job_id is not None and job_id != "" and isinstance(job_id, str):
        print("🔍 Starting verification process...")
        print("⏳ Polling job status until completion...")
        
        job_info = poll_job_status(job_id, "Image Processing")
        
        if not job_info or job_info.status != "COMPLETED":
            print(f"\n❌ Job did not complete successfully. Status: {job_info.status if job_info else 'Unknown'}")
            print("💡 Check the Unstructured dashboard for more details.")
            return
        
        print("\n🔍 Job completed successfully! Verifying processed results...")
        print("-" * 50)
    else:
        if job_id is not None:
            print(f"⚠️  Invalid job_id provided: {job_id} (type: {type(job_id)})")
        print("🔍 Verifying processed results in 'image-pipeline' index (skipping job polling)...")

    try:
        # Initialize Elasticsearch client
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )

        index_name = "image-pipeline"

        # Check if index exists
        if not es.indices.exists(index=index_name):
            print(f"❌ Index '{index_name}' does not exist. Workflow may not have written results yet.")
            return

        # Get document count
        count_response = es.count(index=index_name)
        total_docs = count_response['count']
        print(f"📊 Total processed documents: {total_docs}")

        if total_docs == 0:
            print("⏳ No documents found yet. Workflow may still be processing or index is empty.")
            print("💡 Check the Unstructured dashboard for job status.")
            return

        # First, let's check how many Image type documents we have
        image_count_response = es.count(
            index=index_name,
            body={
                "query": {
                    "term": {
                        "type": "Image"
                    }
                }
            }
        )
        image_docs = image_count_response['count']
        print(f"🖼️  Image type documents: {image_docs}")

        if image_docs == 0:
            print("❌ No 'Image' type documents found in the index.")
            print("💡 This might indicate the workflow hasn't processed images yet or the partitioning strategy didn't extract images.")
            return

        print(f"\n📋 Retrieving 5 random 'Image' type records from index:")
        print("=" * 60)

        # Get 5 random Image documents using function_score with random_score
        sample_response = es.search(
            index=index_name,
            body={
                "size": 5,
                "_source": True,  # Get all fields
                "query": {
                    "function_score": {
                        "query": {
                            "term": {
                                "type": "Image"
                            }
                        },
                        "random_score": {}
                    }
                }
            }
        )

        if not sample_response['hits']['hits']:
            print("❌ No Image type documents found in random sample.")
            return

        # Display each Image document with extracted image and description
        for i, hit in enumerate(sample_response['hits']['hits'], 1):
            print(f"\n{'='*20} IMAGE RECORD {i} {'='*20}")
            record = hit['_source']
            
            # Display the extracted base64 image first
            image_displayed = False
            if 'metadata' in record and 'image_base64' in record['metadata']:
                image_base64 = record['metadata']['image_base64']
                if image_base64:
                    print(f"🖼️  Extracted image:")
                    try:
                        # Display the image
                        image_data = base64.b64decode(image_base64)
                        display(Image(data=image_data))
                        print(f"✅ Successfully displayed extracted image from record {i}")
                        image_displayed = True
                    except Exception as e:
                        print(f"❌ Error displaying extracted image from record {i}: {e}")
            
            if not image_displayed:
                print("❌ No base64 image found in metadata")

            # Display the AI-generated image description below the image
            if 'text' in record and record['text']:
                print(f"\n🤖 Image description:")
                print("-" * 40)
                print(record['text'])
                print("-" * 40)
            else:
                print("❌ No image description found in 'text' field")

            # Show key metadata
            print(f"\n📋 Document metadata:")
            metadata = record.get('metadata', {})
            print(f"   📄 Filename: {metadata.get('filename', 'N/A')}")
            print(f"   📖 Page: {metadata.get('page_number', 'N/A')}")
            print(f"   🆔 Element ID: {record.get('element_id', 'N/A')}")
            print(f"   📝 Type: {record.get('type', 'N/A')}")
            
            # Show full record structure (optional - can be commented out for cleaner output)
            print(f"\n📋 Full Record Structure:")
            pprint.pprint(record, depth=6, compact=False, sort_dicts=False)

        print(f"\n" + "=" * 70)
        print("🎉 IMAGE-PIPELINE VERIFICATION COMPLETE")
        print("=" * 70)
        print("✅ Index exists and contains processed documents")
        print(f"✅ Found {image_docs} Image type documents")
        print("✅ Random Image sample retrieved successfully")
        print("🖼️  Extracted base64 images displayed where available")
        print("🤖 AI-generated image descriptions shown")
        print("✅ Ready for image-based RAG queries!")

    except Exception as e:
        print(f"❌ Error verifying results: {e}")
        print("💡 This is normal if workflow is still processing or if there is a connection issue.")

# Legacy function - kept for backwards compatibility but now just calls the main function
def run_verification_with_images(job_id):
    """
    Legacy wrapper function - now just calls verify_customer_support_results with job_id.
    Use verify_customer_support_results(job_id) directly instead.
    """
    verify_customer_support_results(job_id)

# Keep old functions commented for reference
# def print_pipeline_summary(s3_workflow_id, es_workflow_id, s3_job_id, es_job_id):
#     """Print comprehensive pipeline summary."""
#     print("\n" + "=" * 80)
#     print("📊 HYBRID RAG PIPELINE SUMMARY")
#     print("=" * 80)
#     print(f"📁 S3 Source (PDFs): {S3_SOURCE_BUCKET if s3_workflow_id else SKIPPED}")
#     print(f"🔍 Elasticsearch Source: {ELASTICSEARCH_HOST}/{ELASTICSEARCH_INDEX}")
#     print(f"📤 Elasticsearch Destination: {ELASTICSEARCH_HOST}/customer-support")
#     print(f"")
#     print(f"⚙️ S3 PDFs Workflow ID: {s3_workflow_id if s3_workflow_id else SKIPPED}")
#     print(f"⚙️ Elasticsearch Sales Workflow ID: {es_workflow_id}")
#     print(f"")
#     print(f"🚀 S3 PDFs Job ID: {s3_job_id if s3_job_id else SKIPPED}")
#     print(f"🚀 Elasticsearch Sales Job ID: {es_job_id}")

# def verify_customer_support_results(s3_job_id=None, es_job_id=None):
#     """
#     Verifies the processed results in the customer-support index, prettyprinting one doc per unique source connector.
#     Assumes jobs have already completed successfully.
#     """
#     import pprint
# 
#     print("🔍 Verifying processed results in 'customer-support' index (assuming jobs have completed)...")
# 
#     try:
#         # Initialize Elasticsearch client
#         es = Elasticsearch(
#             ELASTICSEARCH_HOST,
#             api_key=ELASTICSEARCH_API_KEY,
#             request_timeout=60,
#             max_retries=3,
#             retry_on_timeout=True
#         )
# 
#         index_name = "customer-support"
# 
#         # Check if index exists
#         if not es.indices.exists(index=index_name):
#             print(f"❌ Index '{index_name}' does not exist. Workflows may not have written results yet.")
#             return
# 
#         # Get document count
#         count_response = es.count(index=index_name)
#         total_docs = count_response['count']
#         print(f"📊 Total processed documents: {total_docs}")
# 
#         if total_docs == 0:
#             print("⏳ No documents found yet. Workflows may still be processing or index is empty.")
#             print("💡 Check the Unstructured dashboard for job status.")
#             return
# 
#         print(f"\n📋 Analyzing Source Connectors:")
#         print("=" * 40)
# 
#         # Get sample documents to analyze source patterns
#         # Use function_score with random_score to sample documents randomly
#         sample_response = es.search(
#             index=index_name,
#             body={
#                 "size": 50,  # Get more samples to increase chance of seeing all sources
#                 "_source": ["metadata", "text", "element_id"],
#                 "query": {
#                     "function_score": {
#                         "query": {"match_all": {}},
#                         "random_score": {}
#                     }
#                 }
#             }
#         )
#         
# 
#         # Map: source_connector_key -> [doc, ...]
#         source_connector_map = {}
#         unknown_docs = []
# 
#         for hit in sample_response['hits']['hits']:
#             source = hit['_source']
#             metadata = source.get('metadata', {})
#             
#             # Determine source connector type based on metadata patterns
#             if "data_source-record_locator-index_name" in metadata:
#                 # Elasticsearch source connector
#                 key = f"elasticsearch:{metadata['data_source-record_locator-index_name']}"
#             elif "data_source-url" in metadata:
#                 # S3 source connector - group all S3 URLs by bucket
#                 url = metadata['data_source-url']
#                 if url.startswith('s3://'):
#                     # Extract bucket name from S3 URL
#                     bucket = url.split('/')[2] if '/' in url else url.replace('s3://', '')
#                     key = f"s3:{bucket}"
#                 else:
#                     key = f"s3:unknown"
#             elif "filename" in metadata and metadata.get('filetype') == 'pdf':
#                 # PDF files from S3 (fallback detection)
#                 key = "s3:pdfs"
#             else:
#                 key = "unknown"
# 
#             if key == "unknown":
#                 unknown_docs.append(hit)
#             else:
#                 if key not in source_connector_map:
#                     source_connector_map[key] = hit  # Only keep the first doc for each source connector
# 
#         print(f"🔍 Unique source connectors found: {len(source_connector_map)}")
#         for i, (key, doc) in enumerate(source_connector_map.items(), 1):
#             print(f"\n--- Source Connector {i} ({key}) ---")
#             pprint.pprint(doc['_source'], depth=6, compact=False, sort_dicts=False)
# 
#         if unknown_docs:
#             print(f"\n❓ Example Unknown Source Document:")
#             print("-" * 35)
#             unknown_example = unknown_docs[0]['_source']
#             metadata = unknown_example.get('metadata', {})
#             text = unknown_example.get('text', '')
#             print(f"   Element ID: {unknown_example.get('element_id', 'N/A')}")
#             print(f"   Metadata: {metadata}")
#             print(f"   Text Preview: {text[:200]}..." if len(text) > 200 else f"   Text: {text}")
#             print("   Metadata prettyprint:")
#             pprint.pprint(metadata, depth=6, compact=False, sort_dicts=False)
# 
#         # Test search functionality
#         print(f"\n🔍 Testing Search Functionality:")
#         print("=" * 32)
# 
#         search_tests = ["manual", "customer", "product", "support"]
# 
#         for search_term in search_tests:
#             search_response = es.search(
#                 index=index_name,
#                 body={
#                     "size": 1,
#                     "query": {
#                         "match": {
#                             "text": search_term
#                         }
#                     }
#                 }
#             )
# 
#             hits = search_response['hits']['total']['value']
#             print(f"   🔎 '{search_term}': {hits} matches")
# 
#         print(f"\n" + "=" * 50)
#         print("🎉 CUSTOMER-SUPPORT INDEX VERIFICATION")
#         print("=" * 50)
#         print("✅ Index exists and contains processed documents")
#         print("✅ Documents from both source connectors are present (if both completed)")
#         print("✅ Text search is functional across processed content")
#         print("✅ Ready for hybrid RAG queries!")
# 
#     except Exception as e:
#         print(f"❌ Error verifying results: {e}")
#         print("💡 This is normal if workflows are still processing or if there is a connection issue.")

# %% [markdown]
# ## Orchestrating Your Complete Pipeline
# 
# The main function coordinates all pipeline steps in logical sequence: data preparation, environment validation, connector setup, workflow creation, execution, and summary reporting.

# %%
def main():
    """Main pipeline execution for image processing"""
    print("🚀 Starting Image Processing Pipeline")
    
    # Step 1: Elasticsearch preprocessing - recreate fresh index
    print("\n🔧 Step 1: Elasticsearch preprocessing")
    print("-" * 50)
    
    if not run_elasticsearch_preprocessing():
        print("❌ Failed to complete Elasticsearch preprocessing")
        return
    
    # Step 2: Create S3 source connector
    print("\n🔗 Step 2: Creating S3 source connector")
    print("-" * 50)
    
    s3_source_id = create_s3_source_connector()
    if not s3_source_id:
        print("❌ Failed to create S3 source connector")
        return
    
    # Step 3: Create Destination Connector
    print("\n🎯 Step 3: Creating Elasticsearch destination connector")
    print("-" * 50)
    
    destination_id = create_elasticsearch_destination_connector()
    if not destination_id:
        print("❌ Failed to create destination connector")
        return
    
    # Step 4: Create Workflow
    print("\n⚙️ Step 4: Creating image processing workflow")
    print("-" * 50)
    
    workflow_id = create_single_workflow(s3_source_id, destination_id)
    
    if not workflow_id:
        print("❌ Failed to create image processing workflow")
        return
    
    # Step 5: Run Workflow
    print("\n🚀 Step 5: Running workflow")
    print("-" * 50)
    
    job_id = run_workflow(workflow_id, "S3 Image Processing")
    if not job_id:
        print("❌ Failed to start image processing workflow")
        return

    # Step 6: Pipeline Summary
    print_pipeline_summary(workflow_id, job_id)
    return job_id

# Keep old main function commented for reference
# def main():
#     """Main pipeline execution for image processing"""
#     print("🚀 Starting Image Processing Pipeline")
#     
#     # Step 1: Create S3 source connector
#     print("\n🔗 Step 1: Creating S3 source connector")
#     print("-" * 50)
#     
#     s3_source_id = create_s3_source_connector()
#     if not s3_source_id:
#         print("❌ Failed to create S3 source connector")
#         return
#     
#     # Step 2: Create Destination Connector
#     print("\n🎯 Step 2: Creating Elasticsearch destination connector")
#     print("-" * 50)
#     
#     destination_id = create_elasticsearch_destination_connector()
#     if not destination_id:
#         print("❌ Failed to create destination connector")
#         return
#     
#     # Step 3: Create Workflow
#     print("\n⚙️ Step 3: Creating image processing workflow")
#     print("-" * 50)
#     
#     workflow_id = create_single_workflow(s3_source_id, destination_id)
#     
#     if not workflow_id:
#         print("❌ Failed to create image processing workflow")
#         return
#     
#     # Step 4: Run Workflow
#     print("\n🚀 Step 4: Running workflow")
#     print("-" * 50)
#     
#     job_id = run_workflow(workflow_id, "S3 Image Processing")
#     if not job_id:
#         print("❌ Failed to start image processing workflow")
#         return
# 
#     # Step 5: Pipeline Summary
#     print_pipeline_summary(workflow_id, job_id)
#     return job_id

# Keep old hybrid pipeline main function commented for reference
# def main():
#     """Main pipeline execution"""
#     print("🚀 Starting Hybrid RAG Pipeline")
#     
#     print("\n📦 Step 0: Data source preparation")
#     print("-" * 50)
#     
#     if not prepare_data_sources():
#         print("❌ Failed to prepare data sources")
#         return
#     
#     print("\n🔧 Step 1: Elasticsearch preprocessing")
#     print("-" * 50)
#     
#     if not run_elasticsearch_preprocessing():
#         print("❌ Failed to complete Elasticsearch preprocessing")
#         return
#     
#     print("\n🔗 Step 2: Creating source connectors")
#     print("-" * 50)
#     
#     s3_source_id = create_s3_source_connector()
#     if not s3_source_id:
#         print("❌ Failed to create S3 source connector")
#         return
#     
#     elasticsearch_source_id = create_elasticsearch_source_connector()
#     if not elasticsearch_source_id:
#         print("❌ Failed to create Elasticsearch source connector")
#         return
#     
#     # Step 3: Create Destination Connector
#     print("\n🎯 Step 3: Creating Elasticsearch destination connector")
#     print("-" * 50)
#     
#     destination_id = create_elasticsearch_destination_connector()
#     if not destination_id:
#         print("❌ Failed to create destination connector")
#         return
#     
#     # Step 4: Create Workflows
#     print("\n⚙️ Step 4: Creating workflows")
#     print("-" * 50)
#     
#     s3_workflow_id, es_workflow_id = create_parallel_workflows(
#         s3_source_id, elasticsearch_source_id, destination_id
#     )
#     
#     if not es_workflow_id:
#         print("❌ Failed to create Elasticsearch workflow")
#         return
#     
#     # Step 5: Run Workflows
#     print("\n🚀 Step 5: Running workflows")
#     print("-" * 50)
#     
#     s3_job_id = None
#     es_job_id = None
# 
#     if s3_workflow_id:
#         s3_job_id = run_workflow(s3_workflow_id, "S3 PDFs")
#         if not s3_job_id:
#             print("❌ Failed to start S3 workflow")
#             return
# 
#     if es_workflow_id:
#         es_job_id = run_workflow(es_workflow_id, "Elasticsearch Sales")
#         if not es_job_id:
#             print("❌ Failed to start Elasticsearch workflow")
#             return
# 
#     # Step 6: Pipeline Summary
#     print_pipeline_summary(s3_workflow_id, es_workflow_id, s3_job_id, es_job_id)
#     return s3_job_id, es_job_id 

# %% [markdown]
# ## Running Your Complete Pipeline
# 
# We'll execute the complete pipeline by calling the main function to create all resources and start processing, then monitor the jobs until they complete successfully.

# %%
job_id = main()

print("\n✅ Pipeline setup complete!")
print("📋 Job ID:", job_id)
print("💡 Run the verification block below to monitor job progress and view results")

# %% [markdown]
# ## Monitoring Job Progress and Viewing Results
# 
# The code above starts your image processing pipeline and returns a job ID. Now run the verification block below to monitor the job progress and view the processed results, including any extracted images.
# 
# This verification process will:
# - Poll the job status until completion
# - Retrieve 5 random processed records from the `image-pipeline` index
# - Display any base64-encoded images found in the records
# - Show the complete document structure and metadata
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
# ### Image Processing Results
# 
# After processing the S3 documents, the pipeline creates an `image-pipeline` index containing extracted images and their AI-generated descriptions. The image below shows an example of the processed data structure, including both the base64-encoded images and their corresponding text descriptions generated by the image enrichment workflow.

# [[IMG:CUSTOMER_SUPPORT_INDEX]]  # Image disabled - use --include-images to enable

# %% [markdown]
# ## RAG Query Demonstration
# 
# Now that your hybrid knowledge base is ready, we'll demonstrate how to query it using RAG (Retrieval-Augmented Generation). This is where you'll see how the system can answer complex questions by pulling relevant information from both your S3 documents and Elasticsearch records.
# 
# ### OpenAI API Key Required
# 
# For the RAG demonstration, you'll need an OpenAI API key to power the language model that generates answers based on your retrieved documents. Visit https://platform.openai.com/api-keys to sign in or create an account and generate a new API key.
# 
# The demonstration will show cross-source querying, source attribution, and semantic understanding as your hybrid RAG system answers questions by combining information from multiple data sources.

# %% [markdown]
# ### RAG Configuration
# 
# **Instructions**: Paste your OpenAI API key below to enable RAG demonstrations. This key will be used to power the language model that generates answers based on your retrieved documents.

# %%
import os
import json
import base64
from IPython.display import Image, display

# LangChain imports for RAG functionality
from langchain_elasticsearch import ElasticsearchStore
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.tools import tool
from langchain.agents import create_openai_functions_agent, AgentExecutor

print("🤖 Agentic Image-Enhanced RAG Query Demonstration Setup")
print("=" * 60)

if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your-"):
    print("⚠️ OpenAI API key not configured.")
    print("💡 Please set OPENAI_API_KEY in your .env file with your actual OpenAI API key.")
    print("📝 You can get one at: https://platform.openai.com/api-keys")
else:
    print("✅ OpenAI API key configured for RAG demonstrations")

def setup_image_rag_system():
    """Set up the RAG system with Elasticsearch and OpenAI for image processing."""
    try:
        # Initialize OpenAI embeddings
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=OPENAI_API_KEY
        )
        
        # Initialize Elasticsearch vector store for image-pipeline index
        vector_store = ElasticsearchStore(
            es_url=ELASTICSEARCH_HOST,
            index_name="image-pipeline",
            embedding=embeddings,
            es_api_key=ELASTICSEARCH_API_KEY
        )
        
        # Initialize ChatOpenAI
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            openai_api_key=OPENAI_API_KEY,
            temperature=0
        )
        
        print("✅ Agentic Image RAG system components initialized successfully")
        return {
            'vector_store': vector_store,
            'embeddings': embeddings,
            'llm': llm
        }
        
    except Exception as e:
        print(f"❌ Error setting up Agentic Image RAG system: {e}")
        print("💡 Make sure your Elasticsearch and OpenAI credentials are correct")
        return None

def display_image_from_base64(image_base64, record_id):
    """Display a base64 encoded image."""
    try:
        image_data = base64.b64decode(image_base64)
        print(f"🖼️  Image from record {record_id}:")
        display(Image(data=image_data))
        return True
    except Exception as e:
        print(f"❌ Error displaying image from record {record_id}: {e}")
        return False

def create_agentic_rag_tools(rag_components):
    """Create tools for the agentic RAG system."""
    
    @tool
    def search_image_documents(question: str, k: int = 5) -> str:
        """
        Search for documents of type 'Image' only.
        Use this when the user asks about visual content, images, charts, diagrams, graphs, 
        illustrations, pictures, or any visual elements.
        
        Args:
            question: The search query about visual content
            k: Number of documents to retrieve (default 5)
            
        Returns:
            String containing formatted results with image information
        """
        from elasticsearch import Elasticsearch
        
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )
        
        try:
            # Get embeddings for the question
            embeddings = rag_components['embeddings']
            question_embedding = embeddings.embed_query(question)
            
            # Search for Image type documents only
            search_body = {
                "size": k,
                "_source": True,
                "query": {
                    "bool": {
                        "must": [
                            {
                                "term": {
                                    "type": "Image"
                                }
                            },
                            {
                                "script_score": {
                                    "query": {"match_all": {}},
                                    "script": {
                                        "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                                        "params": {
                                            "query_vector": question_embedding
                                        }
                                    }
                                }
                            }
                        ]
                    }
                }
            }
            
            response = es.search(index="image-pipeline", body=search_body)
            
            # Format results for Image type documents
            if response['hits']['hits']:
                results = []
                for i, hit in enumerate(response['hits']['hits'], 1):
                    source = hit['_source']
                    metadata = source.get('metadata', {})
                    
                    result = f"Image Document {i}:\n"
                    result += f"- Filename: {metadata.get('filename', 'N/A')}\n"
                    result += f"- Page: {metadata.get('page_number', 'N/A')}\n"
                    result += f"- Contains base64 image: {'Yes' if metadata.get('image_base64') else 'No'}\n"
                    result += f"- AI Description: {source.get('text', 'No description available')}\n"
                    
                    results.append(result)
                
                return f"Found {len(results)} image documents:\n\n" + "\n---\n".join(results)
            else:
                return f"No Image type documents found for query: '{question}'"
            
        except Exception as e:
            return f"Error searching image documents: {e}"
    
    @tool
    def search_text_documents(question: str, k: int = 5) -> str:
        """
        Search for text-based documents (any type except 'Image'). 
        Use this when the user asks about textual content, written information, 
        specifications, instructions, or general document content.
        
        Args:
            question: The search query about textual content
            k: Number of documents to retrieve (default 5)
            
        Returns:
            String containing formatted results with text information
        """
        from elasticsearch import Elasticsearch
        
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )
        
        try:
            # Get embeddings for the question
            embeddings = rag_components['embeddings']
            question_embedding = embeddings.embed_query(question)
            
            # Search with type exclusion filter and vector similarity
            search_body = {
                "size": k,
                "_source": True,
                "query": {
                    "bool": {
                        "must": [
                            {
                                "script_score": {
                                    "query": {"match_all": {}},
                                    "script": {
                                        "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                                        "params": {
                                            "query_vector": question_embedding
                                        }
                                    }
                                }
                            }
                        ],
                        "must_not": [
                            {
                                "term": {
                                    "type": "Image"
                                }
                            }
                        ]
                    }
                }
            }
            
            response = es.search(index="image-pipeline", body=search_body)
            
            # Format results
            results = []
            for i, hit in enumerate(response['hits']['hits'], 1):
                source = hit['_source']
                metadata = source.get('metadata', {})
                
                result = f"Text Document {i}:\n"
                result += f"- Filename: {metadata.get('filename', 'N/A')}\n"
                result += f"- Page: {metadata.get('page_number', 'N/A')}\n"
                result += f"- Type: {source.get('type', 'Unknown')}\n"
                result += f"- Content: {source.get('text', 'No content available')[:300]}...\n"
                
                results.append(result)
            
            return f"Found {len(results)} text documents:\n\n" + "\n---\n".join(results)
            
        except Exception as e:
            return f"Error searching text documents: {e}"
    
    @tool
    def search_all_documents(question: str, k: int = 5) -> str:
        """
        Search across all document types without filtering. 
        Use this when the user's query is general or when you need comprehensive results 
        from both image and text documents.
        
        Args:
            question: The general search query
            k: Number of documents to retrieve (default 5)
            
        Returns:
            String containing formatted results from all document types
        """
        from elasticsearch import Elasticsearch
        
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )
        
        try:
            # Get embeddings for the question
            embeddings = rag_components['embeddings']
            question_embedding = embeddings.embed_query(question)
            
            # Search all documents with vector similarity
            search_body = {
                "size": k,
                "_source": True,
                "query": {
                    "script_score": {
                        "query": {"match_all": {}},
                        "script": {
                            "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                            "params": {
                                "query_vector": question_embedding
                            }
                        }
                    }
                }
            }
            
            response = es.search(index="image-pipeline", body=search_body)
            
            # Format results
            results = []
            for i, hit in enumerate(response['hits']['hits'], 1):
                source = hit['_source']
                metadata = source.get('metadata', {})
                doc_type = source.get('type', 'Unknown')
                
                result = f"Document {i} (Type: {doc_type}):\n"
                result += f"- Filename: {metadata.get('filename', 'N/A')}\n"
                result += f"- Page: {metadata.get('page_number', 'N/A')}\n"
                
                if doc_type == "Image":
                    result += f"- Visual Content: {'Available' if metadata.get('image_base64') else 'Not available'}\n"
                    result += f"- Description: {source.get('text', 'No description available')}\n"
                else:
                    result += f"- Content: {source.get('text', 'No content available')[:300]}...\n"
                
                results.append(result)
            
            return f"Found {len(results)} documents of various types:\n\n" + "\n---\n".join(results)
            
        except Exception as e:
            return f"Error searching all documents: {e}"
    
    return [search_image_documents, search_text_documents, search_all_documents]

def display_document_content(documents, question_num):
    """Display the actual document content (images and text) used for answering."""
    print(f"\n📄 DOCUMENTS USED FOR QUESTION {question_num}:")
    print("=" * 60)
    
    for i, doc in enumerate(documents, 1):
        source = doc['_source']
        metadata = source.get('metadata', {})
        doc_type = source.get('type', 'Unknown')
        
        print(f"\n📋 Document {i} (Type: {doc_type}):")
        print(f"   📁 File: {metadata.get('filename', 'N/A')}")
        print(f"   📄 Page: {metadata.get('page_number', 'N/A')}")
        
        # Display image if available
        if doc_type == "Image" and metadata.get('image_base64'):
            try:
                print(f"   🖼️  Extracted Image:")
                image_data = base64.b64decode(metadata['image_base64'])
                display(Image(data=image_data))
            except Exception as e:
                print(f"   ❌ Error displaying image: {e}")
        
        # Display text content
        text_content = source.get('text', 'No text content available')
        if text_content and text_content != 'No text content available':
            print(f"   📝 Text Content:")
            print(f"   {text_content}")
        else:
            print(f"   📝 No text content available")
        
        if i < len(documents):
            print("   " + "-" * 50)

def get_documents_for_query(question, rag_components, k=3):
    """Get the actual documents that would be used to answer a query."""
    from elasticsearch import Elasticsearch
    
    es = Elasticsearch(
        ELASTICSEARCH_HOST,
        api_key=ELASTICSEARCH_API_KEY,
        request_timeout=60,
        max_retries=3,
        retry_on_timeout=True
    )
    
    try:
        # Get embeddings for the question
        embeddings = rag_components['embeddings']
        question_embedding = embeddings.embed_query(question)
        
        # Search all documents with vector similarity
        search_body = {
            "size": k,
            "_source": True,
            "query": {
                "script_score": {
                    "query": {"match_all": {}},
                    "script": {
                        "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                        "params": {
                            "query_vector": question_embedding
                        }
                    }
                }
            }
        }
        
        response = es.search(index="image-pipeline", body=search_body)
        return response['hits']['hits']
        
    except Exception as e:
        print(f"❌ Error retrieving documents: {e}")
        return []

def demonstrate_agentic_rag_queries(rag_components):
    """Demonstrate agentic RAG queries that intelligently choose retrieval strategy."""
    llm = rag_components['llm']
    
    print("\n🤖 Agentic RAG Query Demonstrations")
    print("=" * 50)
    print("The agent will intelligently decide whether to search for images, text, or all documents based on your query.")
    
    # Create tools
    tools = create_agentic_rag_tools(rag_components)
    
    # Create agent prompt
    agent_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an intelligent document search agent. You have access to three tools:

1. search_image_documents: Use when users ask about visual content (images, charts, diagrams, graphs, illustrations, pictures, visual elements)
2. search_text_documents: Use when users ask about textual content (written information, specifications, instructions, general text)
3. search_all_documents: Use when the query is general or needs comprehensive results from both types

Analyze the user's question and choose the most appropriate tool(s). After getting search results, provide a comprehensive answer based on the retrieved information.

Always explain which search strategy you chose and why."""),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}")
    ])
    
    # Create agent
    agent = create_openai_functions_agent(llm, tools, agent_prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, max_iterations=3)
    
    # Test queries that require different strategies
    test_queries = [
        {
            "question": "What visual charts or graphs are shown in the documents?",
            "description": "Visual content query - should use image search"
        },
        {
            "question": "What are the written specifications or technical details mentioned?",
            "description": "Text content query - should use text search"
        },
        {
            "question": "Give me an overview of all the content available in the documents",
            "description": "General query - should use comprehensive search"
        },
        {
            "question": "Are there any diagrams showing the product architecture, and what do the technical docs say about it?",
            "description": "Mixed query - might use multiple search strategies"
        }
    ]
    
    for i, query in enumerate(test_queries, 1):
        # Header bar for each question
        print(f"\n{'='*80}")
        print(f"🔍 QUESTION {i}: {query['question']}")
        print(f"{'='*80}")
        print(f"💭 Expected behavior: {query['description']}")
        
        try:
            # Get the documents that will be used for this query
            documents = get_documents_for_query(query['question'], rag_components, k=3)
            
            # Display the documents first
            if documents:
                display_document_content(documents, i)
            else:
                print(f"\n📄 DOCUMENTS USED FOR QUESTION {i}:")
                print("=" * 60)
                print("❌ No documents found for this query")
            
            print(f"\n🤖 AGENT RESPONSE FOR QUESTION {i}:")
            print("=" * 60)
            
            # Let the agent decide and execute
            result = agent_executor.invoke({"input": query['question']})
            print(f"{result['output']}")
            
        except Exception as e:
            print(f"❌ Error processing agentic query: {e}")
            print("💡 This might indicate missing data or configuration issues")

    print(f"\n{'='*80}")
    print("✅ Agentic RAG demonstration completed")
    print("💡 The agent intelligently chose different search strategies based on query type")
    print(f"{'='*80}")

def run_agentic_rag_demonstration():
    """Run the agentic RAG demonstration."""
    print("\n🚀 Starting Agentic Image-Enhanced RAG Demonstration")
    print("=" * 70)
    
    rag_components = setup_image_rag_system()
    
    if rag_components:
        demonstrate_agentic_rag_queries(rag_components)
    else:
        print("❌ Agentic RAG demonstration skipped due to configuration issues")

# Run the demonstration
run_agentic_rag_demonstration()

# %% [markdown]
# ## What You've Accomplished
# 
# **Enterprise Data Integration**: You've learned how to process multiple data formats (PDFs, structured records) in parallel, why consistent processing pipelines matter for unified search, and the value of creating a single searchable knowledge base that spans all your data sources.
# 
# **Unstructured API Capabilities**: You've experienced VLM-powered document partitioning for complex layouts, intelligent chunking that preserves document structure, named entity recognition for enhanced search precision, and unified processing across diverse data sources.
# 
# **RAG System Architecture**: You've built parallel workflow design for scalability and reliability, vector embeddings for semantic similarity search, source attribution in mixed-data query results, and NER-enhanced query understanding and response generation.
# 
# ### Ready to Scale?
# 
# Deploy customer support chatbots with comprehensive knowledge access, build internal search tools that surface information from any source, or create automated content recommendation systems. Add more data sources using additional workflows, implement real-time data synchronization, or scale up for production data volumes with monitoring and alerting.
# 
# ### Try Unstructured Today
# 
# Ready to build your own hybrid RAG system? [Sign up for a free trial](https://unstructured.io/?modal=try-for-free) and start transforming your enterprise data into intelligent, searchable knowledge.
# 
# **Need help getting started?** Contact our team to schedule a demo and see how Unstructured can solve your specific data challenges.
