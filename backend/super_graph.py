
import os
import sys
from pathlib import Path
from typing import TypedDict, Annotated, Sequence, Optional, Dict, Any, Literal
from langgraph.graph import StateGraph, END, START
from langchain_core.messages import HumanMessage, BaseMessage
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings

from backend.config_manager import ConfigManager
from backend.chat_history import ChatHistoryManager
from backend.utils.azure_search_manager import AzureSearchManager
from backend.generators.rewriter import create_rewriter_node
from backend.generators.supervisor import create_supervisor_node
from backend.generators.composer import create_composer_node
from backend.generators.cache import create_starting_node, create_cache_node, create_update_cache_node
from backend.generators.document_retriever import create_document_retriever_node
from backend.generators.tool_node import get_document_tool_node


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
    found_in_cache: bool
    tool_call_detected: bool
    cached_answer: Optional[str]
    cached_sources: Optional[list]


class SuperGraph:

    
    def __init__(self, session_id: Optional[str] = None):
        # Project root
        self.project_root = Path(__file__).parent.parent.parent
        
        self.config = ConfigManager()
        if not self.config.validate():
            raise ValueError("Config hatası! Lütfen settings/.env dosyasını kontrol edin.")
        
        self.llm = self._create_llm()
    
        self.history_manager = ChatHistoryManager()
        self.session_id = session_id or self.history_manager.create_session()
        
        # Settings klasörünü sys.path'e ekle
        settings_dir = self.project_root / "settings"
        if str(settings_dir) not in sys.path:
            sys.path.insert(0, str(settings_dir))
        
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
        
        # Current domain (state'ten alınacak)
        self.current_domain = "general"
    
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
    
    def get_system_prompt(self, domain: Optional[str] = None) -> str:
        """Domain'e göre sistem prompt'unu settings klasöründen yükle"""
        domain = domain or self.current_domain
        
        try:
            # Domain'e göre prompt dosyasını import et
            if domain == "saglik":
                from sağlık.prompts import SYSTEM_PROMPT
                return SYSTEM_PROMPT
            elif domain == "sanat":
                from sanat.prompts import SYSTEM_PROMPT
                return SYSTEM_PROMPT
            else:
                # General için varsayılan prompt
                return """Sen sağlık ve sanat konularında uzman bir yardımcı asistansın.

KURALLAR:
1. YALNIZCA verilen KAYNAKLARDA bulunan bilgileri kullan
2. Kaynaklardaki bilgileri AYNEN kullan, ekleme yapma
3. Türkçe, net ve kısa yanıtlar ver
4. Kaynaklarda bilgi yoksa "Bu konuda bilgi bulunamadı" de
5. Kullanıcıya yardımcı ve nazik ol
6. Sağlık konularında doktor tavsiyesi verme, sadece genel bilgilendirme yap"""
        except ImportError as e:
            print(f"⚠️  Prompt yükleme hatası ({domain}): {e}")
            # Varsayılan prompt döndür
            return """Sen sağlık ve sanat konularında uzman bir yardımcı asistansın.

KURALLAR:
1. YALNIZCA verilen KAYNAKLARDA bulunan bilgileri kullan
2. Kaynaklardaki bilgileri AYNEN kullan, ekleme yapma
3. Türkçe, net ve kısa yanıtlar ver
4. Kaynaklarda bilgi yoksa "Bu konuda bilgi bulunamadı" de
5. Kullanıcıya yardımcı ve nazik ol"""
    
    def get_rewrite_prompt(self, domain: Optional[str] = None) -> str:
        """Domain'e göre rewrite prompt'unu settings klasöründen yükle"""
        domain = domain or self.current_domain
        
        try:
            # Domain'e göre prompt dosyasını import et
            if domain == "saglik":
                from sağlık.prompts import QUERY_REWRITE_PROMPT
                return QUERY_REWRITE_PROMPT
            elif domain == "sanat":
                from sanat.prompts import QUERY_REWRITE_PROMPT
                return QUERY_REWRITE_PROMPT
            else:
                # General için varsayılan prompt
                return """Sen bir soru iyileştirme uzmanısın.

Görevin: Kullanıcının sorusunu daha net ve arama dostu hale getirmek.

KURALLAR:
1. Sorunun ana amacını koru
2. Belirsiz ifadeleri netleştir
3. Eksik bağlamı tamamla
4. Kısa ve öz tut
5. Türkçe yaz

Sadece düzeltilmiş soruyu döndür."""
        except ImportError as e:
            print(f"⚠️  Rewrite prompt yükleme hatası ({domain}): {e}")
            # Varsayılan prompt döndür
            return """Sen bir soru iyileştirme uzmanısın.

Görevin: Kullanıcının sorusunu daha net ve arama dostu hale getirmek.

KURALLAR:
1. Sorunun ana amacını koru
2. Belirsiz ifadeleri netleştir
3. Eksik bağlamı tamamla
4. Kısa ve öz tut
5. Türkçe yaz

Sadece düzeltilmiş soruyu döndür."""
    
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
        # Starting node
        self.starting_node = create_starting_node()
        
        # Cache nodes
        self.cache_node = create_cache_node(self.history_manager)
        self.update_cache_node = create_update_cache_node(self.history_manager)
        
        # Rewriter - domain-specific prompt ile
        self.rewriter_node = create_rewriter_node(
            self.llm, 
            self.get_chat_history,
            self.get_rewrite_prompt
        )
        
        # Supervisor for domain detection
        supervisor_node, self.route_to_team = create_supervisor_node(self.llm)
        self.supervisor_node = supervisor_node
        
        # Document Retriever
        self.document_retriever_node = create_document_retriever_node(
            self.hybrid_search,
            self.llm,
            self.get_chat_history,
            self.get_system_prompt
        )
        
        # Tool node
        self.tool_node_rag = get_document_tool_node()
        
        # Composer for final answer
        self.composer_node = create_composer_node(
            self.llm,
            self.get_system_prompt,
            self.get_chat_history
        )
    
    def _create_graph(self):
        """SuperGraph yapısını oluştur - yeni cache ve tool yapısı ile"""
        workflow = StateGraph(SuperGraphState)
        
        # Add nodes
        workflow.add_node("Starting_Node", self.starting_node)
        workflow.add_node("Check_Cache", self.cache_node)
        workflow.add_node("Rewriter", self.rewriter_node)
        workflow.add_node("Supervisor", self.supervisor_node)
        workflow.add_node("Document_Retriever", self.document_retriever_node)
        workflow.add_node("tool_node_rag", self.tool_node_rag)
        workflow.add_node("Composer", self.composer_node)
        workflow.add_node("Update_Cache", self.update_cache_node)
        
        # Set entry point
        workflow.set_entry_point("Starting_Node")
        
        # Starting_Node -> Check_Cache
        workflow.add_edge("Starting_Node", "Check_Cache")
        
        # Check_Cache -> conditional (cache varsa END, yoksa Rewriter)
        workflow.add_conditional_edges(
            "Check_Cache",
            lambda x: x["found_in_cache"],
            {
                True: END,
                False: "Rewriter",
            },
        )
        
        # Rewriter -> Supervisor
        workflow.add_edge("Rewriter", "Supervisor")
        
        # Supervisor -> Document_Retriever
        workflow.add_conditional_edges(
            "Supervisor",
            self.route_to_team,
            {
                "retriever": "Document_Retriever",
            }
        )
        
        # Document_Retriever -> conditional (tool_call varsa tool_node, yoksa Composer)
        workflow.add_conditional_edges(
            "Document_Retriever",
            lambda x: x["tool_call_detected"],
            {
                True: "tool_node_rag",
                False: "Composer",
            },
        )
        
        # tool_node_rag -> Document_Retriever (loop back)
        workflow.add_edge("tool_node_rag", "Document_Retriever")
        
        # Composer -> Update_Cache
        workflow.add_edge("Composer", "Update_Cache")
        
        # Update_Cache -> END
        workflow.add_edge("Update_Cache", END)
        
        self.graph = workflow.compile()
    
    def _get_node_status_message(self, node_name: str) -> str:
        """Node ismine göre durum mesajı üret."""
        status_messages = {
            "Starting_Node": "🚀 Başlatılıyor...",
            "Check_Cache": "🔍 Cache kontrol ediliyor...",
            "Rewriter": "✏️ Soru iyileştiriliyor...",
            "Supervisor": "🎯 Domain tespit ediliyor...",
            "Document_Retriever": "🔍 İlgili dokümanlar aranıyor...",
            "tool_node_rag": "🔧 Tool çalıştırılıyor...",
            "Composer": "🤖 Cevap oluşturuluyor...",
            "Update_Cache": "💾 Cache güncelleniyor..."
        }
        return status_messages.get(node_name, "⚙️ İşlem sürüyor...")
    
    def stream(self, question: str):
        """
        Graph'ı stream modunda çalıştır ve her node'daki durumu yield et.
        """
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
                "sources": [],
                "found_in_cache": False,
                "tool_call_detected": False,
                "cached_answer": None,
                "cached_sources": None
            }
            
            final_state: Optional[Dict[str, Any]] = None
            
            for event in self.graph.stream(initial_state):
                for node_name, node_state in event.items():
                    if node_name in {"__root__", "__end__"}:
                        continue
                    
                    # Domain'i güncelle (supervisor'dan sonra)
                    if node_name == "supervisor":
                        detected = node_state.get("detected_domain", "general")
                        self.current_domain = detected
                    
                    status_message = self._get_node_status_message(node_name)
                    
                    # Cache'den cevap geldiyse
                    if node_name == "Check_Cache" and node_state.get("found_in_cache"):
                        final_state = dict(node_state)
                        final_state["final_answer"] = node_state.get("cached_answer", "")
                        final_state["sources"] = node_state.get("cached_sources", [])
                    
                    # Composer'dan final cevap geldiyse
                    if node_name == "Composer":
                        final_state = dict(node_state)
                    
                    yield {
                        "status": status_message,
                        "node": node_name,
                        "state": dict(node_state),
                        "final": False
                    }
            
            if final_state is None:
                final_state = self.graph.invoke(initial_state)
            
            # Cache'den geldiyse cached_answer kullan
            if final_state.get("found_in_cache"):
                answer = final_state.get("cached_answer", "")
                sources = final_state.get("cached_sources", [])
            else:
                answer = final_state.get("final_answer", "Cevap oluşturulamadı")
                sources = final_state.get("sources", [])
            
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # Cache'den gelmediyse history'ye kaydet
            if not final_state.get("found_in_cache"):
                self.history_manager.add_message(
                    session_id=self.session_id,
                    role="assistant",
                    message=answer,
                    sources=sources,
                    response_time_ms=response_time_ms
                )
            
            yield {
                "status": "✅ Cevap hazır!",
                "node": "Update_Cache" if not final_state.get("found_in_cache") else "Check_Cache",
                "state": {
                    "final_answer": answer,
                    "sources": sources,
                    "response_time_ms": response_time_ms,
                    "found_in_cache": final_state.get("found_in_cache", False)
                },
                "final": True
            }
        
        except Exception as e:
            yield {
                "status": f"❌ Hata: {str(e)}",
                "node": "error",
                "state": {"error": str(e)},
                "final": True
            }
    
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
                "sources": [],
                "found_in_cache": False,
                "tool_call_detected": False,
                "cached_answer": None,
                "cached_sources": None
            }
            
            # 3. Graph'ı çalıştır
            final_state = self.graph.invoke(initial_state)
            
            # Domain'i güncelle
            detected = final_state.get("detected_domain", "general")
            self.current_domain = detected
            
            # 4. Sonuçları al - Cache'den geldiyse cached_answer kullan
            if final_state.get("found_in_cache"):
                answer = final_state.get("cached_answer", "")
                sources = final_state.get("cached_sources", [])
            else:
                answer = final_state.get("final_answer", "Cevap oluşturulamadı")
                sources = final_state.get("sources", [])
            
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # 5. Assistant cevabını database'e kaydet (cache'den gelmediyse)
            if not final_state.get("found_in_cache"):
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
