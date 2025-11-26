"""
Document Retriever Node - Doküman arama ve tool call detection
"""

from typing import Dict, Any
from langchain_core.messages import AIMessage


def create_document_retriever_node(search_manager, llm, get_chat_history=None, get_system_prompt=None):
    """
    Document Retriever node'u oluştur.
    
    Args:
        search_manager: AzureSearchManager instance
        llm: LLM instance
        get_chat_history: Chat geçmişini getiren fonksiyon
        get_system_prompt: System prompt getiren fonksiyon
        
    Returns:
        Document retriever node fonksiyonu
    """
    
    def document_retriever_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Dokümanları ara ve tool call tespit et"""
        question = state.get("rewritten_question") or state.get("original_question", "")
        domain = state.get("detected_domain", "general")
        
        # Tool call detection - şimdilik basit implementasyon
        # Eğer soru tool gerektiriyorsa tool_call_detected = True
        tool_call_detected = False
        
        # Dokümanları ara
        try:
            filter_expr = None
            if domain == "sanat":
                filter_expr = "domain eq 'sanat'"
            elif domain == "saglik":
                filter_expr = "domain eq 'saglik' or domain eq 'sağlık'"
            
            # Hybrid search
            results = search_manager.hybrid_search(
                query=question,
                top=5,
                filter_expr=filter_expr
            )
            
            state["retrieved_docs"] = results
            
            # Eğer doküman bulunamadıysa veya yetersizse tool call yapılabilir
            if not results or len(results) < 2:
                tool_call_detected = True
                print(f"🔍 Document Retriever: Yetersiz sonuç, tool call gerekli")
            else:
                print(f"🔍 Document Retriever: {len(results)} doküman bulundu (domain: {domain})")
        
        except Exception as e:
            print(f"⚠️  Document Retriever hatası: {e}")
            state["retrieved_docs"] = []
            tool_call_detected = True
        
        state["tool_call_detected"] = tool_call_detected
        
        return state
    
    return document_retriever_node

