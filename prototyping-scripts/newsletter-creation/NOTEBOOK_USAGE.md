# Newsletter Generator - Notebook Usage Guide

## Overview

The customizable newsletter generator creates **two-tier newsletters** from MongoDB documents:
1. **Detailed Newsletter** - Comprehensive summaries of all publications
2. **Executive Brief** - ~700 word concise summary of most impactful developments

Both the summarization logic and executive brief synthesis can be customized with your own instructions.

---

## Quick Start - Use Defaults

```python
from customizable_newsletter_generator import generate_newsletters

# Generate newsletters with default AI industry-focused instructions
outputs = generate_newsletters()

# Access generated files
print(f"Summaries: {outputs['summaries']}")
print(f"Detailed Newsletter: {outputs['detailed_newsletter']}")
print(f"Executive Brief: {outputs['executive_brief']}")
```

**Default Settings:**
- **Summarization:** AI industry-focused, max 12 sentences, highlights breakthroughs
- **Executive Brief:** ~700 words, C-suite audience, business implications
- **Models:** GPT-4o-mini (summaries), GPT-4o (synthesis)

---

## Custom Instructions - Full Control

### Example 1: Business-Focused Summaries

```python
# Define your custom summarization instructions
custom_summarization = """
Focus on practical business applications and commercial viability.
Highlight revenue potential and market opportunities.
Keep summaries concise and action-oriented. Maximum 8 sentences.
"""

# Define your custom executive brief instructions
custom_brief = """
Create a 500-word executive summary for startup founders focusing on:
- Emerging market opportunities
- Competitive advantages from new technologies
- Actionable insights for product development
- Investment trends in AI

Write in a direct, actionable tone for technical founders.
"""

# Generate with custom instructions
outputs = generate_newsletters(
    summarization_instructions=custom_summarization,
    executive_brief_instructions=custom_brief
)
```

### Example 2: Research-Focused Summaries

```python
custom_summarization = """
Focus on novel methodologies, experimental results, and scientific contributions.
Emphasize technical innovations and benchmark improvements.
Include details on datasets, metrics, and reproducibility.
Maximum 15 sentences for comprehensive technical coverage.
"""

custom_brief = """
Create an 800-word research-oriented summary highlighting:
- Most significant methodological innovations
- Benchmark-breaking results
- Novel architectures or training techniques
- Emerging research directions

Write for an academic AI research audience.
"""

outputs = generate_newsletters(
    summarization_instructions=custom_summarization,
    executive_brief_instructions=custom_brief
)
```

### Example 3: Different Models

```python
# Use different models for cost/quality tradeoffs
outputs = generate_newsletters(
    summary_model="gpt-4o-mini",      # Fast, cost-effective for summaries
    synthesis_model="gpt-4o"          # Higher quality for executive brief
)

# Or use same model for both
outputs = generate_newsletters(
    summary_model="gpt-4o-mini",
    synthesis_model="gpt-4o-mini"     # More cost-effective
)
```

---

## Pipeline Stages

The generator runs three stages automatically:

### Stage 1: Document Summarization
1. Connects to MongoDB
2. Retrieves all CompositeElement documents
3. Groups by `metadata.filename`
4. Sorts by `metadata.page_number`
5. Concatenates text sequentially
6. Generates AI summaries using your custom instructions
7. Saves to `publication-summaries/composite_summaries_*.json`

### Stage 2: Detailed Newsletter
1. Loads summaries from Stage 1
2. Groups by source (Research Papers, Hugging Face, OpenAI, etc.)
3. Creates organized markdown newsletter
4. Saves to `newsletters/ai_weekly_digest_*.md`

### Stage 3: Executive Brief
1. Loads detailed newsletter from Stage 2
2. Synthesizes key developments using your custom instructions
3. Creates ~700 word (customizable) executive summary
4. Saves to `newsletters/ai_executive_brief_*.md`

---

## Output Structure

```
publication-summaries/
└── composite_summaries_20251001_180000.json    # JSON with all summaries

newsletters/
├── ai_weekly_digest_20251001_180000.md         # Detailed newsletter (kept)
└── ai_executive_brief_20251001_180000.md       # Executive brief (primary)
```

---

## Customization Parameters

### `generate_newsletters()` Function

```python
def generate_newsletters(
    summarization_instructions: Optional[str] = None,
    executive_brief_instructions: Optional[str] = None,
    summary_model: str = "gpt-4o-mini",
    synthesis_model: str = "gpt-4o"
) -> Dict[str, Path]:
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `summarization_instructions` | `str` or `None` | `None` (uses defaults) | Custom prompt for document summarization |
| `executive_brief_instructions` | `str` or `None` | `None` (uses defaults) | Custom prompt for executive brief |
| `summary_model` | `str` | `"gpt-4o-mini"` | OpenAI model for summarization |
| `synthesis_model` | `str` | `"gpt-4o"` | OpenAI model for executive synthesis |

**Returns:**
Dictionary with three keys:
- `"summaries"`: Path to JSON summaries file
- `"detailed_newsletter"`: Path to detailed markdown newsletter
- `"executive_brief"`: Path to executive brief markdown

---

## Default Instructions

### Default Summarization Instructions

```
You are an expert at summarizing AI research papers and industry developments.

Please write a concise, informative summary of the following content, focusing specifically on:
- Novel advancements or breakthroughs in AI/ML
- State-of-the-art techniques or methodologies
- Performance improvements or benchmark results
- Practical applications and industry impact
- Significance to the AI research community

Keep the summary focused and relevant to AI industry professionals. Maximum 12 sentences.
```

### Default Executive Brief Instructions

```
You are an expert AI industry analyst creating executive summaries for C-suite executives and industry leaders.

Your task is to create a concise executive summary of approximately 700 words that:

1. Identifies the most significant industry developments
2. Highlights practical applications and business implications
3. Notes key performance milestones
4. Synthesizes trends across developments
5. Maintains accessibility for non-technical leaders

Structure your summary with:
- Opening paragraph highlighting the week's most significant theme
- 3-4 paragraphs covering major developments by impact or theme
- Concluding paragraph on future implications

Target length: approximately 700 words. Be selective - only include the most industry-relevant developments.
```

---

## Tips for Custom Instructions

### For Summarization Instructions:
1. **Specify length** - State maximum sentences or word count
2. **Define focus** - What aspects should be emphasized?
3. **Set tone** - Technical vs. accessible, formal vs. casual
4. **Target audience** - Who will read these summaries?

### For Executive Brief Instructions:
1. **Set word count** - Target length (e.g., 500, 700, 1000 words)
2. **Define audience** - C-suite, researchers, founders, investors
3. **Specify structure** - How many sections? What themes?
4. **Emphasize priorities** - Business impact? Technical depth? Trends?

---

## Performance & Cost

### Expected Runtime
- **Stage 1 (Summarization):** ~3-5 minutes for 37 files
- **Stage 2 (Newsletter):** ~5 seconds
- **Stage 3 (Executive Brief):** ~15-30 seconds
- **Total:** ~4-6 minutes

### Cost Estimates (approximate)
Using default models (GPT-4o-mini + GPT-4o):
- **Summarization:** ~$0.10-0.30 (37 documents)
- **Executive Brief:** ~$0.05-0.10 (1 synthesis)
- **Total per run:** ~$0.15-0.40

---

## Troubleshooting

### "No CompositeElement documents found"
- Ensure MongoDB pipeline has run successfully
- Check MongoDB connection details in `.env`
- Verify `type: "CompositeElement"` exists in collection

### "OpenAI API key not set"
- Ensure `.env` file has `OPENAI_API_KEY` set
- Check environment variables are loaded correctly

### Summaries too long/short
- Adjust your custom instructions
- Specify explicit length constraints (e.g., "Maximum 8 sentences")

### Executive brief not focused enough
- Make instructions more specific
- Provide explicit criteria for what to include/exclude
- Adjust target word count

---

## Integration with Notebook

In your notebook, add a cell like this:

```python
# Cell: Newsletter Generation with Custom Instructions

# Define your custom instructions (optional)
my_summarization_instructions = """
[Your custom instructions here]
"""

my_executive_brief_instructions = """
[Your custom instructions here]
"""

# Generate newsletters
from customizable_newsletter_generator import generate_newsletters

outputs = generate_newsletters(
    summarization_instructions=my_summarization_instructions,  # or None for defaults
    executive_brief_instructions=my_executive_brief_instructions  # or None for defaults
)

# Display results
print("✅ Newsletter generation complete!")
print(f"📄 Detailed Newsletter: {outputs['detailed_newsletter'].name}")
print(f"💼 Executive Brief: {outputs['executive_brief'].name}")
```

---

## Environment Variables Required

```bash
# MongoDB
MONGODB_URI=mongodb://...
MONGODB_DATABASE=scraped_publications
MONGODB_COLLECTION=documents

# OpenAI
OPENAI_API_KEY=sk-...
``` 