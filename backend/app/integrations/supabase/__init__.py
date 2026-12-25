"""Supabase integration: PostgREST database, Auth, and private Storage."""

from app.integrations.supabase.auth import SupabaseAuthAdapter
from app.integrations.supabase.client import SupabaseManager
from app.integrations.supabase.gateway import SupabaseGateway
from app.integrations.supabase.storage import SupabaseStorage

__all__ = ["SupabaseAuthAdapter", "SupabaseGateway", "SupabaseManager", "SupabaseStorage"]
