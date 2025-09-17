import os

def print_pipeline_summary(workflow_id, job_id):
    """Print pipeline summary for image processing workflow."""
    print("\n" + "=" * 80)
    print("📊 IMAGE PROCESSING PIPELINE SUMMARY")
    print("=" * 80)
    print(f"📁 S3 Source (PDFs): {S3_SOURCE_BUCKET}")
    print(f"📤 Elasticsearch Destination: {ELASTICSEARCH_HOST}/image-pipeline")
    print(f"")
    print(f"⚙️ Image Processing Workflow ID: {workflow_id}")
    print(f"🚀 Image Processing Job ID: {job_id}")
    print()
    print("💡 Monitor job progress at: https://platform.unstructured.io")
    print("=" * 80)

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
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )

        index_name = "image-pipeline"

        if not es.indices.exists(index=index_name):
            print(f"❌ Index '{index_name}' does not exist. Workflow may not have written results yet.")
            return

        count_response = es.count(index=index_name)
        total_docs = count_response['count']
        print(f"📊 Total processed documents: {total_docs}")

        if total_docs == 0:
            print("⏳ No documents found yet. Workflow may still be processing or index is empty.")
            print("💡 Check the Unstructured dashboard for job status.")
            return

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

        sample_response = es.search(
            index=index_name,
            body={
                "size": 5,
                "_source": True,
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

        for i, hit in enumerate(sample_response['hits']['hits'], 1):
            print(f"\n{'='*20} IMAGE RECORD {i} {'='*20}")
            record = hit['_source']

            image_displayed = False
            if 'metadata' in record and 'image_base64' in record['metadata']:
                image_base64 = record['metadata']['image_base64']
                if image_base64:
                    print(f"🖼️  Extracted image:")
                    try:
                        image_data = base64.b64decode(image_base64)
                        display(Image(data=image_data))
                        print(f"✅ Successfully displayed extracted image from record {i}")
                        image_displayed = True
                    except Exception as e:
                        print(f"❌ Error displaying extracted image from record {i}: {e}")

            if not image_displayed:
                print("❌ No base64 image found in metadata")

            if 'text' in record and record['text']:
                print(f"\n🤖 Image description:")
                print("-" * 40)
                print(record['text'])
                print("-" * 40)
            else:
                print("❌ No image description found in 'text' field")

            print(f"\n📋 Document metadata:")
            metadata = record.get('metadata', {})
            print(f"   📄 Filename: {metadata.get('filename', 'N/A')}")
            print(f"   📖 Page: {metadata.get('page_number', 'N/A')}")
            print(f"   🆔 Element ID: {record.get('element_id', 'N/A')}")
            print(f"   📝 Type: {record.get('type', 'N/A')}")

            print(f"\n📋 Full Record Structure:")
            # Create a copy of the record for printing with cleaned up fields
            print_record = record.copy()
            
            # Replace embeddings with placeholder
            if 'embeddings' in print_record:
                print_record['embeddings'] = "[...]"
            
            # Replace base64 image data with placeholder
            if 'metadata' in print_record and isinstance(print_record['metadata'], dict):
                print_metadata = print_record['metadata'].copy()
                if 'image_base64' in print_metadata:
                    print_metadata['image_base64'] = "..."
                print_record['metadata'] = print_metadata
            
            pprint.pprint(print_record, depth=6, compact=False, sort_dicts=False)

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

def run_verification_with_images(job_id):
    """
    Legacy wrapper function - now just calls verify_customer_support_results with job_id.
    Use verify_customer_support_results(job_id) directly instead.
    """
    verify_customer_support_results(job_id)
