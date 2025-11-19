"""
LangChain Tools - Agent araçları
Bu dosya gelecekte agent-based yaklaşım için kullanılabilir.
"""

from typing import Optional, List, Dict, Any
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from backend.utils.azure_search_manager import AzureSearchManager
from backend.core.config_manager import ConfigManager
from openai import AzureOpenAI


class SearchInput(BaseModel):
    """Arama tool'u için input modeli"""
    query: str = Field(description="Arama sorgusu")
    top_k: int = Field(default=5, description="Döndürülecek sonuç sayısı (varsayılan: 5)")


class ProductInfoInput(BaseModel):
    """Ürün bilgisi tool'u için input modeli"""
    product_id: str = Field(description="Ürün ID'si (örn: KA001)")


class CalculationInput(BaseModel):
    """Hesaplama tool'u için input modeli"""
    expression: str = Field(description="Hesaplanacak matematiksel ifade (örn: 2+2, 100*0.18)")


@tool("document_search", args_schema=SearchInput)
def document_search_tool(query: str, top_k: int = 5) -> str:
    """Doküman arama tool'u"""
    try:
        # Config ve embedding client oluştur
        config = ConfigManager()
        embedding_client = AzureOpenAI(
            api_key=config.embedding_api_key,
            api_version=config.embedding_api_version,
            azure_endpoint=config.embedding_endpoint
        )
        
        # Hibrit search manager kullan
        hybrid_search = AzureSearchManager(
            endpoint=config.search_endpoint,
            api_key=config.search_api_key,
            index_name=config.index_name,
            embedding_client=embedding_client,
            embedding_model=config.embedding_deployment
        )
        docs = hybrid_search.search(query, top_k=top_k)
        
        import json
        return json.dumps(docs, ensure_ascii=False, indent=2)
        
    except Exception as e:
        return f"Arama hatası: {str(e)}"


@tool("get_product_info", args_schema=ProductInfoInput)
def get_product_info_tool(product_id: str) -> str:
    """Ürün bilgisi tool'u"""
    try:
        import json
        from pathlib import Path
        
        # JSON dosyasını oku
        json_file = Path(__file__).parent.parent.parent.parent / "data" / "kullanim_kilavuzu.json"
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Ürünü bul
        for product in data.get('urunler', []):
            if product.get('urun_id') == product_id:
                return json.dumps(product, ensure_ascii=False, indent=2)
        
        return f"Ürün bulunamadı: {product_id}"
        
    except Exception as e:
        return f"Ürün bilgisi hatası: {str(e)}"


@tool("calculate", args_schema=CalculationInput)
def calculate_tool(expression: str) -> str:
    """Hesaplama tool'u"""
    try:
        # Güvenlik: Sadece sayılar ve temel operatörler
        allowed_chars = set('0123456789+-*/.() ')
        if not all(c in allowed_chars for c in expression):
            return "Güvenlik: Sadece matematiksel ifadeler kullanılabilir."
        
        result = eval(expression)
        return f"Hesaplama sonucu: {result}"
    except Exception as e:
        return f"Hesaplama hatası: {str(e)}"


@tool("list_all_products")
def list_all_products_tool() -> str:
    """Tüm ürünleri listele tool'u"""
    try:
        import json
        from pathlib import Path
        
        json_file = Path(__file__).parent.parent.parent.parent / "data" / "kullanim_kilavuzu.json"
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        products = []
        for product in data.get('urunler', []):
            products.append({
                "urun_id": product.get('urun_id'),
                "kategori": product.get('kategori'),
                "marka": product.get('marka'),
                "model": product.get('model')
            })
        
        return json.dumps(products, ensure_ascii=False, indent=2)
        
    except Exception as e:
        return f"Ürün listesi hatası: {str(e)}"


ALL_TOOLS = [
    document_search_tool,
    get_product_info_tool,
    calculate_tool,
    list_all_products_tool
]

