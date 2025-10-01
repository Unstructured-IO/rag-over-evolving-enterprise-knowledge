# Newsletter Creation Pipeline

This directory contains scripts to automatically generate industry newsletters from documents stored in MongoDB. The pipeline summarizes documents using AI and creates professional newsletters suitable for distribution.

## 🎯 Two Versions Available

### 1. **Standard Pipeline** (Separate Scripts)
- `composite_element_summarizer.py` - Generate document summaries
- `generate_weekly_newsletter.py` - Create detailed newsletter
- `create_executive_summary.py` - Generate executive brief
- Run scripts separately for more control

### 2. **Customizable Pipeline** (All-in-One) ⭐ **Recommended for Notebook**
- `customizable_newsletter_generator.py` - Complete pipeline with user-defined instructions
- Allows custom prompts for both summarization and executive brief
- Single function call: `generate_newsletters()`
- See **`NOTEBOOK_USAGE.md`** for detailed usage examples

## Overview

The pipeline consists of several components:

1. **MongoDB Client** (`mongodb_client.py`) - Connects to MongoDB and retrieves processed documents
2. **Document Summarizer** (`composite_element_summarizer.py` or `customizable_newsletter_generator.py`) - Creates summaries
3. **Newsletter Generator** (`generate_weekly_newsletter.py` or integrated in customizable version) - Creates formatted newsletters
4. **Executive Brief Generator** (`create_executive_summary.py` or integrated in customizable version) - Creates concise briefs

## Directory Structure

```
newsletter-creation/
├── README.md                       # This file
├── requirements.txt                # Python dependencies
├── config.py                       # Configuration and environment variables
├── mongodb_client.py              # MongoDB connection and data retrieval
├── summarizer.py                  # Document summarization using LangChain
├── newsletter_generator.py        # Newsletter creation from summaries
├── run_newsletter_pipeline.py     # Main orchestrator script
├── publication-summaries/          # Generated JSON summaries (created automatically)
└── newsletters/                    # Generated markdown newsletters (created automatically)
```

## Prerequisites

### Environment Variables

Ensure these environment variables are set in your `.env` file in the project root:

```bash
# MongoDB Configuration
MONGODB_URI="mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority"
MONGODB_DATABASE="newsletter_pipeline"
MONGODB_COLLECTION="processed_documents"

# OpenAI Configuration  
OPENAI_API_KEY="sk-your-openai-api-key-here"
```

### Python Dependencies

Install the required packages:

```bash
# Activate virtual environment first
source ../../venv/bin/activate

# Install dependencies
pip3 install -r requirements.txt
```

Or install individually:
```bash
pip3 install pymongo>=4.6.0 langchain>=0.1.0 langchain-openai>=0.1.0 langchain-community>=0.0.20 python-dotenv>=1.0.0 tiktoken>=0.5.0 beautifulsoup4>=4.12.0
```

## Usage

### Quick Start

Run the complete pipeline:

```bash
python3 run_newsletter_pipeline.py
```

This will:
1. Connect to MongoDB and retrieve all documents
2. Generate summaries for each document
3. Save summaries as JSON files in `publication-summaries/`
4. Create individual newsletters for each source document
5. Create a combined weekly newsletter
6. Save newsletters as Markdown files in `newsletters/`

### Command Line Options

```bash
# Test connections
python3 run_newsletter_pipeline.py --test-connection

# Run only document summarization
python3 run_newsletter_pipeline.py --summaries-only

# Run only newsletter generation (from existing summaries)
python3 run_newsletter_pipeline.py --newsletters-only

# Disable AI enhancement of newsletters
python3 run_newsletter_pipeline.py --no-enhancement
```

### Individual Components

You can also run individual components:

```bash
# Test MongoDB connection
python3 mongodb_client.py

# Generate summaries only
python3 summarizer.py

# Generate newsletters only
python3 newsletter_generator.py
```

## Output Files

### Summary Files (`publication-summaries/`)

JSON files containing document summaries with metadata:

```json
{
  "created_at": "2024-01-15T10:30:00",
  "total_summaries": 5,
  "summaries": [
    {
      "filename": "research_paper.pdf",
      "source": "arxiv",
      "url": "https://arxiv.org/abs/2401.12345",
      "date_published": "2024-01-10T00:00:00",
      "summary": "AI-generated summary...",
      "original_length": 45000,
      "summary_length": 350,
      "element_count": 12,
      "created_at": "2024-01-15T10:30:00",
      "metadata": {
        "filename": "research_paper.pdf",
        "source": "arxiv",
        "filetype": "pdf"
      }
    }
  ]
}
```

### Newsletter Files (`newsletters/`)

Markdown files containing formatted newsletters:

```markdown
# AI/ML Industry Roundup
*Generated on January 15, 2024*

---

## Recent Publications by Source

### ArXiv Research Papers
*3 publications*

#### Latest Advances In Neural Networks
*Published: January 10, 2024*

AI-generated summary of the paper...

[Read more](https://arxiv.org/abs/2401.12345)

---

*This newsletter was generated from 15 document summaries using AI analysis.*
```

## Configuration

### Summarization Settings

The scripts use these default settings:

- `SUMMARY_MODEL`: "gpt-4o-mini" - OpenAI model for summarization
- `NEWSLETTER_MODEL`: "gpt-4o-mini" - OpenAI model for newsletter generation
- `MAX_TOKENS`: 4000 characters per chunk for long documents
- `CHUNK_OVERLAP`: 200 characters overlap between chunks

### Rate Limiting

The scripts include built-in delays to avoid OpenAI rate limits:
- 1 second delay between document summaries
- Automatic rate limiting in LangChain

## Error Handling

The pipeline includes comprehensive error handling:

- **Connection Failures**: Graceful handling of MongoDB and OpenAI connection issues
- **Rate Limiting**: Automatic delays and retry logic
- **Data Validation**: Checks for empty documents and invalid data
- **File I/O**: Safe file operations with proper error reporting

## Monitoring and Logging

The scripts provide detailed console output:

- ✅ Success indicators
- ❌ Error messages
- ⚠️ Warning notifications
- 📊 Progress statistics
- 📁 File location information

## Troubleshooting

### Common Issues

1. **"Missing required environment variables"**
   - Ensure all environment variables are set in your `.env` file
   - Check that the `.env` file is in the project root directory

2. **"No documents found in MongoDB collection"**
   - Verify that the Unstructured API pipeline has run successfully
   - Check that `MONGODB_COLLECTION` matches your collection name
   - Run: `python3 mongodb_client.py` to test connection

3. **OpenAI rate limit errors**
   - The scripts include automatic delays
   - Consider using a higher-tier OpenAI plan for better rate limits
   - Reduce batch sizes in configuration

4. **"No summary files found"**
   - Run the summarization step first: `python3 run_newsletter_pipeline.py --summaries-only`
   - Check that summaries were generated in the `publication-summaries/` directory

### Debug Mode

For more detailed debugging:

1. Test individual components:
```bash
python3 mongodb_client.py      # Test MongoDB connection
python3 summarizer.py           # Test summarization
python3 newsletter_generator.py # Test newsletter generation
```

2. Use the test connection flag:
```bash
python3 run_newsletter_pipeline.py --test-connection
```

## Extending the Pipeline

### Custom Summarization Prompts

Modify the prompts in `summarizer.py`:
- `_create_summary_prompt()` - Controls individual document summarization
- `_create_combine_prompt()` - Controls multi-chunk combination

### Custom Newsletter Templates

Modify `newsletter_generator.py`:
- `create_simple_newsletter()` - Basic newsletter format
- `create_ai_enhanced_newsletter()` - AI-enhanced version with narrative flow

### Additional Output Formats

The pipeline can be extended to generate:
- HTML for web display
- PDF for print distribution
- JSON for API consumption
- Email templates for automated distribution

## Performance Considerations

- **Document Volume**: Large numbers of documents will take longer to process
- **API Costs**: Monitor OpenAI usage, especially with longer documents
- **Storage**: Summary and newsletter files accumulate over time

## License

This code is part of the newsletter scraping and summarization project. 