

from typing import Dict, Any, Tuple, Callable


def create_retriever_node(search_manager) -> Tuple[Callable, Callable]:
    """
    Retriever agent'ı oluştur.
    
    Args:
        search_manager: AzureSearchManager instance
        
    Returns:
        (node_func, route_func) tuple
    """
    
    def retriever_node(state: Dict[str, Any]) -> Dict[str, Any]:
  
        question = state.get("rewritten_question") or state.get("original_question", "")
        
        try:
            domain = state.get("detected_domain")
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
            
            print(f"🔍 Retriever: {len(results)} doküman bulundu")
            
        except Exception as e:
            print(f"⚠️  Retriever hatası: {e}")
            state["retrieved_docs"] = []
        
        return state
    
    def route_func(state: Dict[str, Any]) -> str:
        """Her zaman composer'a git"""
        return "composer"
    
    return retriever_node, route_func
