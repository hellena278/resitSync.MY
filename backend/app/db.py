import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from supabase import Client, create_client

# Explicitly load backend/.env regardless of which folder you run Python from
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

def get_supabase_client() -> Optional[Client]:
    """Returns an authenticated Supabase client if credentials exist."""
    if SUPABASE_URL and SUPABASE_KEY:
        return create_client(SUPABASE_URL, SUPABASE_KEY)
    return None

class InMemoryDatabase:
    """Mock database client for offline local testing when Supabase env variables are unset."""

    def __init__(self):
        self.invoices: List[Dict[str, Any]] = []
        self.receipts: List[Dict[str, Any]] = []
        self.audit_logs: List[Dict[str, Any]] = []

    def reset(self):
        self.invoices.clear()
        self.receipts.clear()
        self.audit_logs.clear()

in_memory_db = InMemoryDatabase()
