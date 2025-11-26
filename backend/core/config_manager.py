import os
from pathlib import Path
from dotenv import load_dotenv


class ConfigManager:
    """Azure Search ve OpenAI konfigürasyon yöneticisi"""
    
    def __init__(self):
        # .env dosyasını yükle
        project_root = Path(__file__).parent.parent.parent
        env_path = project_root / "settings" / ".env"
        load_dotenv(env_path)
        
        # Azure Search
        self.search_endpoint = os.getenv("SEARCH_ENDPOINT")
        self.search_api_key = os.getenv("SEARCH_API_KEY")
        self.index_name = os.getenv("INDEX_NAME")
        
        # Azure OpenAI - GPT
        self.openai_endpoint = os.getenv("OPENAI_ENDPOINT")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.openai_deployment = os.getenv("OPENAI_DEPLOYMENT")
        self.openai_api_version = os.getenv("OPENAI_API_VERSION", "2024-08-01-preview")
        
        # Azure OpenAI - Embeddings
        self.embedding_endpoint = os.getenv("EMBEDDING_ENDPOINT")
        self.embedding_api_key = os.getenv("EMBEDDING_API_KEY")
        self.embedding_deployment = os.getenv("EMBEDDING_DEPLOYMENT", "text-embedding-ada-002")
        self.embedding_api_version = os.getenv("EMBEDDING_API_VERSION", "2023-05-15")
    
    def validate(self, check_embedding: bool = True) -> bool:
        """Gerekli konfigürasyon değişkenlerini kontrol et"""
        required = {
            "SEARCH_ENDPOINT": self.search_endpoint,
            "SEARCH_API_KEY": self.search_api_key,
            "INDEX_NAME": self.index_name,
            "OPENAI_ENDPOINT": self.openai_endpoint,
            "OPENAI_API_KEY": self.openai_api_key,
            "OPENAI_DEPLOYMENT": self.openai_deployment
        }
        
        if check_embedding:
            required.update({
                "EMBEDDING_ENDPOINT": self.embedding_endpoint,
                "EMBEDDING_API_KEY": self.embedding_api_key,
                "EMBEDDING_DEPLOYMENT": self.embedding_deployment
            })
        
        missing = [k for k, v in required.items() if not v]
        return len(missing) == 0
