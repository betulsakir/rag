

from typing import Dict, Any, Callable
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


def create_general_team_node(llm, get_system_prompt: Callable, get_chat_history: Callable):

    
    def general_team_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """General Answer Team node - genel sorulara cevap verir"""
        rewritten_question = state.get("rewritten_question", state.get("original_question", ""))
        
        chat_history = get_chat_history(max_messages=6)
        
        general_prompt = ChatPromptTemplate.from_messages([
            ("system", get_system_prompt() + """
            
GENEL SORULAR İÇİN:
- Nazik ve yardımcı ol
- Türkçe, net ve kısa yanıtlar ver
- Doküman bilgisi gerektirmeyen sorulara cevap ver
- Eğer doküman gerekiyorsa, bunu belirt ama genel bir cevap ver"""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{question}")
        ])
        
        try:
            chain = general_prompt | llm
            response = chain.invoke({
                "question": rewritten_question,
                "chat_history": chat_history
            })
            state["general_answer"] = response.content.strip()
        except Exception as e:
            state["general_answer"] = f"Genel cevap oluşturulamadı: {str(e)}"
        
        return state
    
    return general_team_node

