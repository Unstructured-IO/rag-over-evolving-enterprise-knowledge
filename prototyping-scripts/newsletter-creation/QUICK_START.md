# Newsletter Pipeline Quick Start 🚀

## Goal
Generate a **weekly newsletter** containing AI-generated summaries of recent AI/ML publications from multiple sources.

## One-Line Command
```bash
python3 run_newsletter_pipeline.py
```

## What This Does

1. **📥 Retrieves** all documents from MongoDB (research papers + blog posts)
2. **🤖 Summarizes** each document using AI (GPT-4o-mini)
3. **📰 Generates** newsletters in markdown format

## Output Folders

### 📁 `publication-summaries/`
Contains JSON files with individual document summaries:
- **File:** `summaries_YYYYMMDD_HHMMSS.json`
- **Purpose:** Intermediate data - one AI summary per source document
- **Usage:** Input for newsletter generation

### 📁 `newsletters/`
Contains markdown newsletters:
- **⭐ Primary:** `newsletter_weekly_YYYYMMDD_HHMMSS.md` - **YOUR MAIN NEWSLETTER**
- **Individual:** `newsletter_arxiv_YYYYMMDD_HHMMSS.md` (one per source)
- **Purpose:** Final output ready for distribution

## Weekly Newsletter Contents

The weekly newsletter (`newsletter_weekly_*.md`) includes:
- ✅ All publications from all sources in one digest
- ✅ AI-generated introduction highlighting key themes
- ✅ Organized by source (ArXiv, Hugging Face, Anthropic, OpenAI, Google, DeepLearning.AI)
- ✅ 2-3 sentence summary per publication
- ✅ Links to original publications
- ✅ Publication dates

## Running the Pipeline

### Full Pipeline (Recommended)
```bash
python3 run_newsletter_pipeline.py
```

### Test Connections First
```bash
python3 run_newsletter_pipeline.py --test-connection
```

### Step-by-Step
```bash
# Step 1: Generate summaries only
python3 run_newsletter_pipeline.py --summaries-only

# Step 2: Generate newsletters from existing summaries
python3 run_newsletter_pipeline.py --newsletters-only
```

## Expected Runtime
- **Summarization:** ~2-5 minutes (36 documents × ~5 seconds each)
- **Newsletter Generation:** ~30-60 seconds
- **Total:** ~3-6 minutes

## Sources Included
1. **ArXiv** - AI/ML research papers
2. **Hugging Face** - ML models and tools
3. **DeepLearning.AI** - The Batch newsletter
4. **Anthropic** - AI safety and research
5. **OpenAI** - Latest AI developments
6. **Google AI** - Google DeepMind updates

## Typical Workflow
```
MongoDB (5,747 elements from 36 files)
    ↓
Summarization (2-3 sentences per file)
    ↓
publication-summaries/summaries_20251001_155000.json
    ↓
Newsletter Generation (AI-enhanced)
    ↓
newsletters/newsletter_weekly_20251001_155000.md ⭐ **MAIN OUTPUT**
```

## Troubleshooting

**No documents found?**
```bash
python3 mongodb_client.py  # Test MongoDB connection
```

**No summaries file?**
```bash
python3 run_newsletter_pipeline.py --summaries-only
```

**Want to skip AI enhancement?**
```bash
python3 run_newsletter_pipeline.py --no-enhancement
```

## Environment Variables Required
```
MONGODB_URI
MONGODB_DATABASE
MONGODB_COLLECTION
OPENAI_API_KEY
```

---

📧 **Ready to distribute?** The weekly newsletter is in markdown format and can be:
- Converted to HTML
- Sent via email
- Posted to websites
- Shared on platforms 