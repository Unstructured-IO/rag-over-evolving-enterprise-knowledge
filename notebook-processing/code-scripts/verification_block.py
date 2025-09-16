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