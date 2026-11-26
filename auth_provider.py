"""
auth_provider.py — Unified authentication provider supporting multiple methods.

Supports two authentication methods in priority order:
  1. Service Principal (SPN) - client_id + client_secret
  2. Interactive Browser - current user browser login

Tokens are automatically cached to disk (.token_cache) to avoid re-authentication
on every process invocation. Cached tokens are reused for 1 hour.

Usage:
    auth = AuthProvider(config)
    tokens = auth.get_tokens()  # Returns dict of tokens for all scopes
"""

import json
import logging
import os
import time
from typing import Optional, Dict
from datetime import datetime, timedelta
from azure.identity import (
    ClientSecretCredential,
    InteractiveBrowserCredential,
)

logger = logging.getLogger("cu_impact.auth")

_TOKEN_SCOPES = {
    "pbi": "https://analysis.windows.net/powerbi/api/.default",
    "graph": "https://graph.microsoft.com/.default",
}

_TOKEN_CACHE_FILE = ".token_cache"
_TOKEN_CACHE_EXPIRY_MINUTES = 55  # Refresh before 1-hour expiry


class AuthProvider:
    """Multi-method authentication provider."""

    def __init__(self, config: Dict):
        """
        Initialize auth provider with config.

        Config should contain one of:
          - SPN: tenant_id, client_id, client_secret
          - Interactive: tenant_id (optional), client_id (optional)
        """
        self.config = config
        self.credential = self._get_credential()
        self.auth_method = self._detect_auth_method()

    def _detect_auth_method(self) -> str:
        """Detect which auth method was used."""
        if self._has_spn_config():
            return "Service Principal (SPN)"
        else:
            return "Interactive Browser"

    def _has_spn_config(self) -> bool:
        """Check if SPN credentials are available."""
        return bool(
            self.config.get("client_id")
            and self.config.get("client_secret")
            and self.config.get("tenant_id")
        )

    def _get_credential(self):
        """
        Get credential object based on available config.

        Priority:
          1. SPN (most secure for automation)
          2. Interactive Browser (user-driven login)
        """
        if self._has_spn_config():
            logger.info("Using Service Principal (SPN) authentication")
            return ClientSecretCredential(
                tenant_id=self.config["tenant_id"],
                client_id=self.config["client_id"],
                client_secret=self.config["client_secret"],
            )

        else:
            logger.info("Using Interactive Browser authentication")
            kwargs = {}
            if self.config.get("tenant_id"):
                kwargs["tenant_id"] = self.config["tenant_id"]
            if self.config.get("client_id"):
                kwargs["client_id"] = self.config["client_id"]
            return InteractiveBrowserCredential(**kwargs)

    def _load_cached_tokens(self) -> Optional[Dict[str, str]]:
        """Load cached tokens from disk if valid."""
        if not os.path.exists(_TOKEN_CACHE_FILE):
            return None
        
        try:
            with open(_TOKEN_CACHE_FILE, "r") as f:
                cache = json.load(f)
            
            # Check if cache is expired
            cached_time = datetime.fromisoformat(cache["timestamp"])
            age_minutes = (datetime.now() - cached_time).total_seconds() / 60
            
            if age_minutes < _TOKEN_CACHE_EXPIRY_MINUTES:
                logger.info(f"✓ Using cached tokens (age: {age_minutes:.1f}m)")
                return cache["tokens"]
            else:
                logger.info(f"Cached tokens expired (age: {age_minutes:.1f}m), re-authenticating")
                return None
        except Exception as e:
            logger.warning(f"Failed to load cached tokens: {e}")
            return None

    def _save_cached_tokens(self, tokens: Dict[str, str]) -> None:
        """Save tokens to disk cache."""
        try:
            cache = {
                "timestamp": datetime.now().isoformat(),
                "tokens": tokens,
                "auth_method": self.auth_method,
            }
            with open(_TOKEN_CACHE_FILE, "w") as f:
                json.dump(cache, f)
            logger.info(f"Tokens cached for {_TOKEN_CACHE_EXPIRY_MINUTES}m")
        except Exception as e:
            logger.warning(f"Failed to save token cache: {e}")

    def get_tokens(self) -> Dict[str, str]:
        """
        Acquire access tokens for all required scopes.

        First attempts to load cached tokens from disk. If cache is expired or invalid,
        authenticates interactively (only for Interactive method; SPN always silent).

        Returns:
            Dict mapping scope names to access tokens.
        """
        # Try to use cached tokens first
        cached = self._load_cached_tokens()
        if cached is not None:
            return cached
        
        try:
            tokens = {
                name: self.credential.get_token(scope).token
                for name, scope in _TOKEN_SCOPES.items()
            }
            logger.info(f"✓ Tokens acquired using {self.auth_method}")
            
            # Save to cache for future runs
            self._save_cached_tokens(tokens)
            
            return tokens
        except Exception as e:
            logger.error(f"✗ Token acquisition failed: {e}")
            raise

    def get_credential(self):
        """Get the underlying credential object."""
        return self.credential

    def __str__(self) -> str:
        """String representation showing auth method."""
        return f"AuthProvider({self.auth_method})"
