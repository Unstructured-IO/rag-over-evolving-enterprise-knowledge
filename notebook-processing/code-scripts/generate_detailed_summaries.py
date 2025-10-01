# ============================================================
# CUSTOMIZE YOUR SUMMARY PROMPT HERE
# ============================================================

SUMMARY_INSTRUCTIONS = """
You are an expert at summarizing AI research papers and industry developments.

Please write a concise, informative summary of the following content, focusing specifically on:
- Novel advancements or breakthroughs in AI/ML
- State-of-the-art techniques or methodologies
- Performance improvements or benchmark results
- Practical applications and industry impact
- Significance to the AI research community

Keep the summary focused and relevant to AI industry professionals. Maximum 12 sentences.
"""

# ============================================================
# Generate Summaries (code below retrieves and summarizes)
# ============================================================

print("="*60)
print("📝 GENERATING DETAILED SUMMARIES")
print("="*60)

from pymongo import MongoClient
from collections import defaultdict

# Connect to MongoDB
print("\n🔗 Connecting to MongoDB...")
client = MongoClient(MONGODB_URI)
db = client[MONGODB_DATABASE]
collection = db[MONGODB_COLLECTION]

# Retrieve CompositeElement documents
print("📥 Retrieving documents...")
query = {"type": "CompositeElement"}
documents = list(collection.find(query))
print(f"✅ Retrieved {len(documents)} documents")

# Group by filename
print("📊 Grouping by filename...")
grouped = defaultdict(list)
for doc in documents:
    metadata = doc.get("metadata", {})
    filename = metadata.get("filename", "unknown")
    grouped[filename].append(doc)

print(f"✅ Grouped into {len(grouped)} unique files\n")

# Generate summaries
summaries = []

for filename, docs in list(grouped.items())[:5]:  # Limit to 5 for demo
    print(f"\n{'='*60}")
    print(f"📄 Processing: {filename}")
    print(f"{'='*60}")
    print(f"Pages: {len(docs)}")
    
    # Sort by page number and concatenate
    sorted_docs = sorted(docs, key=lambda d: d.get("metadata", {}).get("page_number", 0))
    full_text = "\n\n".join([d.get("text", "") for d in sorted_docs if d.get("text")])
    
    # Truncate if too long
    max_chars = 100000
    if len(full_text) > max_chars:
        print(f"⚠️  Text too long ({len(full_text):,} chars), truncating to {max_chars:,}")
        full_text = full_text[:max_chars]
    
    print(f"📝 Text length: {len(full_text):,} characters")
    
    # Generate summary using OpenAI
    from langchain_openai import ChatOpenAI
    
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3, openai_api_key=OPENAI_API_KEY)
    
    prompt = f"""{SUMMARY_INSTRUCTIONS}

Content:
{full_text}

Summary:"""
    
    print("🤖 Generating summary...")
    response = llm.invoke(prompt)
    summary = response.content.strip()
    
    print(f"✅ Summary generated ({len(summary)} characters)\n")
    print("─" * 60)
    print("SUMMARY:")
    print("─" * 60)
    print(summary)
    print("─" * 60)
    
    # Store summary
    summaries.append({
        "filename": filename,
        "source": sorted_docs[0].get("metadata", {}).get("source", "unknown"),
        "summary": summary
    })

print(f"\n\n{'='*60}")
print(f"✅ COMPLETED: Generated {len(summaries)} summaries")
print(f"{'='*60}")
print("\n💡 Tip: Modify SUMMARY_INSTRUCTIONS above to change the style, length, or focus!") 