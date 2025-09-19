# LangChain imports for agent creation
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents import create_openai_functions_agent, AgentExecutor

# Interactive Q&A - Modify the question below to ask your own questions
user_question = "What are the key features of the products shown in the documents?"

print(f"🤔 Question: {user_question}")
print("=" * 60)

# Set up the RAG system and get an answer
rag_components = setup_image_rag_system()

if rag_components:
    try:
        # Create agentic RAG tools and agent
        tools = create_agentic_rag_tools(rag_components)
        llm = rag_components['llm']
        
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
        
        # Create and run agent
        agent = create_openai_functions_agent(llm, tools, agent_prompt)
        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False, max_iterations=3)
        
        # Get the answer using the agentic RAG system
        result = agent_executor.invoke({"input": user_question})
        
        print(f"💡 Answer: {result['output']}")
        
    except Exception as e:
        print(f"❌ Error getting answer: {e}")
else:
    print("❌ RAG system not available - please ensure the pipeline has completed successfully") 