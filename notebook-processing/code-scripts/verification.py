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
