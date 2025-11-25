"""
Supervisor Agent - Routing kararı verir

Sorgunun tipine göre hangi agent'a gideceğine karar verir.
"""

from typing import Dict, Any, Tuple, Callable
from langchain_core.prompts import ChatPromptTemplate


def _normalize_domain_label(raw_label: str) -> str:
    """LLM çıktılarını sabit domain etiketlerine indirger"""
    if not raw_label:
        return "general"
    label = raw_label.strip().lower()
    translations = str.maketrans({
        "ğ": "g",
        "ı": "i",
        "ş": "s",
        "ç": "c",
        "ö": "o",
        "ü": "u"
    })
    label = label.translate(translations)
    if "sanat" in label or "art" in label:
        return "sanat"
    if any(keyword in label for keyword in ["saglik", "health", "medical"]):
        return "saglik"
    return "general"


def create_supervisor_node(llm) -> Tuple[Callable, Callable]:
    """
    Supervisor agent'ı oluştur.
    
    Args:
        llm: LLM instance
        
    Returns:
        (node_func, route_func) tuple
    """
    
    # Routing classification prompt
    classify_prompt = ChatPromptTemplate.from_messages([
        ("system", """Sen bir sorgu sınıflandırma uzmanısın.

Kullanıcının sorusuna bak ve şu kararlardan birini ver:

1. "retriever" - Normal soru, doküman araması gerekli

KURALLAR:
- Çoğu soru için "retriever" yeterli

- Tek kelime cevap ver: retriever """),
        ("user", "Soru: {question}\n\nKarar:")
    ])

    # Domain detection prompt
    domain_prompt = ChatPromptTemplate.from_messages([
        ("system", """Sana verilen soruyu incele ve aşağıdaki domain seçeneklerinden
yalnızca birini yaz:

1. "saglik"  - Hastalık, tedavi, psikoloji, beslenme, tıp vb.
2. "sanat"   - Sanat terapisi, sanat tarihi, estetik, eserler vb.
3. "general" - Yukarıdakiler dışında kalıyorsa

Tek kelime döndür."""),
        ("user", "Soru: {question}\n\nDomain:")
    ])
    
    def supervisor_node(state: Dict[str, Any]) -> Dict[str, Any]:

        question = state.get("rewritten_question") or state.get("original_question", "")
        
        try:
            chain = classify_prompt | llm
            response = chain.invoke({"question": question})
            
            decision = response.content.strip().lower()
            if decision not in ["retriever", "both"]:
                decision = "retriever"
            
            state["team_decision"] = decision
            
            print(f"🎯 Supervisor: {decision}")
            
        except Exception as e:
            print(f"⚠️  Supervisor hatası: {e}")
            state["team_decision"] = "retriever"
        
        # Domain tespiti
        try:
            domain_chain = domain_prompt | llm
            domain_response = domain_chain.invoke({"question": question})
            detected = _normalize_domain_label(domain_response.content)
            state["detected_domain"] = detected
            print(f"🗂️  Domain: {detected}")
        except Exception as e:
            print(f"⚠️  Domain sınıflandırma hatası: {e}")
            state["detected_domain"] = "general"
        
        return state
    
    def route_func(state: Dict[str, Any]) -> str:
        """Routing fonksiyonu"""
        return state.get("team_decision", "retriever")
    
    return supervisor_node, route_func
