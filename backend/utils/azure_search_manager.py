"""Azure AI Search Manager - Hibrit Search"""
import json
from typing import List, Dict, Any

from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex, SearchField, SearchFieldDataType,
    VectorSearch, VectorSearchProfile, HnswAlgorithmConfiguration
)
from azure.search.documents.models import VectorizedQuery
from azure.core.credentials import AzureKeyCredential


class AzureSearchManager:
    """Azure AI Search - Hibrit Search (BM25 + HNSW + RRF)"""
    
    def __init__(self, endpoint: str, api_key: str, index_name: str, 
                 embedding_client=None, embedding_model: str = None):
        self.endpoint = endpoint
        self.index_name = index_name
        credential = AzureKeyCredential(api_key)
        
        self.index_client = SearchIndexClient(endpoint=endpoint, credential=credential)
        self.search_client = SearchClient(endpoint=endpoint, index_name=index_name, credential=credential)
        
        self.embedding_client = embedding_client
        self.embedding_model = embedding_model
    
    def create_index(self) -> bool:
        """Index oluştur"""
        try:
            fields = [
                SearchField(name="id", type=SearchFieldDataType.String, key=True),
                SearchField(name="product_name", type=SearchFieldDataType.String, searchable=True),
                SearchField(name="category", type=SearchFieldDataType.String, filterable=True, searchable=True),
                SearchField(name="section", type=SearchFieldDataType.String, searchable=True),
                SearchField(name="content", type=SearchFieldDataType.String, searchable=True),
                SearchField(
                    name="content_vector",
                    type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    vector_search_dimensions=1536,
                    vector_search_profile_name="vector-profile"
                )
            ]
            
            vector_search = VectorSearch(
                algorithms=[HnswAlgorithmConfiguration(
                    name="hnsw-algorithm",
                    parameters={"m": 4, "efConstruction": 400, "efSearch": 500, "metric": "cosine"}
                )],
                profiles=[VectorSearchProfile(name="vector-profile", algorithm_configuration_name="hnsw-algorithm")]
            )
            
            index = SearchIndex(name=self.index_name, fields=fields, vector_search=vector_search)
            self.index_client.create_or_update_index(index)
            return True
        except Exception as e:
            print(f"❌ Index hatası: {e}")
            return False
    
    def delete_index(self) -> bool:
        """Index sil"""
        try:
            self.index_client.delete_index(self.index_name)
            return True
        except:
            return False
    
    def get_document_count(self) -> int:
        """Döküman sayısı"""
        try:
            results = self.search_client.search(search_text="*", select=["id"], top=0, include_total_count=True)
            return results.get_count()
        except:
            return 0
    
    def chunk_json(self, json_file: str) -> List[Dict[str, Any]]:
        """JSON'u chunk'lara böl"""
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        documents = []
        doc_id = 1
        
        for product in data['urunler']:
            product_name = f"{product['marka']} {product['model']}"
            category = product['kategori']
            
            for section_name, section_content in product['kullanim_kilavuzu'].items():
                if isinstance(section_content, dict):
                    for key, value in section_content.items():
                        if isinstance(value, dict):
                            content = f"Problem: {value.get('problem', '')}. Çözüm: {value.get('cozum', '')}"
                        else:
                            content = f"{key.replace('_', ' ')}: {value}"
                        
                        documents.append({
                            "id": f"doc_{doc_id}",
                            "product_name": product_name,
                            "category": category,
                            "section": section_name.replace('_', ' '),
                            "content": content
                        })
                        doc_id += 1
        
        return documents
    
    def create_embeddings(self, documents: List[Dict[str, Any]], 
                         embedding_client, embedding_model: str) -> bool:
        """Embedding oluştur"""
        total = len(documents)
        for i, doc in enumerate(documents, 1):
            try:
                response = embedding_client.embeddings.create(model=embedding_model, input=doc["content"])
                doc["content_vector"] = response.data[0].embedding
                if i % 50 == 0 or i == total:
                    print(f"   {i}/{total}")
            except Exception as e:
                print(f"❌ Embedding hatası: {e}")
                return False
        return True
    
    def get_embedding(self, text: str) -> List[float]:
        """Text'i embedding'e çevir"""
        if not self.embedding_client or not self.embedding_model:
            raise ValueError("Embedding client/model belirtilmedi")
        response = self.embedding_client.embeddings.create(model=self.embedding_model, input=text)
        return response.data[0].embedding
    
    def upload_documents(self, documents: List[Dict[str, Any]]) -> bool:
        """Dökümanları yükle"""
        try:
            result = self.search_client.upload_documents(documents=documents)
            success = sum(1 for r in result if r.succeeded)
            print(f"✅ Yüklendi: {success}/{len(documents)}")
            return success == len(documents)
        except Exception as e:
            print(f"❌ Yükleme hatası: {e}")
            return False
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Arama yap"""
        query_vector = self.get_embedding(query)
        results = self.hybrid_search(query, query_vector, top=top_k)
        
        docs = []
        for r in results:
            docs.append({
                "id": r.get("id", "N/A"),
                "product": r.get("product_name", "N/A"),
                "category": r.get("category", "N/A"),
                "section": r.get("section", "N/A"),
                "content": r.get("content", "N/A"),
                "score": r.get("@search.score", 0)
            })
        return docs
    
    def hybrid_search(self, query: str, query_vector: List[float], top: int = 5) -> List[Dict[str, Any]]:
        """Hibrit search: BM25 + HNSW + RRF"""
        try:
            vector_query = VectorizedQuery(vector=query_vector, k_nearest_neighbors=top, fields="content_vector")
            results = self.search_client.search(
                search_text=query,
                vector_queries=[vector_query],
                select=["product_name", "category", "section", "content"],
                top=top
            )
            return [dict(r) for r in results]
        except Exception as e:
            print(f"❌ Arama hatası: {e}")
            return []
    
    def rebuild_index_with_embeddings(self, json_file: str, embedding_client, embedding_model: str) -> bool:
        """Index'i sıfırdan oluştur"""

        self.delete_index()
        if not self.create_index():
            return False
        
        documents = self.chunk_json(json_file)
        if not documents:
            print("❌ Chunk oluşturulamadı")
            return False
        

        if not self.create_embeddings(documents, embedding_client, embedding_model):
            return False

        if not self.upload_documents(documents):
            return False
        
        count = self.get_document_count()
        return True


if __name__ == "__main__":
    """Index oluşturucu - Kullanım: python -m backend.utils.azure_search_manager"""
    import sys
    from pathlib import Path
    from backend.core.config_manager import ConfigManager
    from openai import AzureOpenAI
    
    
    config = ConfigManager()
    if not config.validate(check_embedding=True):
        print("❌ Config hatası!")
        sys.exit(1)
    
    search_manager = AzureSearchManager(
        endpoint=config.search_endpoint,
        api_key=config.search_api_key,
        index_name=config.index_name
    )
    
    embedding_client = AzureOpenAI(
        api_key=config.embedding_api_key,
        api_version=config.embedding_api_version,
        azure_endpoint=config.embedding_endpoint
    )
    
    json_file = Path(__file__).parent.parent.parent / "data" / "kullanim_kilavuzu.json"
    if not json_file.exists():
        print(f"❌ JSON bulunamadı: {json_file}")
        sys.exit(1)
    
    try:
        success = search_manager.rebuild_index_with_embeddings(
            json_file=str(json_file),
            embedding_client=embedding_client,
            embedding_model=config.embedding_deployment
        )
        
        if success:
            print("🎉 Başarılı! Uygulama: python main.py\n")
        else:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⚠️ İptal edildi")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Hata: {e}")
        sys.exit(1)
