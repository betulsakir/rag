
import os
from typing import TypedDict, Annotated, Sequence, Optional, Dict, Any, Literal
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, BaseMessage
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings

from backend.core.config_manager import ConfigManager
from backend.core.chat_history import ChatHistoryManager
from backend.utils.azure_search_manager import AzureSearchManager
from backend.core.nodes.rewriter import create_rewriter_node
from backend.core.nodes.supervisor import create_supervisor_node
from backend.core.nodes.retriever_team import create_retriever_team_node
from backend.core.nodes.general_team import create_general_team_node
from backend.core.nodes.agent_team import create_agent_team_node
from backend.core.nodes.tool_executor import create_tool_executor_node
from backend.core.nodes.composer import create_composer_node
from backend.core.tools import ALL_TOOLS


class SuperGraphState(TypedDict):
    """SuperGraph state - node'lar arası veri paylaşımı"""
    messages: Annotated[Sequence[BaseMessage], "Konuşma mesajları"]
    session_id: str
    original_question: str
    rewritten_question: str
    team_decision: Literal["retriever", "general", "both", "agent"]
    retrieved_docs: list
    general_answer: str
    final_answer: str
    sources: list
    # Agent fields
    tool_calls: list
    agent_messages: Annotated[Sequence[BaseMessage], "Agent mesajları (tool calls dahil)"]
    agent_answer: str


class SuperGraph:

    
    def __init__(self, session_id: Optional[str] = None):
        """SuperGraph başlatma"""
        # Config yükle
        self.config = ConfigManager()
        if not self.config.validate():
            raise ValueError("Config hatası! Lütfen settings/.env dosyasını kontrol edin.")
        
        self.llm = self._create_llm()
        
        self.llm_with_tools = self._create_llm_with_tools()
        
        # Embeddings oluştur (opsiyonel, şu an kullanılmıyor ama gelecekte gerekebilir)
        self.embeddings = self._create_embeddings()
        
        # Chat history yöneticisi
        self.history_manager = ChatHistoryManager()
        self.session_id = session_id or self.history_manager.create_session()
        
        # Hibrit search helper (runtime search için embedding client ile)
        from openai import AzureOpenAI
        embedding_client = AzureOpenAI(
            api_key=self.config.embedding_api_key,
            api_version=self.config.embedding_api_version,
            azure_endpoint=self.config.embedding_endpoint
        )
        
        self.hybrid_search = AzureSearchManager(
            endpoint=self.config.search_endpoint,
            api_key=self.config.search_api_key,
            index_name=self.config.index_name,
            embedding_client=embedding_client,
            embedding_model=self.config.embedding_deployment
        )
        
        self._create_nodes()
        
        self._create_graph()
    
    def _create_llm(self) -> AzureChatOpenAI:
        """LLM oluştur"""
        return AzureChatOpenAI(
            azure_endpoint=self.config.openai_endpoint,
            api_key=self.config.openai_api_key,
            api_version=self.config.openai_api_version,
            deployment_name=self.config.openai_deployment,
            temperature=0.7,
            max_tokens=1000
        )
    
    def _create_llm_with_tools(self) -> AzureChatOpenAI:
        """Tools bind edilmiş LLM oluştur (Agent için)"""
        llm = self._create_llm()
        # Tools'ları LLM'e bind et
        llm_with_tools = llm.bind_tools(ALL_TOOLS)
        return llm_with_tools
    
    def _create_embeddings(self) -> AzureOpenAIEmbeddings:
        """Embeddings oluştur"""
        return AzureOpenAIEmbeddings(
            azure_endpoint=self.config.embedding_endpoint,
            api_key=self.config.embedding_api_key,
            api_version=self.config.embedding_api_version,
            deployment=self.config.embedding_deployment
        )
    
    def get_system_prompt(self) -> str:
        """Sistem prompt'unu döndür"""
        return """Sen ev aletleri konusunda uzman bir yardımcı asistansın.

KURALLAR:
1. YALNIZCA verilen KAYNAKLARDA bulunan bilgileri kullan
2. Kaynaklardaki bilgileri AYNEN kullan, ekleme yapma
3. Türkçe, net ve kısa yanıtlar ver
4. Kaynaklarda bilgi yoksa "Bu konuda bilgi bulunamadı" de
5. Kullanıcıya yardımcı ve nazik ol"""
    
    def clear_history(self):
        """Konuşma geçmişini temizle"""
        self.history_manager.delete_session(self.session_id)
        self.session_id = self.history_manager.create_session()
    
    def get_chat_history(self, max_messages: int = 10):
        """Chat geçmişini getir"""
        return self.history_manager.get_conversation_for_llm(
            self.session_id,
            max_messages=max_messages
        )
    
    def _wrap_node(self, node_func, node_name: str):
        """Node'u debug logging ile wrap et"""
        def wrapped_node(state: Dict[str, Any]) -> Dict[str, Any]:
            print("\n" + "="*80)
            print(f"▶️  {node_name} NODE BAŞLADI")
            print("="*80)
            
            debug_mode = os.getenv("SUPERGRAPH_DEBUG", "false").lower() == "true"
            if debug_mode:
                print(f"📊 State Özeti:")
                print(f"   • Original Q: {state.get('original_question', 'N/A')[:50]}...")
                print(f"   • Rewritten Q: {state.get('rewritten_question', 'N/A')[:50]}...")
                print(f"   • Team Decision: {state.get('team_decision', 'N/A')}")
                print(f"   • Retrieved Docs: {len(state.get('retrieved_docs', []))} adet")
            
            result = node_func(state)
            
            print(f"✅ {node_name} NODE BİTTİ")
            print("="*80 + "\n")
            
            return result
        
        return wrapped_node
    
    def _create_nodes(self):
        """Tüm node'ları oluştur"""
        self.rewriter_node = self._wrap_node(
            create_rewriter_node(self.llm, self.get_chat_history),
            "REWRITER"
        )
        
        supervisor_node, self.route_to_team = create_supervisor_node(self.llm)
        self.supervisor_node = self._wrap_node(supervisor_node, "SUPERVISOR")
        
        retriever_node, self.route_after_retriever = create_retriever_team_node(
            self.hybrid_search
        )
        self.retriever_team_node = self._wrap_node(retriever_node, "RETRIEVER TEAM")
        
        self.general_team_node = self._wrap_node(
            create_general_team_node(
                self.llm,
                self.get_system_prompt,
                self.get_chat_history
            ),
            "GENERAL TEAM"
        )
        
        self.agent_team_node = self._wrap_node(
            create_agent_team_node(
                self.llm_with_tools,
                self.get_system_prompt,
                self.get_chat_history
            ),
            "AGENT TEAM"
        )
        
        self.tool_executor_node = self._wrap_node(
            create_tool_executor_node(),
            "TOOL EXECUTOR"
        )
        
        self.composer_node = self._wrap_node(
            create_composer_node(
                self.llm,
                self.get_system_prompt,
                self.get_chat_history
            ),
            "COMPOSER"
        )
    
    def _create_graph(self):
        """SuperGraph yapısını oluştur"""
        workflow = StateGraph(SuperGraphState)
        

        workflow.add_node("rewriter", self.rewriter_node)
        workflow.add_node("supervisor", self.supervisor_node)
        workflow.add_node("retriever_team", self.retriever_team_node)
        workflow.add_node("general_team", self.general_team_node)
        workflow.add_node("agent_team", self.agent_team_node)
        workflow.add_node("tool_executor", self.tool_executor_node)
        workflow.add_node("composer", self.composer_node)
        

        workflow.set_entry_point("rewriter")
        

        workflow.add_edge("rewriter", "supervisor")
        
        #(conditional)
        workflow.add_conditional_edges(
            "supervisor",
            self.route_to_team,
            {
                "retriever": "retriever_team",
                "general": "general_team",
                "both": "retriever_team",  # retriever
                "agent": "agent_team"  
            }
        )
        
        # Retriever Team -> 
        workflow.add_conditional_edges(
            "retriever_team",
            self.route_after_retriever,
            {
                "general": "general_team",
                "composer": "composer"
            }
        )
        
        workflow.add_edge("general_team", "composer")
        
        workflow.add_conditional_edges(
            "agent_team",
            self._route_after_agent,
            {
                "tool_executor": "tool_executor",
                "composer": "composer"
            }
        )
        
        workflow.add_conditional_edges(
            "tool_executor",
            self._route_after_tool_executor,
            {
                "agent_team": "agent_team",  # Agent tekrar tool kullanabilir
                "composer": "composer"  # Tool sonuçlarıyla cevap oluştur
            }
        )
        
        workflow.add_edge("composer", END)
        
        self.graph = workflow.compile()


    
    def _route_after_agent(self, state: Dict[str, Any]) -> str:
        """Agent Team'den sonra ne yapılacak?"""
        tool_calls = state.get("tool_calls", [])
        if tool_calls:
            return "tool_executor"
        else:
            # Tool call yok, direkt composer'a git
            return "composer"
    
    def _route_after_tool_executor(self, state: Dict[str, Any]) -> str:
        """Tool Executor'dan sonra ne yapılacak?"""
        # Tool sonuçlarıyla agent'a geri dön (agent final cevabı verebilir)
        # Agent tool sonuçlarını görüp final cevabı verecek
        agent_messages = state.get("agent_messages", [])
        if agent_messages:
            # Tool messages var, agent'a geri dön
            return "agent_team"
        else:
            # Tool messages yok, direkt composer'a git
            return "composer"
    
    def query(self, question: str) -> Dict[str, Any]:

        import time
        start_time = time.time()
        
        try:
            # 1. Kullanıcı mesajını ÖNCE database'e kaydet (Composer ve Rewriter görsün diye)
            self.history_manager.add_message(
                session_id=self.session_id,
                role="user",
                message=question
            )
            
            # 2. Initial state oluştur
            initial_state: SuperGraphState = {
                "messages": [HumanMessage(content=question)],
                "session_id": self.session_id,
                "original_question": question,
                "rewritten_question": "",
                "team_decision": "retriever",
                "retrieved_docs": [],
                "general_answer": "",
                "final_answer": "",
                "sources": [],
                # Agent fields
                "tool_calls": [],
                "agent_messages": [],
                "agent_answer": ""
            }
            
            # 3. Graph'ı çalıştır
            final_state = self.graph.invoke(initial_state)
            
            # 4. Sonuçları al
            answer = final_state.get("final_answer", "Cevap oluşturulamadı")
            sources = final_state.get("sources", [])
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # 5. Assistant cevabını database'e kaydet
            self.history_manager.add_message(
                session_id=self.session_id,
                role="assistant",
                message=answer,
                sources=sources,
                response_time_ms=response_time_ms
            )
            
            return {
                "answer": answer,
                "sources": sources,
                "response_time_ms": response_time_ms
            }
            
        except Exception as e:
            return {
                "answer": f"Hata: {str(e)}",
                "sources": [],
                "response_time_ms": int((time.time() - start_time) * 1000)
            }
