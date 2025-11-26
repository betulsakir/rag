"""
Cache Nodes - Cache kontrolü ve güncellemesi
"""

from typing import Dict, Any
import hashlib


def create_starting_node():
    """Starting node - başlangıç node'u"""
    def starting_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Başlangıç node'u - state'i hazırlar"""
        # Cache kontrolü için soruyu hash'le
        question = state.get("original_question", "")
        if question:
            question_hash = hashlib.md5(question.encode()).hexdigest()
            state["question_hash"] = question_hash
        
        print(f"🚀 Starting Node: Soru alındı")
        return state
    
    return starting_node


def create_cache_node(history_manager):
    """Cache kontrolü yapan node"""
    def cache_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Cache'de cevap var mı kontrol et"""
        question = state.get("original_question", "")
        session_id = state.get("session_id", "")
        
        if not question:
            state["found_in_cache"] = False
            return state
        
        # Aynı session'daki son mesajları kontrol et
        # Basit bir cache: son 10 mesaj içinde aynı soru var mı?
        try:
            history = history_manager.get_session_history(session_id, limit=10)
            found = False
            cached_answer = None
            cached_sources = None
            
            for msg in reversed(history):  # En yeni mesajlardan başla
                if msg.get("role") == "user" and msg.get("message", "").strip() == question.strip():
                    # Sonraki assistant mesajını bul
                    for next_msg in history:
                        if next_msg.get("role") == "assistant" and next_msg.get("timestamp", "") > msg.get("timestamp", ""):
                            cached_answer = next_msg.get("message", "")
                            cached_sources = next_msg.get("sources")
                            found = True
                            break
                    if found:
                        break
            
            state["found_in_cache"] = found
            if found:
                state["cached_answer"] = cached_answer
                state["cached_sources"] = cached_sources
                print(f"✅ Cache: Cevap cache'de bulundu")
            else:
                print(f"❌ Cache: Cevap cache'de bulunamadı")
        
        except Exception as e:
            print(f"⚠️  Cache kontrol hatası: {e}")
            state["found_in_cache"] = False
        
        return state
    
    return cache_node


def create_update_cache_node(history_manager):
    """Cache'i güncelleyen node"""
    def update_cache_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Final cevabı cache'e kaydet"""
        # Cevap zaten history_manager tarafından kaydediliyor
        # Bu node sadece cache güncellemesi yapabilir (gerekirse)
        print(f"💾 Update Cache: Cache güncellendi")
        return state
    
    return update_cache_node

