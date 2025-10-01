"""
Configuration for newsletter creation scripts.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from the base directory
base_dir = Path(__file__).parent.parent.parent
env_path = base_dir / ".env"
load_dotenv(env_path)

# Environment variables
ASTRA_DB_API_ENDPOINT = os.getenv("ASTRA_DB_API_ENDPOINT")
ASTRA_DB_APPLICATION_TOKEN = os.getenv("ASTRA_DB_APPLICATION_TOKEN")
ASTRA_DB_KEYSPACE = os.getenv("ASTRA_DB_KEYSPACE")
ASTRA_DB_COLLECTION_NAME = os.getenv("ASTRA_DB_COLLECTION_NAME", "documents")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Validation
REQUIRED_VARS = {
    "ASTRA_DB_API_ENDPOINT": ASTRA_DB_API_ENDPOINT,
    "ASTRA_DB_APPLICATION_TOKEN": ASTRA_DB_APPLICATION_TOKEN,
    "ASTRA_DB_KEYSPACE": ASTRA_DB_KEYSPACE,
    "ASTRA_DB_COLLECTION_NAME": ASTRA_DB_COLLECTION_NAME,
    "OPENAI_API_KEY": OPENAI_API_KEY,
}

missing_vars = [key for key, value in REQUIRED_VARS.items() if not value]
if missing_vars:
    raise ValueError(f"Missing required environment variables: {missing_vars}")

# Directory paths
SCRIPT_DIR = Path(__file__).parent
SUMMARIES_DIR = SCRIPT_DIR / "publication-summaries"
NEWSLETTERS_DIR = SCRIPT_DIR / "newsletters"

# Ensure directories exist
SUMMARIES_DIR.mkdir(exist_ok=True)
NEWSLETTERS_DIR.mkdir(exist_ok=True)

# Configuration constants
DEFAULT_KEYSPACE = "default_keyspace"
SUMMARY_MODEL = "gpt-4o-mini"
NEWSLETTER_MODEL = "gpt-4o-mini"
MAX_TOKENS_PER_SUMMARY = 2000
MAX_DOCUMENTS_PER_BATCH = 50

print(f"✅ Configuration loaded successfully")
print(f"📊 AstraDB Endpoint: {ASTRA_DB_API_ENDPOINT}")
print(f"🗄️ Keyspace: {ASTRA_DB_KEYSPACE}")
print(f"📁 Collection: {ASTRA_DB_COLLECTION_NAME}")
print(f"📁 Summaries Directory: {SUMMARIES_DIR}")
print(f"📰 Newsletters Directory: {NEWSLETTERS_DIR}") 