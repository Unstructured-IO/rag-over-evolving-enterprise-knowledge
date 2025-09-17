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
