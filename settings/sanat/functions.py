"""
Sanat Domain - Helper Functions
RAG işlemleri için yardımcı fonksiyonlar.
"""

from typing import List, Dict, Any


def preprocess_art_text(text: str) -> str:
    """
    Sanat metinlerini önişle.
    
    Args:
        text: Ham metin
        
    Returns:
        str: İşlenmiş metin
    """
    # Basit: Sadece lowercase (TF-IDF ve search için yeterli)
    text = text.lower()
    
    return text


def validate_art_content(chunk: Dict[str, Any]) -> bool:
    """
    Sanat içeriğinin kalitesini kontrol et.
    
    Args:
        chunk: Doküman chunk'ı
        
    Returns:
        bool: Geçerli mi?
    """
    content = chunk.get("content", "")
    
    # Sadece minimum uzunluk kontrolü yap
    # Her chunk'ta keyword olmayabilir (geçiş metinleri, bağlantı cümleleri olabilir)
    if len(content) < 20:
        return False
    
    return True


def enrich_art_metadata(chunk: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanat chunk'ına özel metadata ekle.
    
    NOT: Anahtar kelimeler TF-IDF ile zaten eklendi, burada ek bilgiler ekliyoruz.
    
    Args:
        chunk: Doküman chunk'ı
        
    Returns:
        Dict: Zenginleştirilmiş chunk
    """
    content = chunk.get("content", "")
    
    # İçerik tipini belirle
    if "tablo" in content.lower() or chunk.get("type") == "table":
        chunk["metadata"]["content_subtype"] = "table"
    elif "görsel" in content.lower() or "resim" in content.lower() or chunk.get("type") == "image":
        chunk["metadata"]["content_subtype"] = "image"
    else:
        chunk["metadata"]["content_subtype"] = "text"
    
    return chunk

