"""
🔧 Tool Executor Node: Tool'ları çalıştırır
Agent'ın tool call'larını execute eder ve sonuçları döndürür.
"""

from typing import Dict, Any, List
from langchain_core.messages import ToolMessage
from backend.core.tools import ALL_TOOLS


def create_tool_executor_node():
    """
    Tool Executor node factory fonksiyonu
    
    Returns:
        tool_executor_node fonksiyonu
    """
    
    # Tools'ları dict'e çevir (name -> tool mapping)
    tools_dict = {tool.name: tool for tool in ALL_TOOLS}
    
    def tool_executor_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Tool Executor node - tool call'ları execute eder
        
        Bu node:
        1. Agent'ın tool_calls'ını alır
        2. Her tool'u çalıştırır
        3. Sonuçları ToolMessage olarak state'e ekler
        """
        tool_calls = state.get("tool_calls", [])
        agent_messages = state.get("agent_messages", [])
        
        if not tool_calls:
            print("🔧 Tool Executor: Tool call yok, atlanıyor")
            return state
        
        print(f"🔧 Tool Executor: {len(tool_calls)} tool çalıştırılıyor...")
        
        tool_messages = []
        
        for tool_call in tool_calls:
            tool_name = tool_call.get("name", "")
            tool_args = tool_call.get("args", {})
            tool_call_id = tool_call.get("id", "")
            
            if not tool_name or tool_name not in tools_dict:
                print(f"⚠️ Tool '{tool_name}' bulunamadı!")
                tool_messages.append(
                    ToolMessage(
                        content=f"Tool '{tool_name}' bulunamadı",
                        tool_call_id=tool_call_id if tool_call_id else "unknown"
                    )
                )
                continue
            
            try:
                # Tool'u çalıştır
                tool = tools_dict[tool_name]
                
                # Tool args'ı düzgün formatla
                if isinstance(tool_args, str):
                    # Eğer string ise, dict'e çevirmeye çalış
                    import json
                    try:
                        tool_args = json.loads(tool_args)
                    except:
                        tool_args = {"query": tool_args}  # Varsayılan olarak query
                
                result = tool.invoke(tool_args)
                
                print(f"   ✅ {tool_name}: {str(result)[:100]}...")
                
                # ToolMessage oluştur
                tool_messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call_id if tool_call_id else "unknown"
                    )
                )
                
            except Exception as e:
                print(f"   ❌ {tool_name} hatası: {e}")
                import traceback
                traceback.print_exc()
                tool_messages.append(
                    ToolMessage(
                        content=f"Tool hatası: {str(e)}",
                        tool_call_id=tool_call_id if tool_call_id else "unknown"
                    )
                )
        
        # Tool messages'ı agent messages'a ekle
        state["agent_messages"] = agent_messages + tool_messages
        
        return state
    
    return tool_executor_node

