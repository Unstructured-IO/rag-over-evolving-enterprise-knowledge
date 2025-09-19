import os
import json
import base64
from IPython.display import Image, display

# LangChain imports for RAG functionality
from langchain_elasticsearch import ElasticsearchStore
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.tools import tool
from langchain.agents import create_openai_functions_agent, AgentExecutor

# Environment variables are expected to be available in the global scope
# (defined earlier in the notebook/script)

print("🤖 Agentic Image-Enhanced RAG Query Demonstration Setup")
print("=" * 60)

if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your-"):
    print("⚠️ OpenAI API key not configured.")
    print("💡 Please set OPENAI_API_KEY in your .env file with your actual OpenAI API key.")
    print("📝 You can get one at: https://platform.openai.com/api-keys")
else:
    print("✅ OpenAI API key configured for RAG demonstrations")

def setup_image_rag_system():
    """Set up the RAG system with Elasticsearch and OpenAI for image processing."""
    try:
        # Initialize OpenAI embeddings
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=OPENAI_API_KEY
        )
        
        # Initialize Elasticsearch vector store for image-pipeline index
        vector_store = ElasticsearchStore(
            es_url=ELASTICSEARCH_HOST,
            index_name="image-pipeline",
            embedding=embeddings,
            es_api_key=ELASTICSEARCH_API_KEY
        )
        
        # Initialize ChatOpenAI
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            openai_api_key=OPENAI_API_KEY,
            temperature=0
        )
        
        print("✅ Agentic Image RAG system components initialized successfully")
        return {
            'vector_store': vector_store,
            'embeddings': embeddings,
            'llm': llm
        }
        
    except Exception as e:
        print(f"❌ Error setting up Agentic Image RAG system: {e}")
        print("💡 Make sure your Elasticsearch and OpenAI credentials are correct")
        return None

def display_image_from_base64(image_base64, record_id):
    """Display a base64 encoded image."""
    try:
        image_data = base64.b64decode(image_base64)
        print(f"🖼️  Image from record {record_id}:")
        display(Image(data=image_data))
        return True
    except Exception as e:
        print(f"❌ Error displaying image from record {record_id}: {e}")
        return False

def create_agentic_rag_tools(rag_components):
    """Create tools for the agentic RAG system."""
    
    @tool
    def search_image_documents(question: str, k: int = 5) -> str:
        """
        Search for CompositeElement documents containing images in orig_elements.
        Use this when the user asks about visual content, images, charts, diagrams, graphs, 
        illustrations, pictures, or any visual elements.
        
        Args:
            question: The search query about visual content
            k: Number of documents to retrieve (default 5)
            
        Returns:
            String containing formatted results with image information
        """
        from elasticsearch import Elasticsearch
        
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )
        
        try:
            # Get embeddings for the question
            embeddings = rag_components['embeddings']
            question_embedding = embeddings.embed_query(question)
            
            # Search for CompositeElement documents with orig_elements containing images
            search_body = {
                "size": k,
                "_source": True,
                "query": {
                    "bool": {
                        "must": [
                            {
                                "term": {
                                    "type": "CompositeElement"
                                }
                            },
                            {
                                "exists": {
                                    "field": "metadata.orig_elements"
                                }
                            },
                            {
                                "script_score": {
                                    "query": {"match_all": {}},
                                    "script": {
                                        "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                                        "params": {
                                            "query_vector": question_embedding
                                        }
                                    }
                                }
                            }
                        ]
                    }
                }
            }
            
            response = es.search(index="image-pipeline", body=search_body)
            
            # Format results for CompositeElement documents with images
            if response['hits']['hits']:
                results = []
                for i, hit in enumerate(response['hits']['hits'], 1):
                    source = hit['_source']
                    metadata = source.get('metadata', {})
                    orig_elements = metadata.get('orig_elements', [])
                    
                    # Count images in orig_elements
                    image_count = sum(1 for elem in orig_elements if elem.get('type') == 'Image')
                    
                    if image_count > 0:  # Only include documents that actually contain images
                        result = f"Composite Document {i} (contains {image_count} image(s)):\n"
                        result += f"- Filename: {metadata.get('filename', 'N/A')}\n"
                        result += f"- Page: {metadata.get('page_number', 'N/A')}\n"
                        result += f"- Total orig_elements: {len(orig_elements)}\n"
                        result += f"- Composite Description: {source.get('text', 'No description available')}\n"
                        
                        results.append(result)
                
                if results:
                    return f"Found {len(results)} composite documents with images:\n\n" + "\n---\n".join(results)
                else:
                    return f"No composite documents with images found for query: '{question}'"
            else:
                return f"No CompositeElement documents found for query: '{question}'"
            
        except Exception as e:
            return f"Error searching image documents: {e}"
    
    @tool
    def search_text_documents(question: str, k: int = 5) -> str:
        """
        Search for text-based documents (any type except 'Image'). 
        Use this when the user asks about textual content, written information, 
        specifications, instructions, or general document content.
        
        Args:
            question: The search query about textual content
            k: Number of documents to retrieve (default 5)
            
        Returns:
            String containing formatted results with text information
        """
        from elasticsearch import Elasticsearch
        
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )
        
        try:
            # Get embeddings for the question
            embeddings = rag_components['embeddings']
            question_embedding = embeddings.embed_query(question)
            
            # Search with type exclusion filter and vector similarity
            search_body = {
                "size": k,
                "_source": True,
                "query": {
                    "bool": {
                        "must": [
                            {
                                "script_score": {
                                    "query": {"match_all": {}},
                                    "script": {
                                        "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                                        "params": {
                                            "query_vector": question_embedding
                                        }
                                    }
                                }
                            }
                        ],
                        "must_not": [
                            {
                                "term": {
                                    "type": "Image"
                                }
                            }
                        ]
                    }
                }
            }
            
            response = es.search(index="image-pipeline", body=search_body)
            
            # Format results
            results = []
            for i, hit in enumerate(response['hits']['hits'], 1):
                source = hit['_source']
                metadata = source.get('metadata', {})
                
                result = f"Text Document {i}:\n"
                result += f"- Filename: {metadata.get('filename', 'N/A')}\n"
                result += f"- Page: {metadata.get('page_number', 'N/A')}\n"
                result += f"- Type: {source.get('type', 'Unknown')}\n"
                result += f"- Content: {source.get('text', 'No content available')[:300]}...\n"
                
                results.append(result)
            
            return f"Found {len(results)} text documents:\n\n" + "\n---\n".join(results)
            
        except Exception as e:
            return f"Error searching text documents: {e}"
    
    @tool
    def search_all_documents(question: str, k: int = 5) -> str:
        """
        Search across all document types without filtering. 
        Use this when the user's query is general or when you need comprehensive results 
        from both image and text documents.
        
        Args:
            question: The general search query
            k: Number of documents to retrieve (default 5)
            
        Returns:
            String containing formatted results from all document types
        """
        from elasticsearch import Elasticsearch
        
        es = Elasticsearch(
            ELASTICSEARCH_HOST,
            api_key=ELASTICSEARCH_API_KEY,
            request_timeout=60,
            max_retries=3,
            retry_on_timeout=True
        )
        
        try:
            # Get embeddings for the question
            embeddings = rag_components['embeddings']
            question_embedding = embeddings.embed_query(question)
            
            # Search all documents with vector similarity
            search_body = {
                "size": k,
                "_source": True,
                "query": {
                    "script_score": {
                        "query": {"match_all": {}},
                        "script": {
                            "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                            "params": {
                                "query_vector": question_embedding
                            }
                        }
                    }
                }
            }
            
            response = es.search(index="image-pipeline", body=search_body)
            
            # Format results
            results = []
            for i, hit in enumerate(response['hits']['hits'], 1):
                source = hit['_source']
                metadata = source.get('metadata', {})
                doc_type = source.get('type', 'Unknown')
                
                result = f"Document {i} (Type: {doc_type}):\n"
                result += f"- Filename: {metadata.get('filename', 'N/A')}\n"
                result += f"- Page: {metadata.get('page_number', 'N/A')}\n"
                
                if doc_type == "Image":
                    result += f"- Visual Content: {'Available' if metadata.get('image_base64') else 'Not available'}\n"
                    result += f"- Description: {source.get('text', 'No description available')}\n"
                else:
                    result += f"- Content: {source.get('text', 'No content available')[:300]}...\n"
                
                results.append(result)
            
            return f"Found {len(results)} documents of various types:\n\n" + "\n---\n".join(results)
            
        except Exception as e:
            return f"Error searching all documents: {e}"
    
    return [search_image_documents, search_text_documents, search_all_documents]

def display_document_content(documents, question_num):
    """Display the actual document content (images and text) used for answering."""
    from PIL import Image as PILImage
    import io
    from IPython.display import HTML
    
    images = []
    texts = []
    

    # Collect all images and texts from documents
    for doc in documents:
        # Handle the case where doc might be a string instead of a dict
        if isinstance(doc, str):
            print(f"⚠️ Warning: Expected document dict but got string: {doc[:100]}...")
            continue
            
        if not isinstance(doc, dict) or '_source' not in doc:
            print(f"⚠️ Warning: Document missing _source field: {type(doc)} - {doc}")
            continue
            
        source = doc['_source']
        metadata = source.get('metadata', {})
        doc_type = source.get('type', 'Unknown')
        
        # Handle CompositeElement documents with orig_elements
        if doc_type == "CompositeElement":
            orig_elements = metadata.get('orig_elements', [])
            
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
                print(f"⚠️ Warning: orig_elements is not a list, it's {type(orig_elements)}")
                orig_elements = []
            
            # Look for images in orig_elements
            for element in orig_elements:
                # Ensure element is a dictionary before calling .get()
                if not isinstance(element, dict):
                    print(f"⚠️ Warning: element is not a dict, it's {type(element)}: {element}")
                    continue
                    
                if element.get('type') == 'Image' and element.get('metadata', {}).get('image_base64'):
                    try:
                        image_data = base64.b64decode(element['metadata']['image_base64'])
                        filename = element.get('metadata', {}).get('filename', 'document')
                        images.append((image_data, filename))
                    except Exception as e:
                        print(f"❌ Error processing image from orig_elements: {e}")
            
            # Use composite text content
            text_content = source.get('text', '')
            if text_content:
                texts.append(text_content)
        
        # Handle legacy Image documents (if any still exist)
        elif doc_type == "Image" and metadata.get('image_base64'):
            try:
                image_data = base64.b64decode(metadata['image_base64'])
                filename = metadata.get('filename', 'document')
                images.append((image_data, filename))
            except Exception as e:
                print(f"❌ Error processing direct image: {e}")
            
            # Use image text content
            text_content = source.get('text', '')
            if text_content:
                texts.append(text_content)
        
        # Handle other document types
        else:
            text_content = source.get('text', '')
            if text_content:
                texts.append(text_content)
    
    # Display images in a grid if multiple, single if one
    if images:
        if len(images) == 1:
            print(f"🖼️  Image from {images[0][1]}:")
            display(Image(data=images[0][0]))
        else:
            print(f"🖼️  Images ({len(images)} found):")
            # Create HTML grid for multiple images
            html_content = '<div style="display: flex; flex-wrap: wrap; gap: 10px; margin: 10px 0;">'
            for i, (image_data, filename) in enumerate(images):
                try:
                    # Convert to PIL Image to resize
                    pil_img = PILImage.open(io.BytesIO(image_data))
                    # Resize to max 300px width while maintaining aspect ratio
                    if pil_img.width > 300:
                        ratio = 300 / pil_img.width
                        new_height = int(pil_img.height * ratio)
                        pil_img = pil_img.resize((300, new_height), PILImage.Resampling.LANCZOS)
                    
                    # Convert back to base64
                    buffer = io.BytesIO()
                    pil_img.save(buffer, format='PNG')
                    img_base64 = base64.b64encode(buffer.getvalue()).decode()
                    
                    html_content += f'''
                    <div style="text-align: center; margin: 5px;">
                        <img src="data:image/png;base64,{img_base64}" style="max-width: 300px; border: 1px solid #ddd; border-radius: 4px;">
                        <div style="font-size: 12px; color: #666; margin-top: 5px;">{filename}</div>
                    </div>
                    '''
                except Exception as e:
                    html_content += f'<div style="color: red;">Error loading image from {filename}</div>'
            
            html_content += '</div>'
            display(HTML(html_content))
    
    # Display text content
    if texts:
        print(f"📝 Text content:")
        for text in texts:
            print(f"• {text}")
            print()

def get_documents_for_query(question, rag_components, k=3):
    """Get the actual documents that would be used to answer a query."""
    from elasticsearch import Elasticsearch
    
    es = Elasticsearch(
        ELASTICSEARCH_HOST,
        api_key=ELASTICSEARCH_API_KEY,
        request_timeout=60,
        max_retries=3,
        retry_on_timeout=True
    )
    
    try:
        # Get embeddings for the question
        embeddings = rag_components['embeddings']
        question_embedding = embeddings.embed_query(question)
        
        # Search all documents with vector similarity
        search_body = {
            "size": k,
            "_source": True,
            "query": {
                "script_score": {
                    "query": {"match_all": {}},
                    "script": {
                        "source": "cosineSimilarity(params.query_vector, 'embeddings') + 1.0",
                        "params": {
                            "query_vector": question_embedding
                        }
                    }
                }
            }
        }
        
        response = es.search(index="image-pipeline", body=search_body)
        return response['hits']['hits']
        
    except Exception as e:
        print(f"❌ Error retrieving documents: {e}")
        return []

def demonstrate_agentic_rag_queries(rag_components):
    """Demonstrate agentic RAG queries that intelligently choose retrieval strategy."""
    llm = rag_components['llm']
    
    print("\n🤖 Agentic RAG Query Demonstrations")
    print("=" * 50)
    print("The agent will intelligently decide whether to search for images, text, or all documents based on your query.")
    
    # Create tools
    tools = create_agentic_rag_tools(rag_components)
    
    # Create agent prompt
    agent_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an intelligent document search agent. You have access to three tools:

1. search_image_documents: Use when users ask about visual content (images, charts, diagrams, graphs, illustrations, pictures, visual elements)
2. search_text_documents: Use when users ask about textual content (written information, specifications, instructions, general text)
3. search_all_documents: Use when the query is general or needs comprehensive results from both types

Analyze the user's question and choose the most appropriate tool(s). After getting search results, provide a comprehensive answer based on the retrieved information.

Always explain which search strategy you chose and why."""),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}")
    ])
    
    # Create agent
    agent = create_openai_functions_agent(llm, tools, agent_prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False, max_iterations=3)
    
    # Test queries that require different strategies
    test_queries = [
        {
            "question": "What visual charts or graphs are shown in the documents?",
            "description": "Visual content query - should use image search"
        },
        {
            "question": "What are the written specifications or technical details mentioned?",
            "description": "Text content query - should use text search"
        },
        {
            "question": "Give me an overview of all the content available in the documents",
            "description": "General query - should use comprehensive search"
        },
        {
            "question": "Are there any diagrams showing the product architecture, and what do the technical docs say about it?",
            "description": "Mixed query - might use multiple search strategies"
        }
    ]
    
    for i, query in enumerate(test_queries, 1):
        # Clean question header
        print(f"\n{'='*80}")
        print(f"❓ {query['question']}")
        print(f"{'='*80}")
        
        try:
            # Get the documents that will be used for this query
            documents = get_documents_for_query(query['question'], rag_components, k=3)
            
            # Display the source content used for the answer
            if documents:
                display_document_content(documents, i)
            else:
                print("📄 No relevant documents found")
            
            # Get the answer (silently, without showing agent steps)
            result = agent_executor.invoke({"input": query['question']})
            
            print(f"\n💬 Answer:")
            print(f"{result['output']}")
                
        except Exception as e:
            print(f"❌ Error: {e}")

    print(f"\n{'='*80}")
    print("✅ Agentic RAG demonstration completed")
    print("💡 The agent intelligently chose different search strategies based on query type")
    print(f"{'='*80}")

def run_agentic_rag_demonstration():
    """Run the agentic RAG demonstration."""
    print("\n🚀 Starting Agentic Image-Enhanced RAG Demonstration")
    print("=" * 70)
    
    rag_components = setup_image_rag_system()
    
    if rag_components:
        demonstrate_agentic_rag_queries(rag_components)
    else:
        print("❌ Agentic RAG demonstration skipped due to configuration issues")

# Run the demonstration
run_agentic_rag_demonstration()
