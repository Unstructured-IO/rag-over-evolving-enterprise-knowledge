Embedder node
An Embedder node has a type of embed.
Learn about the available embedding providers and models.
Python SDK


Copy
embedder_workflow_node = WorkflowNode(
    name="Embedder",
    subtype="<subtype>",
    type="embed",
    settings={
        "model_name": "<model-name>"             
    }
)
curl, Postman

Allowed values for subtype and model_name include:
"subtype": "azure_openai"
"model_name": "text-embedding-3-small"
"model_name": "text-embedding-3-large"
"model_name": "text-embedding-ada-002"
"subtype": "bedrock"
"model_name": "amazon.titan-embed-text-v2:0"
"model_name": "amazon.titan-embed-text-v1"
"model_name": "amazon.titan-embed-image-v1"
"model_name": "cohere.embed-english-v3"
"model_name": "cohere.embed-multilingual-v3"
"subtype": "togetherai"
"model_name": "togethercomputer/m2-bert-80M-32k-retrieval"
"subtype": "voyageai"
"model_name": "voyage-3"
"model_name": "voyage-3-large"
"model_name": "voyage-3-lite"
"model_name": "voyage-code-3"
"model_name": "voyage-finance-2"
"model_name": "voyage-law-2"
"model_name": "voyage-code-2"
"model_name": "voyage-multimodal-3"