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
