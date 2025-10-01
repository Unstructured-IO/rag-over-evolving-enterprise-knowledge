# Step 1: MongoDB preprocessing
print("🚀 Starting Newsletter Document Processing Pipeline")
print("\n🔧 Step 1: MongoDB preprocessing")
print("-" * 50)

if not run_mongodb_preprocessing():
    print("❌ Failed to complete MongoDB preprocessing")
else:
    print("\n🔗 Step 2: Creating S3 source connector")
    print("-" * 50)
    
    s3_source_id = create_s3_source_connector()
    if s3_source_id:
        print("\n🎯 Step 3: Creating MongoDB destination connector")
        print("-" * 50)
        
        destination_id = create_mongodb_destination_connector()
        if destination_id:
            print("\n⚙️ Step 4: Creating document processing workflow")
            print("-" * 50)
            
            # Create workflow nodes inline
            try:
                # High-res partitioner for detailed document processing
                partitioner_workflow_node = WorkflowNode(
                    name="Partitioner",
                    subtype="unstructured_api",
                    type="partition",
                    settings={
                        "strategy": "hi_res",
                        "include_page_breaks": True,
                        "pdf_infer_table_structure": True,
                        "exclude_elements": [
                            "Address",
                            "PageBreak",
                            "Formula",
                            "EmailAddress",
                            "PageNumber",
                            "Image"
                        ]
                    }
                )

                # Chunk by page - keeps page boundaries intact
                chunker_node = WorkflowNode(
                    name="Chunker",
                    subtype="chunk_by_page",
                    type="chunk",
                    settings={
                        "include_orig_elements": False,
                        "max_characters": 6000  # Maximum 6k characters per chunk
                    }
                )

                # Create the workflow
                with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
                    s3_workflow = CreateWorkflow(
                        name=f"S3-Document-Processing-Workflow_{int(time.time())}",
                        source_id=s3_source_id,
                        destination_id=destination_id,
                        workflow_type=WorkflowType.CUSTOM,
                        workflow_nodes=[
                            partitioner_workflow_node,
                            chunker_node
                        ]
                    )

                    s3_response = client.workflows.create_workflow(
                        request=CreateWorkflowRequest(
                            create_workflow=s3_workflow
                        )
                    )

                workflow_id = s3_response.workflow_information.id
                print(f"✅ Created S3 document processing workflow: {workflow_id}")

            except Exception as e:
                print(f"❌ Error creating document processing workflow: {e}")
                workflow_id = None
            
            if workflow_id:
                print("\n🚀 Step 5: Running workflow")
                print("-" * 50)
                
                # Run the workflow inline
                try:
                    with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
                        response = client.workflows.run_workflow(
                            request={"workflow_id": workflow_id}
                        )
                    
                    job_id = response.job_information.id
                    print(f"✅ Started S3 Document Processing job: {job_id}")
                    
                except Exception as e:
                    print(f"❌ Error running S3 Document Processing workflow: {e}")
                    job_id = None
                
                if job_id:
                    print_pipeline_summary(workflow_id, job_id)
                else:
                    print("❌ Failed to start document processing workflow")
            else:
                print("❌ Failed to create document processing workflow")
        else:
            print("❌ Failed to create destination connector")
    else:
        print("❌ Failed to create S3 source connector") 