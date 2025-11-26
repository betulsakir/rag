"""
Streamlit App - Sağlık ve Sanat RAG Chatbot
Modüler ve basit yapı
"""

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.super_graph import SuperGraph
from backend.chat_history import ChatHistoryManager


def initialize_session():
    """Session state'i başlat"""
    if 'chat_history_manager' not in st.session_state:
        st.session_state.chat_history_manager = ChatHistoryManager()
    
    if 'current_session_id' not in st.session_state:
        st.session_state.current_session_id = None
    
    if 'chatbot' not in st.session_state:
        st.session_state.chatbot = None
    
    if 'messages' not in st.session_state:
        st.session_state.messages = []


def create_new_chat() -> str:
    """Yeni chat session'ı oluştur"""
    session_id = st.session_state.chat_history_manager.create_session()
    st.session_state.current_session_id = session_id
    
    try:
        st.session_state.chatbot = SuperGraph(session_id=session_id)
    except Exception as e:
        st.error(f"Chatbot başlatılamadı: {e}")
        st.session_state.chatbot = None
    
    st.session_state.messages = []
    return session_id


def load_chat_session(session_id: str):
    """Mevcut chat session'ını yükle"""
    st.session_state.current_session_id = session_id
    
    try:
        st.session_state.chatbot = SuperGraph(session_id=session_id)
    except Exception as e:
        st.error(f"Chatbot yüklenemedi: {e}")
        st.session_state.chatbot = None
    
    # Mesaj geçmişini yükle
    history = st.session_state.chat_history_manager.get_session_history(session_id)
    st.session_state.messages = [
        {
            "role": msg["role"],
            "content": msg["message"]
        }
        for msg in history
    ]


def get_all_sessions():
    """Tüm session'ları getir"""
    return st.session_state.chat_history_manager.get_all_sessions()


def get_session_preview(session_id: str) -> str:
    """Session'ın ilk mesajını önizleme olarak al"""
    history = st.session_state.chat_history_manager.get_history(session_id, limit=1)
    if history:
        first_msg = history[0].get("message", "")
        return first_msg[:50] + "..." if len(first_msg) > 50 else first_msg
    return "Yeni Konuşma"


def main():
    """Ana uygulama"""
    # Initialize
    initialize_session()
    
    # Sidebar
    with st.sidebar:
        st.markdown("### 💬 Konuşmalar")
        
        # Yeni konuşma butonu
        if st.button("➕ Yeni Konuşma", use_container_width=True):
            create_new_chat()
            st.rerun()
        
        st.markdown("---")
        
        # Konuşma listesi
        sessions = get_all_sessions()
        
        if not sessions:
            st.info("Henüz konuşma yok. Aşağıdan soru sorarak başlayın! 👇")
        else:
            for session in sessions:
                session_id = session["session_id"]
                preview = get_session_preview(session_id)
                timestamp = session["created_at"]
                
                # Aktif konuşmayı vurgula
                is_active = (st.session_state.current_session_id == session_id)
                button_type = "primary" if is_active else "secondary"
                
                # Tarih formatı
                try:
                    date_obj = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    date_str = date_obj.strftime("%d.%m %H:%M")
                except:
                    date_str = timestamp[:16]
                
                col1, col2, col3 = st.columns([3, 1, 0.5])
                with col1:
                    if st.button(
                        f"{'● ' if is_active else ''}{preview}",
                        key=f"session_{session_id}",
                        use_container_width=True,
                        type=button_type
                    ):
                        load_chat_session(session_id)
                        st.rerun()
                
                with col2:
                    st.caption(date_str)
                
                with col3:
                    if st.button("🗑️", key=f"delete_{session_id}", help="Bu konuşmayı sil"):
                        st.session_state.chat_history_manager.delete_session(session_id)
                        if st.session_state.current_session_id == session_id:
                            create_new_chat()
                        st.rerun()
        
        st.markdown("---")
        
        # Örnek sorular
        st.markdown("### 💡 Örnek Sorular")
        example_queries = [
            "Yeme bozukluklarının ortaya çıkma süreci hangi faktörlere bağlıdır?",
            "Bulimiya nervozanın temel belirtilerinden biri nedir?",
            "Sanat terapisi bireylerde hangi yönleri destekler?",
            "Sanatın zihinsel bozukluklar üzerindeki terapötik kullanımında hangi zihinsel sorunlar ele alınmaktadır?"
        ]
        
        for query in example_queries:
            if st.button(query, key=f"example_{hash(query)}", use_container_width=True):
                st.session_state.example_query = query
                st.rerun()
    
    # Header
    st.markdown("<h1 class='main-header'>🤖 RAG Chatbot - Sağlık & Sanat</h1>", unsafe_allow_html=True)
    
    if not st.session_state.current_session_id:
        st.info("💬 Merhaba! Sağlık ve sanat konularında size nasıl yardımcı olabilirim? Aşağıdan soru sorarak başlayabilirsiniz.")
    
    st.markdown("---")
    
    # Display chat messages
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    
    # Chat input
    if prompt := st.chat_input("Sorunuzu buraya yazın..."):
        # Yeni konuşma başlat (eğer session yoksa)
        if not st.session_state.current_session_id or st.session_state.chatbot is None:
            session_id = create_new_chat()
            st.session_state.current_session_id = session_id
        
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Get bot response (streaming)
        with st.chat_message("assistant"):
            status_placeholder = st.empty()
            answer_placeholder = st.empty()
            
            try:
                answer = ""
                sources = []
                
                for stream_event in st.session_state.chatbot.stream(prompt):
                    status = stream_event.get("status", "İşlem sürüyor...")
                    status_placeholder.info(status)
                    
                    if stream_event.get("final"):
                        state = stream_event.get("state", {})
                        answer = state.get("final_answer", "")
                        sources = state.get("sources", [])
                        
                        status_placeholder.empty()
                        if answer:
                            answer_placeholder.markdown(answer)
                        
                        if sources:
                            with st.expander("📚 Kaynaklar", expanded=False):
                                for i, source in enumerate(sources, 1):
                                    st.caption(f"Kaynak {i}: {source.get('title', 'N/A')}")
                                    snippet = source.get("content", "")[:220]
                                    st.write(snippet + ("..." if len(snippet) == 220 else ""))
                
                if answer:
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })
            
            except Exception as e:
                status_placeholder.empty()
                st.error(f"❌ Hata: {e}")
                st.exception(e)
    
    # Handle example query
    if 'example_query' in st.session_state:
        query = st.session_state.example_query
        del st.session_state.example_query
        
        # Yeni konuşma başlat (eğer session yoksa)
        if not st.session_state.current_session_id or st.session_state.chatbot is None:
            session_id = create_new_chat()
            st.session_state.current_session_id = session_id
        
        # Add to messages
        st.session_state.messages.append({"role": "user", "content": query})
        
        # Get response (streaming)
        status_placeholder = st.empty()
        answer_placeholder = st.empty()
        
        try:
            answer = ""
            sources = []
            
            for stream_event in st.session_state.chatbot.stream(query):
                status = stream_event.get("status", "İşlem sürüyor...")
                status_placeholder.info(status)
                
                if stream_event.get("final"):
                    state = stream_event.get("state", {})
                    answer = state.get("final_answer", "")
                    sources = state.get("sources", [])
                    
                    status_placeholder.empty()
                    if answer:
                        answer_placeholder.markdown(answer)
                    
                    if sources:
                        with st.expander("📚 Kaynaklar", expanded=False):
                            for i, source in enumerate(sources, 1):
                                st.caption(f"Kaynak {i}: {source.get('title', 'N/A')}")
                                snippet = source.get("content", "")[:220]
                                st.write(snippet + ("..." if len(snippet) == 220 else ""))
            
            if answer:
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })
        
        except Exception as e:
            status_placeholder.empty()
            st.error(f"❌ Hata: {e}")
            st.exception(e)
        
        st.rerun()


if __name__ == "__main__":
    main()
