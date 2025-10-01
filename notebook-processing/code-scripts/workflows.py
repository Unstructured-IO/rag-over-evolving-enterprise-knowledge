def create_image_workflow_nodes():
    """Create workflow nodes for document processing pipeline."""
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

    return (partitioner_workflow_node, chunker_node)

def create_single_workflow(s3_source_id, destination_id):
    """Create a single workflow for S3 document processing."""
    try:
        partitioner_node, chunker_node = create_image_workflow_nodes()

        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            s3_workflow = CreateWorkflow(
                name=f"S3-Document-Processing-Workflow_{int(time.time())}",
                source_id=s3_source_id,
                destination_id=destination_id,
                workflow_type=WorkflowType.CUSTOM,
                workflow_nodes=[
                    partitioner_node,
                    chunker_node
                ]
            )

            s3_response = client.workflows.create_workflow(
                request=CreateWorkflowRequest(
                    create_workflow=s3_workflow
                )
            )

        s3_workflow_id = s3_response.workflow_information.id
        print(f"✅ Created S3 document processing workflow: {s3_workflow_id}")

        return s3_workflow_id

    except Exception as e:
        print(f"❌ Error creating document processing workflow: {e}")
        return None
