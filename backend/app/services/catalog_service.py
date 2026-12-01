import os
import json
from typing import List, Dict, Any, Optional
from backend.app.core.config import settings
from backend.app.core.logging import logger

class CatalogService:
    def __init__(self, catalog_path: Optional[str] = None):
        self.catalog_path = catalog_path or settings.CATALOG_PATH
        self.servers: List[Dict[str, Any]] = []
        self.is_loaded = False

    def load_catalog(self, force: bool = False):
        """Load candidate server specifications from the catalog JSON file."""
        if self.is_loaded and not force:
            return

        if not os.path.exists(self.catalog_path):
            logger.error(f"Catalog file not found at {self.catalog_path}")
            self.servers = []
            self.is_loaded = False
            return
        try:
            with open(self.catalog_path, "r") as f:
                self.servers = json.load(f)
            self.is_loaded = True
            logger.info(f"Loaded {len(self.servers)} candidate servers from catalog.")
        except Exception as e:
            logger.error(f"Error loading server catalog: {e}")
            self.servers = []
            self.is_loaded = False

    def get_all_servers(self) -> List[Dict[str, Any]]:
        if not self.is_loaded:
            self.load_catalog()
        return self.servers

    def get_server_by_id(self, server_id: str) -> Optional[Dict[str, Any]]:
        for server in self.get_all_servers():
            if server["id"] == server_id:
                return server
        return None

catalog_service = CatalogService()
