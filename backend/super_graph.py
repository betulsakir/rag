
import os
from typing import TypedDict, Annotated, Sequence, Optional, Dict, Any, Literal
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, BaseMessage
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings

from backend.config_manager import ConfigManager
from backend.chat_history import ChatHistoryManager
from backend.utils.azure_search_manager import AzureSearchManager
from backend.generators.rewriter import create_rewriter_node
from backend.generators.supervisor import create_supervisor_node
from backend.generators.retriever import create_retriever_node
from backend.generators.composer import create_composer_node


class SuperGraphState(TypedDict):
    """SuperGraph state - node'lar arası veri paylaşımı"""
    messages: Annotated[Sequence[BaseMessage], "Konuşma mesajları"]
    session_id: str
    original_question: str
    rewritten_question: str
    team_decision: Literal["retriever", "both"]
    detected_domain: Literal["saglik", "sanat", "general"]
    retrieved_docs: list
    final_answer: str
    sources: list


class SuperGraph:

    
    def __init__(self, session_id: Optional[str] = None):

        self.config = ConfigManager()
        if not self.config.validate():
            raise ValueError("Config hatası! Lütfen settings/.env dosyasını kontrol edin.")
        
        self.llm = self._create_llm()
    
        self.history_manager = ChatHistoryManager()
        self.session_id = session_id or self.history_manager.create_session()
        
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

        return AzureChatOpenAI(
            azure_endpoint=self.config.openai_endpoint,
            api_key=self.config.openai_api_key,
            api_version=self.config.openai_api_version,
            deployment_name=self.config.openai_deployment,
            temperature=0.7,
            max_tokens=1000
        )
    
    def _create_embeddings(self) -> AzureOpenAIEmbeddings:
        return AzureOpenAIEmbeddings(
            azure_endpoint=self.config.embedding_endpoint,
            api_key=self.config.embedding_api_key,
            api_version=self.config.embedding_api_version,
            deployment=self.config.embedding_deployment
        )
    
    def get_system_prompt(self) -> str:
        """Sistem prompt'unu döndür"""
        return """Sen sağlık ve sanat konularında uzman bir yardımcı asistansın.

KURALLAR:
1. YALNIZCA verilen KAYNAKLARDA bulunan bilgileri kullan
2. Kaynaklardaki bilgileri AYNEN kullan, ekleme yapma
3. Türkçe, net ve kısa yanıtlar ver
4. Kaynaklarda bilgi yoksa "Bu konuda bilgi bulunamadı" de
5. Kullanıcıya yardımcı ve nazik ol
6. Sağlık konularında doktor tavsiyesi verme, sadece genel bilgilendirme yap"""
    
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
    
    def _create_nodes(self):
        self.rewriter_node = create_rewriter_node(self.llm, self.get_chat_history)
        
        supervisor_node, self.route_to_team = create_supervisor_node(self.llm)
        self.supervisor_node = supervisor_node
        
        retriever_node, _ = create_retriever_node(self.hybrid_search)
        self.retriever_team_node = retriever_node
        
        self.composer_node = create_composer_node(
            self.llm,
            self.get_system_prompt,
            self.get_chat_history
        )
    
    def _create_graph(self):
        """SuperGraph yapısını oluştur"""
        workflow = StateGraph(SuperGraphState)
        

        workflow.add_node("rewriter", self.rewriter_node)
        workflow.add_node("supervisor", self.supervisor_node)
        workflow.add_node("retriever_team", self.retriever_team_node)
        workflow.add_node("composer", self.composer_node)
        

        workflow.set_entry_point("rewriter")
        

        workflow.add_edge("rewriter", "supervisor")
        
        workflow.add_conditional_edges(
            "supervisor",
            self.route_to_team,
            {
                "retriever": "retriever_team",
            }
        )
        
        # Retriever Team -> Composer
        workflow.add_edge("retriever_team", "composer")
        
        workflow.add_edge("composer", END)
        
        self.graph = workflow.compile()
    
    def query(self, question: str) -> Dict[str, Any]:

        import time
        start_time = time.time()
        
        try:
            self.history_manager.add_message(
                session_id=self.session_id,
                role="user",
                message=question
            )
            
            initial_state: SuperGraphState = {
                "messages": [HumanMessage(content=question)],
                "session_id": self.session_id,
                "original_question": question,
                "rewritten_question": "",
                "team_decision": "retriever",
                "detected_domain": "general",
                "retrieved_docs": [],
                "final_answer": "",
                "sources": []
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
