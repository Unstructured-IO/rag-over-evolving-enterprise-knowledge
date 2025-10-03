#!/usr/bin/env python3
"""
One-time script to backup S3 bucket contents locally for testing.
This script is NOT part of the notebook - run it separately before testing.
"""

import os
import boto3
from pathlib import Path
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Configuration
S3_SOURCE_BUCKET = os.getenv("S3_SOURCE_BUCKET")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION")
BACKUP_DIR = "./s3_backup"

def backup_s3_to_local(bucket_name, backup_dir):
    """Download all files from S3 to local directory."""
    backup_path = Path(backup_dir)
    
    # Check if backup already exists
    if backup_path.exists() and any(backup_path.iterdir()):
        print(f"⚠️  Backup already exists at {backup_dir}")
        print(f"📁 Skipping - backup already created")
        
        # Count existing files
        file_count = sum(1 for _ in backup_path.rglob('*') if _.is_file())
        print(f"✅ Found {file_count} files in existing backup")
        return
    
    # Create backup directory
    backup_path.mkdir(parents=True, exist_ok=True)
    print(f"📦 Creating NEW backup from S3...")
    print(f"📁 Backup location: {backup_path.absolute()}")
    
    # Initialize S3 client
    s3 = boto3.client(
        's3',
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=AWS_REGION
    )
    
    # List all objects
    try:
        paginator = s3.get_paginator('list_objects_v2')
        pages = paginator.paginate(Bucket=bucket_name)
        
        files_backed_up = 0
        for page in pages:
            if 'Contents' not in page:
                continue
                
            for obj in page['Contents']:
                s3_key = obj['Key']
                
                # Skip directory markers
                if s3_key.endswith('/'):
                    continue
                
                # Create local file path
                local_file = backup_path / s3_key
                local_file.parent.mkdir(parents=True, exist_ok=True)
                
                # Download file
                try:
                    s3.download_file(bucket_name, s3_key, str(local_file))
                    files_backed_up += 1
                    
                    if files_backed_up % 10 == 0:
                        print(f"   📥 Downloaded {files_backed_up} files...")
                        
                except Exception as e:
                    print(f"   ⚠️  Error downloading {s3_key}: {str(e)[:100]}")
        
        print(f"\n✅ Backup complete!")
        print(f"📦 {files_backed_up} files saved to {backup_path.absolute()}")
        print(f"\n💡 Add this line to your .gitignore:")
        print(f"   s3_backup/")
        
    except Exception as e:
        print(f"❌ Error backing up S3: {str(e)}")

if __name__ == "__main__":
    print("=" * 60)
    print("📦 S3 BACKUP UTILITY")
    print("=" * 60)
    print(f"Source: s3://{S3_SOURCE_BUCKET}")
    print(f"Destination: {BACKUP_DIR}")
    print("=" * 60)
    
    backup_s3_to_local(S3_SOURCE_BUCKET, BACKUP_DIR)


