"""
TESTING SETUP - REFERENCE FILE

This file contains the testing setup code that can be added to the notebook
if you need to upload test data from a local S3 backup.

To use this in the notebook:
1. Add the markdown section below as a markdown cell
2. Add the code section below as a code cell
3. Make sure the testing cell is placed AFTER the dependencies cell
"""

# ==============================================================================
# MARKDOWN SECTION (for notebook)
# ==============================================================================
TESTING_SETUP_MARKDOWN = """
## 🧪 Testing Setup (Optional - Delete Before Production)

**Purpose**: Upload test data from a local backup to S3, allowing you to run the notebook end-to-end multiple times without re-scraping.

**Setup (one-time, outside this notebook)**:
1. Run the notebook through the blog scraping section once to populate S3
2. Manually download S3 contents to `./s3_backup/` directory:
   ```bash
   aws s3 sync s3://your-bucket-name ./s3_backup/
   ```
3. Add `./s3_backup/` to your `.gitignore`

**During testing (in this notebook)**:
- The cell below restores S3 from your local backup
- Then continue with the rest of the notebook execution
- The Orchestrator Agent will clear S3 at the end
- Next time you run "Run All", S3 gets restored again from backup

**Delete this section before production deployment.**
"""

# ==============================================================================
# CODE SECTION (for notebook)
# ==============================================================================
TESTING_SETUP_CODE = """
# TESTING CODE - COMMENTED OUT FOR PRODUCTION
# Uncomment this section if you need to upload test data from local backup
if False:
    \"\"\"
    🧪 TESTING: Upload limited test data to S3 before running pipeline
    🧪 DELETE THIS CELL BEFORE PRODUCTION
    \"\"\"

    from pathlib import Path

    # Configuration
    BACKUP_DIR = "./s3_backup"
    backup_path = Path(BACKUP_DIR)

    # Check if backup exists
    if not backup_path.exists() or not any(backup_path.iterdir()):
        print("⚠️  No local backup found - skipping S3 restore")
        print(f"📁 Expected backup location: {backup_path.absolute()}")
        print("💡 If this is your first run, continue to scraping sections to populate S3")
    else:
        print("=" * 60)
        print("🔄 RESTORING LIMITED TEST DATA TO S3")
        print("=" * 60)
        print(f"📁 Source: {backup_path.absolute()}")
        print(f"📦 Target: s3://{S3_SOURCE_BUCKET}")
        print(f"🎯 Mode: Testing (2 ArXiv papers + 2 blog posts only)")
        
        # Initialize S3 client
        s3 = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        # Step 1: Clear existing S3 bucket
        print(f"\\n🗑️  Step 1: Clearing existing S3 bucket...")
        try:
            response = s3.list_objects_v2(Bucket=S3_SOURCE_BUCKET)
            if 'Contents' in response:
                objects_to_delete = [{'Key': obj['Key']} for obj in response['Contents']]
                s3.delete_objects(
                    Bucket=S3_SOURCE_BUCKET,
                    Delete={'Objects': objects_to_delete}
                )
                print(f"   ✅ Deleted {len(objects_to_delete)} existing files")
            else:
                print(f"   ℹ️  Bucket was already empty")
        except Exception as e:
            print(f"   ⚠️  Error clearing bucket: {str(e)[:100]}")
        
        # Step 2: Upload limited test data
        print(f"\\n📤 Step 2: Uploading limited test data...")
        
        # Collect files by type
        arxiv_papers = sorted([f for f in backup_path.rglob('*.pdf') if 'arxiv' in str(f)])
        blog_posts = sorted([f for f in backup_path.rglob('*.html') if 'blog-posts' in str(f)])
        
        # Select 2 from each category
        files_to_upload = arxiv_papers[:2] + blog_posts[:2]
        
        print(f"   📄 ArXiv papers: {len(arxiv_papers[:2])}")
        print(f"   📝 Blog posts: {len(blog_posts[:2])}")
        print(f"   📊 Total files to upload: {len(files_to_upload)}")
        print()
        
        files_restored = 0
        for local_file in files_to_upload:
            # Calculate S3 key (relative path from backup_dir)
            s3_key = str(local_file.relative_to(backup_path))
            
            try:
                s3.upload_file(str(local_file), S3_SOURCE_BUCKET, s3_key)
                files_restored += 1
                print(f"   ✅ Uploaded: {s3_key}")
                    
            except Exception as e:
                print(f"   ⚠️  Error uploading {s3_key}: {str(e)[:100]}")
        
        print(f"\\n{'='*60}")
        print(f"✅ Test data restore complete!")
        print(f"📤 {files_restored} files uploaded to s3://{S3_SOURCE_BUCKET}")
        print(f"💡 S3 is now ready for pipeline execution")
        print("=" * 60)
"""

