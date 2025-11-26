

from typing import Dict, Any, Callable
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


def create_composer_node(llm, get_system_prompt: Callable, get_chat_history: Callable):

    
    def composer_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Composer node - final cevabı oluşturur"""
        original_question = state.get("original_question", "")
        rewritten_question = state.get("rewritten_question", original_question)
        retrieved_docs = state.get("retrieved_docs", [])
        general_answer = state.get("general_answer", "")
        agent_answer = state.get("agent_answer", "")
        agent_messages = state.get("agent_messages", [])
        team_decision = state.get("team_decision", "retriever")
        
        print(f"✍️ Composer: {len(retrieved_docs)} doküman, agent_answer={bool(agent_answer)}")
        
        # Chat geçmişini yükle (database'den)
        try:
            chat_history = get_chat_history(max_messages=6)
            print(f"   Chat history: {len(chat_history)} mesaj")
        except:
            chat_history = []
        
        # Eğer agent_answer varsa (tool kullanıldıysa), onu kullan
        if agent_answer:
            print(f"   Agent cevabı kullanılıyor: {len(agent_answer)} karakter")
            state["final_answer"] = agent_answer
            state["sources"] = []  # Agent tools kullandı, sources yok
            return state
        
        # Dokümanları formatla
        context_text = ""
        if retrieved_docs:
            context_text = "\n\nKAYNAKLAR:\n"
            for i, doc in enumerate(retrieved_docs, 1):
                context_text += f"\n{i}. {doc.get('product', 'N/A')} - {doc.get('section', 'N/A')}\n"
                context_text += f"   {doc.get('content', '')[:500]}...\n"
        
        # Agent messages varsa (tool sonuçları), onları da ekle
        agent_context = ""
        if agent_messages:
            agent_context = "\n\nAGENT TOOL SONUÇLARI:\n"
            for msg in agent_messages:
                if hasattr(msg, 'content'):
                    agent_context += f"{msg.content}\n"
        
        # Composer prompt
        composer_prompt = ChatPromptTemplate.from_messages([
            ("system", get_system_prompt() + """
            
FİNAL CEVAP OLUŞTURMA:
1. KAYNAKLARDA bulunan bilgileri kullan (eğer varsa)
2. Genel cevabı da dikkate al (eğer varsa)
3. Agent tool sonuçlarını kullan (eğer varsa)
4. Kullanıcı sorusuna net, kısa ve doğru cevap ver
5. Kaynakları belirt (hangi ürün, hangi bölüm)
6. Türkçe, nazik ve yardımcı ol

KURALLAR:
- YALNIZCA verilen KAYNAKLARDA bulunan bilgileri kullan
- Kaynaklardaki bilgileri AYNEN kullan, ekleme yapma
- Kaynaklarda bilgi yoksa "Bu konuda bilgi bulunamadı" de
- Genel cevap varsa ve doküman yoksa, genel cevabı kullan
- Agent tool sonuçları varsa, onları da kullan""" + context_text + agent_context),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{question}")
        ])
        
        try:
            chain = composer_prompt | llm
            response = chain.invoke({
                "question": rewritten_question,
                "chat_history": chat_history
            })
            
            final_answer = response.content.strip()
            state["final_answer"] = final_answer
            
            # Sources'u formatla
            sources = []
            for doc in retrieved_docs:
                sources.append({
                    "id": doc.get("id", "N/A"),
                    "product": doc.get("product", "N/A"),
                    "category": doc.get("category", "N/A"),
                    "section": doc.get("section", "N/A"),
                    "content": doc.get("content", "N/A"),
                    "score": doc.get("score", 0)
                })
            state["sources"] = sources
            
        except Exception as e:
            state["final_answer"] = f"Cevap oluşturulamadı: {str(e)}"
            state["sources"] = []
        
        return state
    
    return composer_node

