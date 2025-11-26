"""Azure AI Search Manager - Hibrit Search"""
import json
from typing import List, Dict, Any, Optional

from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex, SearchField, SearchFieldDataType,
    VectorSearch, VectorSearchProfile, HnswAlgorithmConfiguration
)
from azure.search.documents.models import VectorizedQuery
from azure.core.credentials import AzureKeyCredential


class AzureSearchManager:
    """Sanat ve sağlık domainlerinde Azure Search yönetimi"""
    def __init__(self, endpoint: str, api_key: str, index_name: str, embedding_client=None, embedding_model: str = None):
        self.endpoint = endpoint
        self.index_name = index_name
        credential = AzureKeyCredential(api_key)
        self.index_client = SearchIndexClient(endpoint=endpoint, credential=credential)
        self.search_client = SearchClient(endpoint=endpoint, index_name=index_name, credential=credential)
        self.embedding_client = embedding_client
        self.embedding_model = embedding_model

    def create_index(self) -> bool:
        """Sanat ve sağlık için index oluştur (YORUMDA)"""
        # Index oluşturma kodu yorumda bırakıldı, mevcut index kullanılıyor.
        # try:
        #     fields = [ ... ]
        #     vector_search = VectorSearch(...)
        #     index = SearchIndex(...)
        #     self.index_client.create_or_update_index(index)
        #     return True
        # except Exception as e:
        #     print(f"❌ Index hatası: {e}")
        #     return False
        return True
    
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
        """Sanat ve sağlık JSON'unu chunk'lara böl"""
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        documents = []
        doc_id = 1
        for item in data.get('docs', []):
            documents.append({
                "id": item.get("id", f"doc_{doc_id}"),
                "content": item.get("content", ""),
                "domain": item.get("domain", ""),
                "source": item.get("source", ""),
                "page_number": item.get("page_number", 0),
                "keywords": item.get("keywords", []),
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
        """Dökümanları yükle (YORUMDA)"""
        # Döküman yükleme kodu yorumda bırakıldı, mevcut index ve dökümanlar kullanılıyor.
        # try:
        #     result = self.search_client.upload_documents(documents=documents)
        #     success = sum(1 for r in result if r.succeeded)
        #     print(f"✅ Yüklendi: {success}/{len(documents)}")
        #     return success == len(documents)
        # except Exception as e:
        #     print(f"❌ Yükleme hatası: {e}")
        #     return False
        return True
    
    def search(self, query: str, domain: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Sanat ve sağlık domaininde arama yap"""
        query_vector = self.get_embedding(query)
        filter_str = f"domain eq '{domain}'"
        try:
            vector_query = VectorizedQuery(vector=query_vector, k_nearest_neighbors=top_k, fields="content_vector")
            results = self.search_client.search(
                search_text=query,
                vector_queries=[vector_query],
                filter=filter_str,
                select=["id", "content", "domain", "source", "page_number", "keywords", "@search.score"],
                top=top_k
            )
            return [dict(r) for r in results]
        except Exception as e:
            print(f"❌ Arama hatası: {e}")
            return []
    
    def hybrid_search(self, query: str, top: int = 5, filter_expr: Optional[str] = None) -> List[Dict[str, Any]]:
        """Hibrit search: BM25 + Vector + RRF"""
        try:
            # Query embedding oluştur
            query_vector = self.get_embedding(query)
            
            # Vector query
            vector_query = VectorizedQuery(vector=query_vector, k_nearest_neighbors=top, fields="content_vector")
            
            # Search parametreleri
            search_params = {
                "search_text": query,
                "vector_queries": [vector_query],
                "select": ["id", "content", "domain", "source", "page_number", "@search.score"],
                "top": top
            }
            
            # Domain filter ekle
            if filter_expr:
                search_params["filter"] = filter_expr
            
            results = self.search_client.search(**search_params)
            
            # Sonuçları formatla
            formatted_results = []
            for r in results:
                doc = dict(r)
                # title alanı yoksa source'dan oluştur
                if "title" not in doc:
                    doc["title"] = doc.get("source", "Kaynak")
                formatted_results.append(doc)
            
            return formatted_results
        except Exception as e:
            print(f"❌ Arama hatası: {e}")
            return []
    
    def rebuild_index_with_embeddings(self, json_file: str, embedding_client, embedding_model: str) -> bool:
        """Index'i sıfırdan oluştur (YORUMDA)"""
        # Indexi yeniden oluşturma kodu yorumda bırakıldı, mevcut index ve dökümanlar kullanılıyor.
        # self.delete_index()
        # if not self.create_index():
        #     return False
        # documents = self.chunk_json(json_file)
        # if not documents:
        #     print("❌ Chunk oluşturulamadı")
        #     return False
        # if not self.create_embeddings(documents, embedding_client, embedding_model):
        #     return False
        # if not self.upload_documents(documents):
        #     return False
        # count = self.get_document_count()
        # return True
        return True


if __name__ == "__main__":
    """Index oluşturucu - Kullanım: python -m backend.utils.azure_search_manager"""
    import sys
    from pathlib import Path
    from backend.config_manager import ConfigManager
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
