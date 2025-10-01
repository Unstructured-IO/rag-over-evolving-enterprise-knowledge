# Newsletter Generation Workflow

## Overview

This workflow creates two types of newsletters from MongoDB documents:
1. **Detailed Newsletter** - Comprehensive summaries of all publications (~37 items)
2. **Executive Brief** - Condensed ~700 word summary of the most industry-relevant developments

## Complete Pipeline

```
MongoDB (CompositeElements)
    ↓
composite_element_summarizer.py
    ↓
publication-summaries/composite_summaries_*.json
    ↓
generate_weekly_newsletter.py
    ↓
newsletters/ai_weekly_digest_*.md (Detailed - kept)
    ↓
create_executive_summary.py
    ↓
newsletters/ai_executive_brief_*.md (Executive Summary ~700 words)
```

## Step-by-Step Usage

### Step 1: Generate Summaries from MongoDB

```bash
cd prototyping-scripts/newsletter-creation
source ../../venv/bin/activate
python3 composite_element_summarizer.py
```

**What it does:**
- Retrieves all CompositeElement documents from MongoDB
- Groups by filename
- Sorts by page_number
- Concatenates text sequentially
- Generates AI summaries (max 12 sentences, AI industry-focused)
- Saves to `publication-summaries/composite_summaries_*.json`

**Output:** JSON file with 37 summaries

### Step 2: Generate Detailed Newsletter

```bash
python3 generate_weekly_newsletter.py
```

**What it does:**
- Loads latest summaries from Step 1
- Groups by source (Research Papers, Hugging Face, OpenAI, etc.)
- Creates organized markdown newsletter
- Saves to `newsletters/ai_weekly_digest_*.md`

**Output:** Detailed newsletter with all 37 items (kept for reference)

### Step 3: Generate Executive Brief

```bash
python3 create_executive_summary.py
```

**What it does:**
- Loads the detailed newsletter from Step 2
- Uses GPT-4o to synthesize key developments
- Focuses on industry impact and business implications
- Creates ~700 word executive summary
- Saves to `newsletters/ai_executive_brief_*.md`

**Output:** Concise executive brief (~700 words)

## Output Files

### Publication Summaries
- **Location:** `publication-summaries/`
- **Format:** JSON
- **Purpose:** Intermediate data
- **Example:** `composite_summaries_20251001_172348.json`

### Detailed Newsletter (Kept)
- **Location:** `newsletters/`
- **Format:** Markdown
- **Purpose:** Comprehensive reference with all items
- **Example:** `ai_weekly_digest_20251001_173830.md`
- **Length:** ~66,000 characters, 37 items

### Executive Brief (Primary Output)
- **Location:** `newsletters/`
- **Format:** Markdown
- **Purpose:** Concise industry summary for executives
- **Example:** `ai_executive_brief_20251001_174913.md`
- **Length:** ~700 words (538-700 words)

## Summary Characteristics

### Detailed Newsletter Summaries
- **Length:** Max 12 sentences (no minimum)
- **Focus:** 
  - Novel AI/ML advancements
  - State-of-the-art techniques
  - Performance improvements
  - Practical applications
  - Industry significance

### Executive Brief
- **Length:** ~700 words
- **Focus:**
  - Most significant industry developments
  - Practical business applications
  - Key performance milestones
  - Synthesized trends
  - Accessible to C-suite executives

## Quick Reference

### Run All Steps
```bash
cd prototyping-scripts/newsletter-creation
source ../../venv/bin/activate

# Step 1: Generate summaries
python3 composite_element_summarizer.py

# Step 2: Generate detailed newsletter
python3 generate_weekly_newsletter.py

# Step 3: Generate executive brief
python3 create_executive_summary.py
```

### Output Structure
```
newsletters/
├── ai_weekly_digest_20251001_173830.md     # Detailed (kept)
└── ai_executive_brief_20251001_174913.md   # Executive (~700 words)

publication-summaries/
└── composite_summaries_20251001_172348.json
```

## Models Used

- **Summarization:** GPT-4o-mini (cost-effective, fast)
- **Executive Synthesis:** GPT-4o (better synthesis and reasoning)

## Environment Variables Required

```bash
MONGODB_URI
MONGODB_DATABASE
MONGODB_COLLECTION
OPENAI_API_KEY
```

## Expected Runtime

- **Step 1 (Summarization):** ~3-5 minutes (37 files)
- **Step 2 (Newsletter):** ~5 seconds
- **Step 3 (Executive Brief):** ~15-30 seconds
- **Total:** ~4-6 minutes

## Tips

- The detailed newsletter is **kept** as a comprehensive reference
- The executive brief is the **primary deliverable** for distribution
- Both files are timestamped for version tracking
- Run the pipeline weekly for fresh content 