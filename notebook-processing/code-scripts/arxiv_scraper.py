# ============================================================
# CONFIGURATION - Customize these parameters
# ============================================================

# Search configuration
SEARCH_QUERY = "artificial intelligence OR machine learning"
MAX_RESULTS = 10  # Number of papers to retrieve
DAYS_BACK = 7  # How many days back to search
ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "cs.NE"]  # AI/ML categories

# ============================================================
# ArXiv Scraping Logic
# ============================================================

import arxiv
from datetime import datetime, timedelta
from io import BytesIO

print("="*60)
print("📚 ARXIV PAPER SCRAPING")
print("="*60)

# Calculate date threshold (timezone-aware to match arxiv library)
from datetime import timezone
date_threshold = datetime.now(timezone.utc) - timedelta(days=DAYS_BACK)
print(f"\n🔍 Searching for papers from the last {DAYS_BACK} days")
print(f"   Query: {SEARCH_QUERY}")
print(f"   Max results: {MAX_RESULTS}")
print(f"   Categories: {', '.join(ARXIV_CATEGORIES)}")

# Initialize S3 client
s3 = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)

# Search ArXiv
print(f"\n📥 Searching ArXiv...")
client = arxiv.Client()
search = arxiv.Search(
    query=SEARCH_QUERY,
    max_results=MAX_RESULTS,
    sort_by=arxiv.SortCriterion.SubmittedDate
)

results = list(client.results(search))
print(f"✅ Found {len(results)} papers")

# Filter and upload papers
scraped_count = 0
skipped_count = 0

for paper in results:
    # Check if paper is in desired categories
    categories = [cat.split('.')[-1] for cat in paper.categories]
    if not any(cat in ARXIV_CATEGORIES for cat in paper.categories):
        skipped_count += 1
        continue
    
    # Check if paper is recent enough (both datetimes are now timezone-aware)
    if paper.published < date_threshold:
        skipped_count += 1
        continue
    
    print(f"\n📄 Processing: {paper.title[:60]}...")
    print(f"   ArXiv ID: {paper.entry_id.split('/')[-1]}")
    print(f"   Published: {paper.published.strftime('%Y-%m-%d')}")
    print(f"   Categories: {', '.join(paper.categories[:3])}")
    
    try:
        # Download PDF
        pdf_url = paper.pdf_url
        pdf_response = requests.get(pdf_url, timeout=30)
        pdf_content = pdf_response.content
        
        # Generate S3 key
        arxiv_id = paper.entry_id.split('/')[-1].replace('.', 'v')
        s3_key = f"arxiv/papers/{arxiv_id}.pdf"
        
        # Upload to S3
        s3.put_object(
            Bucket=S3_SOURCE_BUCKET,
            Key=s3_key,
            Body=pdf_content,
            ContentType='application/pdf',
            Metadata={
                'title': paper.title[:1000],  # S3 metadata has size limits
                'published': paper.published.isoformat(),
                'arxiv_id': arxiv_id,
                'source': 'arxiv'
            }
        )
        
        print(f"   ✅ Uploaded to s3://{S3_SOURCE_BUCKET}/{s3_key}")
        scraped_count += 1
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)[:100]}")
        skipped_count += 1

# Summary
print(f"\n{'='*60}")
print(f"✅ ARXIV SCRAPING COMPLETE")
print(f"{'='*60}")
print(f"   📥 Papers scraped: {scraped_count}")
print(f"   ⏭️  Papers skipped: {skipped_count}")
print(f"   📦 S3 Bucket: {S3_SOURCE_BUCKET}")
print(f"   📁 S3 Prefix: arxiv/papers/") 