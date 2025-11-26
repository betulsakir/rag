"""
Rewriter Agent - Sorguyu iyileştirir

Kullanıcı sorusunu daha arama dostu hale getirir.
"""

from typing import Dict, Any, Callable, Optional
from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate


def create_rewriter_node(llm, get_chat_history: Optional[Callable] = None, get_rewrite_prompt: Optional[Callable] = None):
    """
    Rewriter agent'ı oluştur.
    
    Args:
        llm: LLM instance
        get_chat_history: Chat geçmişini getiren fonksiyon
        get_rewrite_prompt: Domain'e göre rewrite prompt'u getiren fonksiyon
        
    Returns:
        Node fonksiyonu
    """
    
    def rewriter_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Soruyu iyileştir"""
        messages = state.get("messages", [])
        if not messages:
            return state
        
        last_message = messages[-1]
        if not isinstance(last_message, HumanMessage):
            return state
        
        question = last_message.content
        state["original_question"] = question
        
        # Domain al (eğer varsa)
        domain = state.get("detected_domain", "general")
        
        # Domain-specific rewrite prompt al
        rewrite_prompt_text = ""
        if get_rewrite_prompt:
            rewrite_prompt_text = get_rewrite_prompt(domain)
        else:
            rewrite_prompt_text = """Sen bir soru iyileştirme uzmanısın.
        
Görevin: Kullanıcının sorusunu daha net ve arama dostu hale getirmek.

KURALLAR:
1. Sorunun ana amacını koru
2. Belirsiz ifadeleri netleştir
3. Eksik bağlamı tamamla
4. Kısa ve öz tut
5. Türkçe yaz"""
        
        # Chat history'den context al
        context_info = ""
        if get_chat_history:
            history = get_chat_history(max_messages=4)
            if history:
                context_info = "\nÖNCEKİ KONUŞMA:\n"
                for msg in history[-3:]:  # Son 3 mesaj
                    role = "User" if msg.get("role") == "user" else "Assistant"
                    content = msg.get("content", msg.get("message", ""))[:100]
                    context_info += f"{role}: {content}\n"
        
        # Dynamic prompt oluştur
        rewrite_prompt = ChatPromptTemplate.from_messages([
            ("system", rewrite_prompt_text + "\n\n{context_info}"),
            ("user", "Soru: {question}\n\nİyileştirilmiş soru:")
        ])
        
        # Soruyu iyileştir
        try:
            chain = rewrite_prompt | llm
            response = chain.invoke({
                "question": question,
                "context_info": context_info
            })
            
            rewritten = response.content.strip()
            state["rewritten_question"] = rewritten
            
            print(f"📝 Rewriter:")
            print(f"   Orijinal: {question}")
            print(f"   İyileştirilmiş: {rewritten}")
            
        except Exception as e:
            print(f"⚠️  Rewriter hatası: {e}")
            state["rewritten_question"] = question
        
        return state
    
    return rewriter_node
