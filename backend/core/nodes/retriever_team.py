
from typing import Dict, Any


def create_retriever_team_node(hybrid_search):
 
    
    def retriever_team_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Retriever Team node - hibrit arama yapar"""
        rewritten_question = state.get("rewritten_question", state.get("original_question", ""))
        
        try:
            # Hibrit arama yap
            docs = hybrid_search.search(query=rewritten_question, top_k=5)
            
            if docs:
                print(f"   İlk doküman: {docs[0].get('product', 'N/A')}")
            state["retrieved_docs"] = docs
        except Exception as e:
            print(f"❌ Retriever HATA: {e}")
            import traceback
            traceback.print_exc()
            state["retrieved_docs"] = []
        
        return state
    
    def route_after_retriever(state: Dict[str, Any]) -> str:
        """Retriever Team'den sonra ne yapılacak?"""
        decision = state.get("team_decision", "retriever")
        
        if decision == "both":
            return "general"
        else:
            return "composer"
    
    return retriever_team_node, route_after_retriever

