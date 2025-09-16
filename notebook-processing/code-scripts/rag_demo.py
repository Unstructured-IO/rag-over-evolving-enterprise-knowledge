# RAG Demonstration Configuration and Queries - COMMENTED OUT FOR IMAGE PROCESSING PIPELINE
# import os
# import json
# 
# # LangChain imports for RAG functionality
# from langchain_elasticsearch import ElasticsearchStore
# from langchain_openai import OpenAIEmbeddings, ChatOpenAI
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_core.output_parsers import StrOutputParser
# from langchain_core.runnables import RunnablePassthrough
# 
# print("🤖 RAG Query Demonstration Setup")
# print("=" * 40)
# 
# if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your-"):
#     print("⚠️ OpenAI API key not configured.")
#     print("💡 Please set OPENAI_API_KEY in your .env file with your actual OpenAI API key.")
#     print("📝 You can get one at: https://platform.openai.com/api-keys")
# else:
#     print("✅ OpenAI API key configured for RAG demonstrations")
# 
# def setup_rag_system():
#     """Set up the RAG system with Elasticsearch and OpenAI."""
#     try:
#         # Initialize OpenAI embeddings
#         embeddings = OpenAIEmbeddings(
#             model="text-embedding-3-small",
#             openai_api_key=OPENAI_API_KEY
#         )
#         
#         # Initialize Elasticsearch vector store
#         vector_store = ElasticsearchStore(
#             es_url=ELASTICSEARCH_HOST,
#             index_name="customer-support",
#             embedding=embeddings,
#             es_api_key=ELASTICSEARCH_API_KEY
#         )
#         
#         # Initialize ChatOpenAI
#         llm = ChatOpenAI(
#             model="gpt-4o-mini",
#             openai_api_key=OPENAI_API_KEY,
#             temperature=0
#         )
#         
#         print("✅ RAG system components initialized successfully")
#         return {
#             'vector_store': vector_store,
#             'embeddings': embeddings,
#             'llm': llm
#         }
#         
#     except Exception as e:
#         print(f"❌ Error setting up RAG system: {e}")
#         print("💡 Make sure your Elasticsearch and OpenAI credentials are correct")
#         return None
# 
# def demonstrate_hybrid_ner_queries(rag_components):
#     """Demonstrate RAG queries that leverage NER-enhanced content."""
#     vector_store = rag_components['vector_store']
#     llm = rag_components['llm']
#     
#     print("\n🔍 Hybrid RAG Query Demonstrations")
#     print("=" * 45)
#     
#     # Define RAG chain
#     template = """Answer the question based only on the following context:
# 
# {context}
# 
# Question: {question}
# 
# Provide a comprehensive answer using only the information from the context. If the context doesn't contain enough information to fully answer the question, say so explicitly."""
# 
#     prompt = ChatPromptTemplate.from_template(template)
#     
#     def format_docs(docs):
#         return "\n\n".join(doc.page_content for doc in docs)
#     
#     rag_chain = (
#         {"context": vector_store.as_retriever(search_kwargs={"k": 5}) | format_docs, "question": RunnablePassthrough()}
#         | prompt
#         | llm
#         | StrOutputParser()
#     )
#     
#     # Test queries that leverage both data sources
#     test_queries = [
#         {
#             "question": "What are the key safety considerations for headphone products?",
#             "description": "Safety information from technical documents"
#         },
#         {
#             "question": "Which customers have purchased noise-cancelling headphones recently?",
#             "description": "Sales data with product information"
#         },
#         {
#             "question": "What troubleshooting steps are recommended for connectivity issues?",
#             "description": "Technical support procedures from manuals"
#         },
#         {
#             "question": "How do sales trends correlate with specific product features mentioned in documentation?",
#             "description": "Cross-source analysis combining sales and technical data"
#         }
#     ]
#     
#     for i, query in enumerate(test_queries, 1):
#         print(f"\n📋 Query {i}: {query['description']}")
#         print(f"❓ Question: {query['question']}")
#         print("-" * 60)
#         
#         try:
#             # Get relevant documents first
#             docs = vector_store.similarity_search(query['question'], k=3)
#             
#             print("📄 Retrieved Documents:")
#             for j, doc in enumerate(docs, 1):
#                 content_preview = doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
#                 source_info = doc.metadata.get('data_source-url', doc.metadata.get('data_source-record_locator-index_name', 'Unknown'))
#                 print(f"   {j}. Source: {source_info}")
#                 print(f"      Content: {content_preview}")
#             
#             print(f"\n🤖 RAG Response:")
#             response = rag_chain.invoke(query['question'])
#             print(f"   {response}")
#             
#         except Exception as e:
#             print(f"   ❌ Error processing query: {e}")
#             print("   💡 This might indicate missing data or configuration issues")
#     
#     # Demonstrate source attribution
#     print(f"\n🔍 Source Attribution Demonstration")
#     print("=" * 40)
#     
#     attribution_query = "What product manuals are available and what sales data do we have?"
#     print(f"❓ Question: {attribution_query}")
#     print("-" * 60)
#     
#     try:
#         docs = vector_store.similarity_search(attribution_query, k=8)
#         
#         # Group by source type
#         pdf_docs = []
#         sales_docs = []
#         
#         for doc in docs:
#             metadata = doc.metadata
#             if "data_source-url" in metadata and metadata["data_source-url"].startswith("s3://"):
#                 pdf_docs.append(doc)
#             elif "data_source-record_locator-index_name" in metadata:
#                 sales_docs.append(doc)
#         
#         print(f"📊 Sources Found:")
#         print(f"   📄 PDF Documents: {len(pdf_docs)}")
#         print(f"   💼 Sales Records: {len(sales_docs)}")
#         
#         if pdf_docs:
#             print(f"\n📄 PDF Document Sources:")
#             for doc in pdf_docs[:3]:  # Show first 3
#                 filename = doc.metadata.get('filename', 'Unknown')
#                 url = doc.metadata.get('data_source-url', 'Unknown')
#                 print(f"   • {filename} ({url})")
#         
#         if sales_docs:
#             print(f"\n💼 Sales Record Sources:")
#             for doc in sales_docs[:3]:  # Show first 3
#                 index = doc.metadata.get('data_source-record_locator-index_name', 'Unknown')
#                 print(f"   • Index: {index}")
#     
#     except Exception as e:
#         print(f"❌ Error in source attribution demo: {e}")
# 
#     print("✅ Validated hybrid RAG architecture")
# 
# def run_rag_demonstration():
#     """Run the RAG demonstration."""
#     print("\n🚀 Starting Hybrid RAG Demonstration")
#     print("=" * 50)
#     
#     rag_components = setup_rag_system()
#     
#     if rag_components:
#         demonstrate_hybrid_ner_queries(rag_components)
#     else:
#         print("❌ RAG demonstration skipped due to configuration issues")
# 
# # Run the demonstration
# run_rag_demonstration()

# RAG demonstration temporarily disabled for image processing pipeline
print("🤖 RAG demonstration temporarily disabled")
print("💡 RAG functionality will be re-enabled in future iterations")
