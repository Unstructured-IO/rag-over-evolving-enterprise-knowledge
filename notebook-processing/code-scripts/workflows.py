def create_image_workflow_nodes():
    """Create workflow nodes for image processing pipeline."""
    fast_partitioner_workflow_node = WorkflowNode(
        name="Partitioner",
        subtype="unstructured_api",
        type="partition",
        settings={
            "strategy": "hi_res",
            "exclude_elements": [
                "Address",
                "PageBreak",
                "Formula",
                "EmailAddress",
                "PageNumber"
            ],
            "extract_image_block_types": [
                "image",
            ],
        }
    )

    image_description_enrichment_workflow_node = WorkflowNode(
        name="Enrichment",
        subtype="openai_image_description",
        type="prompter",
        settings={}
    )

    chunker_node = WorkflowNode(
        name="Chunker",
        subtype="chunk_by_character",
        type="chunk",
        settings={
            "include_orig_elements": True,
            "max_characters": 1500,
            "new_after_n_chars": 1200,
            "overlap": 100
        }
    )

    embedder_node = WorkflowNode(
        name="Embedder_Node",
        subtype="openai",
        type="embed",
        settings={
            "model_name": "text-embedding-3-small"
        }
    )

    return fast_partitioner_workflow_node, image_description_enrichment_workflow_node, chunker_node, embedder_node

def create_single_workflow(s3_source_id, destination_id):
    """Create a single workflow for S3 image processing."""
    try:
        fast_partitioner_node, image_enrichment_node, chunker_node, embedder_node = create_image_workflow_nodes()

        with UnstructuredClient(api_key_auth=UNSTRUCTURED_API_KEY) as client:
            s3_workflow = CreateWorkflow(
                name=f"S3-Image-Processing-Workflow_{int(time.time())}",
                source_id=s3_source_id,
                destination_id=destination_id,
                workflow_type=WorkflowType.CUSTOM,
                workflow_nodes=[
                    fast_partitioner_node,
                    image_enrichment_node,
                    chunker_node,
                    embedder_node
                ]
            )

            s3_response = client.workflows.create_workflow(
                request=CreateWorkflowRequest(
                    create_workflow=s3_workflow
                )
            )

        s3_workflow_id = s3_response.workflow_information.id
        print(f"✅ Created S3 image processing workflow: {s3_workflow_id}")

        return s3_workflow_id

    except Exception as e:
        print(f"❌ Error creating image processing workflow: {e}")
        return None
