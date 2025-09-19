# Step 1: Elasticsearch preprocessing
print("🚀 Starting Image Processing Pipeline")
print("\n🔧 Step 1: Elasticsearch preprocessing")
print("-" * 50)

if not run_elasticsearch_preprocessing():
    print("❌ Failed to complete Elasticsearch preprocessing")
else:
    print("\n🔗 Step 2: Creating S3 source connector")
    print("-" * 50)
    
    s3_source_id = create_s3_source_connector()
    if s3_source_id:
        print("\n🎯 Step 3: Creating Elasticsearch destination connector")
        print("-" * 50)
        
        destination_id = create_elasticsearch_destination_connector()
        if destination_id:
            print("\n⚙️ Step 4: Creating image processing workflow")
            print("-" * 50)
            
            workflow_id = create_single_workflow(s3_source_id, destination_id)
            
            if workflow_id:
                print("\n🚀 Step 5: Running workflow")
                print("-" * 50)
                
                job_id = run_workflow(workflow_id, "S3 Image Processing")
                if job_id:
                    print_pipeline_summary(workflow_id, job_id)
                else:
                    print("❌ Failed to start image processing workflow")
            else:
                print("❌ Failed to create image processing workflow")
        else:
            print("❌ Failed to create destination connector")
    else:
        print("❌ Failed to create S3 source connector") 