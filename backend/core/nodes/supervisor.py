

from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate


def create_supervisor_node(llm):

    
    def supervisor_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Supervisor node - ekip seçimi yapar
        
        Kararlar:
        - retriever: Doküman araması gerekiyor
        - general: Genel soru, doküman gerekmez
        - both: Hem doküman hem genel bilgi gerekli
        - agent: Tools kullanımı gereken sorular (hesaplama, ürün listesi, özel aramalar)
        """
        rewritten_question = state.get("rewritten_question", state.get("original_question", ""))
        
        # Supervisor prompt
        supervisor_prompt = ChatPromptTemplate.from_messages([
            ("system", """Sen bir supervisor'sın. Kullanıcı sorularını analiz edip 
hangi ekibin cevap vereceğine karar verirsin.

Ekipler:
1. retriever: Doküman araması gereken sorular (ürün bilgisi, kullanım kılavuzu, teknik detaylar)
2. general: Genel sorular (selamlaşma, teşekkür, basit sohbet)
3. both: Hem doküman hem genel bilgi gereken karmaşık sorular
4. agent: Tools kullanımı gereken sorular (hesaplama, ürün listesi, özel aramalar, tool gerektiren işlemler)

KURALLAR:
- Ürün adı, model numarası, teknik terim varsa -> retriever
- Sadece selamlaşma, teşekkür varsa -> general
- Karmaşık sorular (hem doküman hem genel bilgi) -> both
- Hesaplama, ürün listesi, özel tool gerektiren işlemler -> agent

Sadece şu kelimelerden birini döndür: retriever, general, both, agent"""),
            ("human", "Soru: {question}\n\nKarar:")
        ])
        
        try:
            chain = supervisor_prompt | llm
            response = chain.invoke({"question": rewritten_question})
            decision = response.content.strip().lower()
            
         
            if decision not in ["retriever", "general", "both", "agent"]:
                # Varsayılan: retriever (doküman araması genelde gerekli)
                print(f"⚠️ Supervisor: Geçersiz karar '{decision}', varsayılan 'retriever' kullanılıyor")
                decision = "retriever"
            
            print(f"🎯 Supervisor: Karar = {decision}")
            state["team_decision"] = decision
        except Exception as e:
            print(f"❌ Supervisor HATA: {e}")
            # Hata durumunda varsayılan: retriever
            state["team_decision"] = "retriever"
        
        return state
    
    def route_to_team(state: Dict[str, Any]) -> str:
        """Supervisor'dan sonra hangi ekibe gidilecek?"""
        decision = state.get("team_decision", "retriever")
        return decision
    
    return supervisor_node, route_to_team

