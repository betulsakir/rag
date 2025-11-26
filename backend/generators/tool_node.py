"""
Tool Node - Tool execution için
"""

from typing import Dict, Any, Callable


def get_document_tool_node():
    """Document retrieval tool node"""
    def tool_node_rag(state: Dict[str, Any]) -> Dict[str, Any]:
        """Tool execution node - şimdilik passthrough"""
        # Tool call tespit edildiğinde bu node çalışır
        # Document retrieval için ek işlemler yapılabilir
        print(f"🔧 Tool Node: Tool execution yapılıyor")
        
        # Tool call'dan sonra tekrar Document_Retriever'a dönecek
        # State'i güncelle
        state["tool_call_detected"] = False  # Tool execution tamamlandı
        
        return state
    
    return tool_node_rag

