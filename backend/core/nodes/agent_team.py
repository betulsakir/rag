
from typing import Dict, Any, Callable, List
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from backend.core.tools import ALL_TOOLS


def create_agent_team_node(llm_with_tools, get_system_prompt: Callable, get_chat_history: Callable):
    
    def agent_team_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Agent Team node - tools kullanarak akıllı cevaplar verir
        
        Bu node:
        1. LLM'e tools ile soruyu sorar
        2. LLM tool kullanmaya karar verirse tool call yapar
        3. Tool execution node'a geçer
        """
        rewritten_question = state.get("rewritten_question", state.get("original_question", ""))
        chat_history = get_chat_history(max_messages=6)

        agent_prompt = ChatPromptTemplate.from_messages([
            ("system", get_system_prompt() + """
            
AGENT MODU - TOOLS KULLANIMI:
Sen bir agent'sın ve aşağıdaki tools'ları kullanabilirsin:

1. document_search: Doküman araması yap (query, top_k)
2. get_product_info: Ürün bilgisi al (product_id)
3. calculate: Matematiksel hesaplama yap (expression)
4. list_all_products: Tüm ürünleri listele

KURALLAR:
- Eğer kullanıcı ürün bilgisi istiyorsa → get_product_info veya document_search kullan
- Eğer hesaplama gerekiyorsa → calculate kullan
- Eğer ürün listesi istiyorsa → list_all_products kullan
- Tools kullanmadan da cevap verebilirsin (genel sorular için)

Tools kullanmak istiyorsan, tool call yap. Aksi halde direkt cevap ver."""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{question}")
        ])
        
        try:
            # Eğer agent_messages zaten varsa (tool executor'dan geldiyse), onları kullan
            if state.get("agent_messages"):
                messages = state["agent_messages"]
            else:
                # İlk çağrı - messages oluştur
                messages = []
                
                # Chat history ekle (sadece son birkaç mesaj, tool messages'ları dahil etme)
                from langchain_core.messages import BaseMessage
                for msg in chat_history:
                    # BaseMessage instance ise direkt ekle
                    if isinstance(msg, BaseMessage):
                        messages.append(msg)
                    elif hasattr(msg, 'type'):
                        if msg.type == "human":
                            messages.append(HumanMessage(content=msg.content))
                        elif msg.type == "ai":
                            messages.append(AIMessage(content=msg.content))
                    else:
                        # Dict format
                        if msg.get("role") == "user":
                            messages.append(HumanMessage(content=msg.get("content", "")))
                        elif msg.get("role") == "assistant":
                            messages.append(AIMessage(content=msg.get("content", "")))
                
                # Son soruyu ekle
                messages.append(HumanMessage(content=rewritten_question))
            
            # LLM'e sor (tools ile)
            response = llm_with_tools.invoke(messages)
            
            # Response'u state'e ekle
            state["agent_messages"] = messages + [response]
            
            # Eğer tool call varsa, tool_calls field'ına ekle
            tool_calls = []
            if hasattr(response, 'tool_calls') and response.tool_calls:
                # LangChain tool_calls formatını parse et
                for tool_call in response.tool_calls:
                    tool_calls.append({
                        "name": tool_call.get("name", ""),
                        "args": tool_call.get("args", {}),
                        "id": tool_call.get("id", "")
                    })
                
                state["tool_calls"] = tool_calls
                print(f"🤖 Agent: {len(tool_calls)} tool call yapıldı")
                for tc in tool_calls:
                    print(f"   → {tc['name']}({tc.get('args', {})})")
            else:
                # Tool call yok, direkt cevap var (final answer)
                state["tool_calls"] = []
                agent_answer = response.content.strip() if hasattr(response, 'content') else str(response)
                state["agent_answer"] = agent_answer
                print(f"🤖 Agent: Final cevap verildi ({len(agent_answer)} karakter)")
            
        except Exception as e:
            print(f"❌ Agent Team HATA: {e}")
            import traceback
            traceback.print_exc()
            state["tool_calls"] = []
            state["agent_answer"] = f"Agent hatası: {str(e)}"
            state["agent_messages"] = state.get("agent_messages", [])
        
        return state
    
    return agent_team_node

