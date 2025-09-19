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

        # Get document type statistics
        type_stats_response = es.search(
            index=index_name,
            body={
                "size": 0,
                "aggs": {
                    "document_types": {
                        "terms": {
                            "field": "type",
                            "size": 20
                        }
                    }
                }
            }
        )
        
        print(f"\n📊 Document Type Statistics:")
        print("-" * 40)
        for bucket in type_stats_response['aggregations']['document_types']['buckets']:
            doc_type = bucket['key']
            count = bucket['doc_count']
            print(f"  {doc_type}: {count} documents")
        print("-" * 40)

        # Check for documents with orig_elements (composite elements with images)
        composite_with_images_response = es.count(
            index=index_name,
            body={
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"type": "CompositeElement"}},
                            {"exists": {"field": "metadata.orig_elements"}}
                        ]
                    }
                }
            }
        )
        composite_docs = composite_with_images_response['count']
        print(f"🔗 CompositeElement documents with orig_elements: {composite_docs}")

        print(f"\n📋 Retrieving 5 random CompositeElement records with orig_elements:")
        print("=" * 60)

        # Now search for CompositeElement documents instead of Image documents
        sample_response = es.search(
            index=index_name,
            body={
                "size": 5,
                "_source": True,
                "query": {
                    "function_score": {
                        "query": {
                            "bool": {
                                "must": [
                                    {"term": {"type": "CompositeElement"}},
                                    {"exists": {"field": "metadata.orig_elements"}}
                                ]
                            }
                        },
                        "random_score": {}
                    }
                }
            }
        )

        if not sample_response['hits']['hits']:
            print("❌ No CompositeElement documents with orig_elements found.")
            return

        for i, hit in enumerate(sample_response['hits']['hits'], 1):
            print(f"\n{'='*20} COMPOSITE RECORD {i} {'='*20}")
            record = hit['_source']

            # Look for images in orig_elements
            orig_elements = record.get('metadata', {}).get('orig_elements', [])
            images_found = []
            
            # Handle the case where orig_elements is stored as a JSON string or compressed data
            if isinstance(orig_elements, str):
                try:
                    import json
                    # First try to parse as plain JSON
                    orig_elements = json.loads(orig_elements)
                except json.JSONDecodeError:
                    try:
                        # If that fails, try to decompress first (looks like base64 + compression)
                        import base64
                        import zlib
                        compressed_data = base64.b64decode(orig_elements)
                        decompressed_data = zlib.decompress(compressed_data)
                        orig_elements = json.loads(decompressed_data.decode('utf-8'))
                    except Exception:
                        # If all else fails, skip this document's images
                        orig_elements = []
            
            # Ensure orig_elements is a list
            if not isinstance(orig_elements, list):
                print(f"⚠️  Warning: orig_elements is not a list, it's {type(orig_elements)}")
                orig_elements = []
            
            for element in orig_elements:
                # Ensure element is a dictionary before calling .get()
                if isinstance(element, dict) and element.get('type') == 'Image' and element.get('metadata', {}).get('image_base64'):
                    images_found.append(element)

            # Display images from orig_elements
            if images_found:
                print(f"🖼️  Found {len(images_found)} image(s) in orig_elements:")
                for j, image_element in enumerate(images_found, 1):
                    try:
                        if not isinstance(image_element, dict):
                            print(f"❌ Error: image_element {j} is not a dictionary: {type(image_element)}")
                            continue
                            
                        image_base64 = image_element['metadata']['image_base64']
                        image_data = base64.b64decode(image_base64)
                        filename = image_element.get('metadata', {}).get('filename', 'document')
                        print(f"  Image {j} from {filename}:")
                        display(Image(data=image_data))
                    except Exception as e:
                        print(f"❌ Error displaying image {j}: {e}")
            else:
                print("❌ No images found in orig_elements")

            # Display composite text content
            if 'text' in record and record['text']:
                print(f"\n🤖 Composite text description:")
                print("-" * 40)
                print(record['text'])
                print("-" * 40)
            else:
                print("❌ No composite text description found")

            print(f"\n📋 Document metadata:")
            metadata = record.get('metadata', {})
            print(f"   📄 Filename: {metadata.get('filename', 'N/A')}")
            print(f"   📖 Page: {metadata.get('page_number', 'N/A')}")
            print(f"   🆔 Element ID: {record.get('element_id', 'N/A')}")
            print(f"   📝 Type: {record.get('type', 'N/A')}")
            print(f"   🔗 Orig Elements Count: {len(orig_elements)}")

            print(f"\n📋 Full Record Structure:")
            # Create a copy of the record for printing with cleaned up fields
            print_record = record.copy()

            # Replace embeddings with placeholder
            if 'embeddings' in print_record:
                print_record['embeddings'] = "[...]"

            # Replace base64 image data in orig_elements with placeholder
            if 'metadata' in print_record and isinstance(print_record['metadata'], dict):
                print_metadata = print_record['metadata'].copy()
                if 'orig_elements' in print_metadata:
                    cleaned_orig_elements = []
                    for element in print_metadata['orig_elements']:
                        if isinstance(element, dict):
                            clean_element = element.copy()
                            if 'metadata' in clean_element and 'image_base64' in clean_element['metadata']:
                                clean_element['metadata'] = clean_element['metadata'].copy()
                                clean_element['metadata']['image_base64'] = "..."
                            cleaned_orig_elements.append(clean_element)
                        else:
                            # If element is not a dict, just include it as-is
                            cleaned_orig_elements.append(element)
                    print_metadata['orig_elements'] = cleaned_orig_elements
                print_record['metadata'] = print_metadata

            pprint.pprint(print_record, depth=6, compact=False, sort_dicts=False)

        print(f"\n" + "=" * 70)
        print("🎉 IMAGE-PIPELINE VERIFICATION COMPLETE")
        print("=" * 70)
        print("✅ Index exists and contains processed documents")
        print(f"✅ Found {composite_docs} CompositeElement documents with orig_elements")
        print("✅ Random CompositeElement sample retrieved successfully")
        print("🖼️  Extracted base64 images displayed from orig_elements where available")
        print("🤖 Composite text descriptions shown")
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
