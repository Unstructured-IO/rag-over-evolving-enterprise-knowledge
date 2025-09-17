# Data preparation functions

def download_file(url: str, local_path: str) -> bool:
    """Download a file from URL to local path."""
    try:
        print(f"📥 Downloading {url}...")
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(local_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f"✅ Downloaded to {local_path}")
        return True
        
    except Exception as e:
        print(f"❌ Error downloading {url}: {e}")
        return False

def setup_s3_data():
    """Check if S3 bucket has existing data."""
    print("🔧 Checking S3 data availability...")
    
    try:
        s3 = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        bucket_name = S3_SOURCE_BUCKET
        if not bucket_name:
            print("❌ S3_SOURCE_BUCKET not configured")
            return False
        
        try:
            response = s3.list_objects_v2(Bucket=bucket_name, MaxKeys=1)
            if response.get('KeyCount', 0) > 0:
                response = s3.list_objects_v2(Bucket=bucket_name)
                object_count = len(response.get('Contents', []))
                print(f"✅ Bucket '{bucket_name}' exists with {object_count} files")
                return True
            else:
                print(f"❌ Bucket '{bucket_name}' exists but is empty")
                return False
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                print(f"❌ Bucket '{bucket_name}' does not exist")
                return False
            else:
                raise e
            
    except NoCredentialsError:
        print("❌ AWS credentials not found. Please check your .env file.")
        return False
    except Exception as e:
        print(f"❌ Error checking S3 data: {e}")
        return False

def prepare_data_sources():
    """Check S3 data source availability."""
    print("🚀 Checking data source availability...")
    print("=" * 50)

    if not setup_s3_data():
        print("❌ S3 data source not available")
        return False

    print()
    print("✅ S3 data source is ready!")
    print("=" * 50)
    return True 