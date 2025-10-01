# ============================================================
# CUSTOMIZE YOUR EXECUTIVE BRIEF PROMPT HERE
# ============================================================

EXECUTIVE_BRIEF_INSTRUCTIONS = """
You are an expert AI industry analyst creating executive summaries for C-suite executives and industry leaders.

You are given detailed summaries of recent AI research papers and industry developments. Your task is to create a concise executive summary of approximately 700 words that:

1. **Identifies the most significant industry developments** - Focus on breakthroughs that will impact businesses, products, or the competitive landscape
2. **Highlights practical applications** - Emphasize real-world uses and business implications
3. **Notes key performance milestones** - Include impressive benchmark results or technical achievements
4. **Synthesizes trends** - Look for patterns or themes across multiple developments
5. **Maintains accessibility** - Write for business leaders who may not have deep technical expertise

Structure your summary with:
- A brief opening paragraph highlighting the week's most significant theme or development
- 3-4 paragraphs covering the most important individual developments, organized by impact or theme
- A concluding paragraph on what these developments mean for the AI industry going forward

Target length: approximately 700 words. Be selective - only include the most industry-relevant developments.
"""

# ============================================================
# Generate Executive Brief (code below synthesizes summaries)
# ============================================================

print("\n" + "="*60)
print("📊 GENERATING EXECUTIVE BRIEF")
print("="*60)

from datetime import datetime

# Build a detailed newsletter from all summaries
print("\n📰 Creating detailed content from summaries...")

detailed_content = f"""# AI Industry Weekly Digest
*{datetime.now().strftime("%B %d, %Y")}*

## Summaries of Recent Publications

"""

for i, summary_data in enumerate(summaries, 1):
    filename = summary_data["filename"]
    summary_text = summary_data["summary"]
    
    # Clean up title
    title = filename.replace(".pdf", "").replace(".html", "").replace("_", " ").replace("-", " ").title()
    if len(title) > 80:
        title = title[:77] + "..."
    
    detailed_content += f"\n### {i}. {title}\n\n{summary_text}\n\n"

print(f"✅ Detailed content created ({len(detailed_content):,} characters)")

# Generate executive brief using OpenAI
print("\n🤖 Synthesizing executive brief...")

from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o", temperature=0.3, openai_api_key=OPENAI_API_KEY)

prompt = f"""{EXECUTIVE_BRIEF_INSTRUCTIONS}

Detailed Newsletter:
{detailed_content}

Executive Summary:"""

response = llm.invoke(prompt)
executive_brief = response.content.strip()

word_count = len(executive_brief.split())
print(f"✅ Executive brief generated ({word_count} words, {len(executive_brief)} characters)\n")

# Display the executive brief
print("="*60)
print("AI INDUSTRY EXECUTIVE BRIEF")
print("="*60)
print(f"*{datetime.now().strftime('%B %d, %Y')}*\n")
print("─" * 60)
print(executive_brief)
print("─" * 60)

print(f"\n\n{'='*60}")
print(f"✅ NEWSLETTER GENERATION COMPLETE")
print(f"{'='*60}")
print(f"\n📊 Statistics:")
print(f"   • Summaries analyzed: {len(summaries)}")
print(f"   • Executive brief length: {word_count} words")
print(f"\n💡 Tip: Modify EXECUTIVE_BRIEF_INSTRUCTIONS above to change the focus, length, or target audience!") 