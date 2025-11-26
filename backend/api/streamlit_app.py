import streamlit as st
import sys
from pathlib import Path
from datetime import datetime
import uuid

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.core.super_graph import SuperGraph
from backend.core.chat_history import ChatHistoryManager

st.set_page_config(
    page_title="RAG Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)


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


def create_new_chat():
    """Yeni konuşma oluştur"""
    session_id = str(uuid.uuid4())
    st.session_state.current_session_id = session_id
    
    try:
        st.session_state.chatbot = SuperGraph(session_id=session_id)
    except Exception as e:
        st.error(f"❌ Chatbot başlatılamadı: {e}")
        st.stop()
    
    st.session_state.messages = []
    return session_id


def load_chat_session(session_id: str):
    """Eski konuşmayı yükle"""
    st.session_state.current_session_id = session_id
    
    try:
        st.session_state.chatbot = SuperGraph(session_id=session_id)
    except Exception as e:
        st.error(f"❌ Chatbot başlatılamadı: {e}")
        st.stop()
    
    history = st.session_state.chat_history_manager.get_history(session_id, limit=50)
    st.session_state.messages = []
    
    for entry in history:
        st.session_state.messages.append({
            "role": "user",
            "content": entry["message"] if entry["role"] == "user" else entry.get("user_message", "")
        })
        
        if entry["role"] == "assistant":
            st.session_state.messages.append({
                "role": "assistant",
                "content": entry["message"]
            })


def get_all_sessions():
    """Tüm konuşma oturumlarını al"""
    return st.session_state.chat_history_manager.get_all_sessions()


def get_session_preview(session_id: str) -> str:
    """Session'ın ilk mesajını önizleme olarak al"""
    history = st.session_state.chat_history_manager.get_history(session_id, limit=1)
    if history:
        first_msg = history[0].get("message", "")
        # İlk 50 karakteri al
        return first_msg[:50] + "..." if len(first_msg) > 50 else first_msg
    return "Yeni Konuşma"


def main():
    # Initialize
    initialize_session()
    
    # Sidebar - ChatGPT tarzı
    with st.sidebar:
        # Yeni konuşma butonu
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown("### 💬 Konuşmalar")
        with col2:
            if st.button("➕", help="Yeni Konuşma", use_container_width=True):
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
                        f"{'� ' if is_active else ''}{preview}",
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
        
        # Ayarlar
        st.markdown("### ⚙️ Ayarlar")
        
        st.info("**RAG Chatbot** - Akıllı doküman arama ve soru cevaplama")
        
        st.markdown("---")
        
        # Örnek sorular
        st.markdown("### 💡 Örnek Sorular")
        example_queries = [
            "Kahve makinesini nasıl temizlerim?",
            "KA001 ürünün özellikleri?",
            "Cihaz çalışmıyor",
            "Garanti süresi ne kadar?"
        ]
        
        for query in example_queries:
            if st.button(query, key=f"example_{query[:20]}", use_container_width=True):
                st.session_state.example_query = query
                st.rerun()
    
    # Header
    st.markdown("<h1 class='main-header'>🤖 RAG Chatbot</h1>", unsafe_allow_html=True)
    
    if not st.session_state.current_session_id:
        st.info("💬 Merhaba! Size nasıl yardımcı olabilirim? Aşağıdan soru sorarak başlayabilirsiniz.")
    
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
        
        # Get bot response
        with st.chat_message("assistant"):
            with st.spinner("Düşünüyorum... 🤔"):
                try:
                    result = st.session_state.chatbot.query(prompt)
                    answer = result.get("answer", "Cevap oluşturulamadı")
                    
                    st.markdown(answer)
                    
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })
                    
                except Exception as e:
                    st.error(f"❌ Hata: {e}")
    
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
        
        # Get response
        with st.spinner("Düşünüyorum... 🤔"):
            try:
                result = st.session_state.chatbot.query(query)
                answer = result.get("answer", "Cevap oluşturulamadı")
                
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })
                
            except Exception as e:
                st.error(f"❌ Hata: {e}")
                st.exception(e)
        
        st.rerun()


if __name__ == "__main__":
    main()
