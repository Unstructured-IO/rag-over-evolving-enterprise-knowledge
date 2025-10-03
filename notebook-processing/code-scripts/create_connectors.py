# Step 2: Create S3 source connector
print("\n🔗 Step 2: Creating S3 source connector")
print("-" * 50)

s3_source_id = create_s3_source_connector()

if s3_source_id:
    # Step 3: Create MongoDB destination connector
    print("\n🎯 Step 3: Creating MongoDB destination connector")
    print("-" * 50)
        
    destination_id = create_mongodb_destination_connector()
        
    if destination_id:
        print("✅ Connectors created successfully")
    else:
        print("❌ Failed to create MongoDB destination connector")
else:
    print("❌ Failed to create S3 source connector")
    destination_id = None

