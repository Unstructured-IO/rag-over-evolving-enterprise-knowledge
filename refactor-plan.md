Look at notebook-processing/README.md to understand our methods for modifying hybrid_rag_pipeline_enriched.ipynb. 

We are going to do a refactor of the pipeline in our notebook. Here's what will change:

The elasticsearch source connector will no longer be used, however the s3 source connector and elasticsearch destination connector will still be used. we will no longer have a parallel workflow, just a single workflow. 

Since we won't be using the elasticsource input data, we don't need the preprocessing step where we generate the data. 

remove the ES source connector creation entirely. I'm pretty sure it's safe to remove steps 0 and 1.

I want you to comment out the section of code where we load anything from zip files. we will create zip files later, but for now we will connect to our s3 source connector and use the data that's already in that bucket. 

for the code being used in our pipeline (see: notebook-processing/code-scripts), we are changing the nodes used. Here's what's changing:
We don't need the NER node
We don't need the chunker node
We will still generate embeddings using the embeddings node. that should go at the end before the destination connector. 
Here's two nodes we will be using. The way they are written below follows the current documentation, so don't modify them. 

"""
image_description_enrichment_workflow_node = WorkflowNode(
    name="Enrichment",
    subtype="openai_image_description",
    type="prompter",
    settings={}
)
"""

"""
fast_partitioner_workflow_node = WorkflowNode(
    name="Partitioner",
    subtype="unstructured_api",
    type="partition",
    settings={
        "strategy": "hi_res",
        "exclude_elements": [
            "NarrativeText",
            "ListItem",
            "Title",
            "Address",
            "Table",
            "PageBreak",
            "Header",
            "Footer",
            "UncategorizedText",
            "Formula",
            "EmailAddress",
        ],
        "extract_image_block_types": [
            "image",
        ],
    }
)
"""

Here's the name of the elasticsearch index and the security controls we will use for it:
index-name: image-pipeline

{
  "sales-records-full-access": {
    "cluster": [
      "monitor"
    ],
    "indices": [
      {
        "names": [
          "image-pipeline"
        ],
        "privileges": [
          "create_index",
          "delete_index",
          "manage",
          "write",
          "read",
          "view_index_metadata",
          "monitor"
        ],
        "allow_restricted_indices": false
      }
    ],
    "applications": [],
    "run_as": [],
    "metadata": {},
    "transient_metadata": {
      "enabled": true
    }
  }
}

Here's information about the environment variables for elasticsearch
# ===================================================================
# PIPELINE DATA SOURCES
# ===================================================================
S3_SOURCE_BUCKET=example-data-bose-headphones
ELASTICSEARCH_INDEX=image-pipeline

The only thing we want to do for verification is pull 5 random records from the elasticsearch output index and prettyprint them. Keep the verify_customer_support_results function but simplify it to meet my request

comment out the rag section of the notebook for now, but don't delete the code. 

we dont need other texts.

For now lets only minimally edit the markdown yaml. 

look through all the code and make sure that the cascading affects of our changes are incorporated into our workflow functions. remember that existing code works according to the documentation, so if you make changes, try to preserve the existing code. 

you will need ot update our workflow with the new function names. Make sure this is reflected across the different files. 