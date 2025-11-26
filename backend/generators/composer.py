"""
Composer Agent - Final cevabı oluşturur

Retrieve edilen dokümanlardan kullanıcıya cevap hazırlar.
"""

from typing import Dict, Any, Callable, Optional
from langchain_core.prompts import ChatPromptTemplate


def create_composer_node(
    llm,
    get_system_prompt: Callable[[Optional[str]], str],
    get_chat_history: Optional[Callable] = None
):
    """
    Composer agent'ı oluştur.
    
    Args:
        llm: LLM instance
        get_system_prompt: Domain'e göre sistem prompt'unu getiren fonksiyon (domain parametresi alır)
        get_chat_history: Chat geçmişini getiren fonksiyon
        
    Returns:
        Node fonksiyonu
    """
    
    # Compose prompt
    compose_prompt = ChatPromptTemplate.from_messages([
        ("system", "{system_prompt}"),
        ("user", """Soru: {question}

KAYNAKLAR:
{sources_text}

{history_text}

Lütfen sadece kaynaklardaki bilgileri kullanarak cevap ver.""")
    ])
    
    def composer_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Final cevabı oluştur"""
        question = state.get("original_question", "")
        docs = state.get("retrieved_docs", [])
        
        # Domain al (domain-specific prompt için)
        domain = state.get("detected_domain", "general")
        
        # Kaynakları formatla
        if not docs:
            state["final_answer"] = "Bu konuda bilgi bulunamadı."
            state["sources"] = []
            return state
        
        sources_text = ""
        sources_list = []
        
        for i, doc in enumerate(docs[:5], 1):
            content = doc.get("content", "")
            title = doc.get("title", doc.get("source", f"Kaynak {i}"))
            score = doc.get("@search.score", 0)
            
            sources_text += f"\n[Kaynak {i}] {title}\n{content[:500]}\n"
            sources_list.append({
                "title": title,
                "content": content[:200],
                "score": round(score, 2)
            })
        
        # Chat history
        history_text = ""
        if get_chat_history:
            history = get_chat_history(max_messages=4)
            if history:
                history_text = "\nÖNCEKİ KONUŞMA:\n"
                for msg in history[-2:]:
                    role = "Sen" if msg.get("role") == "assistant" else "Kullanıcı"
                    content = msg.get("content", msg.get("message", ""))[:100]
                    history_text += f"{role}: {content}\n"
        
        # Cevap oluştur (domain-specific prompt ile)
        try:
            # Domain'e göre system prompt al
            system_prompt_text = get_system_prompt(domain)
            
            chain = compose_prompt | llm
            response = chain.invoke({
                "system_prompt": system_prompt_text,
                "question": question,
                "sources_text": sources_text,
                "history_text": history_text
            })
            
            answer = response.content.strip()
            state["final_answer"] = answer
            state["sources"] = sources_list
            
            print(f"✅ Composer: Cevap oluşturuldu ({len(answer)} karakter, domain: {domain})")
            
        except Exception as e:
            print(f"⚠️  Composer hatası: {e}")
            state["final_answer"] = f"Cevap oluşturulamadı: {str(e)}"
            state["sources"] = []
        
        return state
    
    return composer_node
