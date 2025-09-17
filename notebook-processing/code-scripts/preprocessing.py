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
        
        image_index = "image-pipeline"
        print(f"🔍 Checking {image_index} index...")
        
        if es.indices.exists(index=image_index):
            print(f"🗑️ Deleting existing {image_index} index for fresh run...")
            es.indices.delete(index=image_index)
        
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
