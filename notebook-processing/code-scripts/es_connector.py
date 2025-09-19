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

# Create Elasticsearch destination connector
destination_id = create_elasticsearch_destination_connector()

if destination_id:
    print(f"🔍 Elasticsearch destination connector ready to store processed images and descriptions")
    print(f"📊 Index: image-pipeline at {ELASTICSEARCH_HOST}")
else:
    print("❌ Failed to create Elasticsearch destination connector - check your credentials and host configuration") 