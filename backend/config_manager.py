

import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional, Dict, Any


class ConfigManager:

    
    REQUIRED_KEYS = [
        "SEARCH_ENDPOINT",
        "SEARCH_API_KEY", 
        "INDEX_NAME",
        "OPENAI_ENDPOINT",
        "OPENAI_API_KEY",
        "OPENAI_DEPLOYMENT",
        "EMBEDDING_ENDPOINT",
        "EMBEDDING_API_KEY",
        "EMBEDDING_DEPLOYMENT"
    ]
    
    DEFAULTS = {
        "OPENAI_API_VERSION": "2024-08-01-preview",
        "EMBEDDING_API_VERSION": "2023-05-15"
    }
    
    def __init__(self):
        self._load_env()
        self._load_configs()
    
    def _load_env(self):
        project_root = Path(__file__).parent.parent
        env_path = project_root / "settings" / ".env"
        
        if env_path.exists():
            load_dotenv(env_path)
        else:
            print(f"⚠️  .env dosyası bulunamadı: {env_path}")
    
    def _load_configs(self):
        # Azure Search
        self.search_endpoint = self._get("SEARCH_ENDPOINT")
        self.search_api_key = self._get("SEARCH_API_KEY")
        self.index_name = self._get("INDEX_NAME")
        
        # Azure OpenAI - GPT
        self.openai_endpoint = self._get("OPENAI_ENDPOINT")
        self.openai_api_key = self._get("OPENAI_API_KEY")
        self.openai_deployment = self._get("OPENAI_DEPLOYMENT")
        self.openai_api_version = self._get("OPENAI_API_VERSION")
        
        # Azure OpenAI - Embeddings
        self.embedding_endpoint = self._get("EMBEDDING_ENDPOINT")
        self.embedding_api_key = self._get("EMBEDDING_API_KEY")
        self.embedding_deployment = self._get("EMBEDDING_DEPLOYMENT")
        self.embedding_api_version = self._get("EMBEDDING_API_VERSION")
    
    def _get(self, key: str) -> Optional[str]:

        # .env'den al
        value = os.getenv(key)
        if value:
            return value
        
        # Default değere bak
        return self.DEFAULTS.get(key)
    
    def validate(self, check_embedding: bool = False) -> bool:
        """
        Tüm gerekli config'lerin yüklendiğini kontrol et.
        Returns:
            bool: Tüm config'ler mevcut mu?
        """
        missing = []
        config_map = {
            "SEARCH_ENDPOINT": self.search_endpoint,
            "SEARCH_API_KEY": self.search_api_key,
            "INDEX_NAME": self.index_name,
            "OPENAI_ENDPOINT": self.openai_endpoint,
            "OPENAI_API_KEY": self.openai_api_key,
            "OPENAI_DEPLOYMENT": self.openai_deployment
        }
        if check_embedding:
            embedding_keys = [
                "EMBEDDING_ENDPOINT",
                "EMBEDDING_API_KEY",
                "EMBEDDING_DEPLOYMENT"
            ]
            for key in embedding_keys:
                if not getattr(self, key.lower()):
                    missing.append(key)
        for key, value in config_map.items():
            if not value:
                missing.append(key)
        return len(missing) == 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Config'leri dict olarak döndür (debug için)"""
        return {
            "search": {
                "endpoint": self.search_endpoint,
                "index": self.index_name,
                "has_key": bool(self.search_api_key)
            },
            "openai": {
                "endpoint": self.openai_endpoint,
                "deployment": self.openai_deployment,
                "api_version": self.openai_api_version,
                "has_key": bool(self.openai_api_key)
            },
            "embedding": {
                "endpoint": self.embedding_endpoint,
                "deployment": self.embedding_deployment,
                "api_version": self.embedding_api_version,
                "has_key": bool(self.embedding_api_key)
            }
        }
