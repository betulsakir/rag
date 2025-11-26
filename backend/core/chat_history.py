import sqlite3
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime


class ChatHistoryManager:
    """SQLite ile chat history yönetimi"""
    
    def __init__(self, db_path: str = "data/chat_history.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Database ve tabloları oluştur"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    role TEXT NOT NULL,
                    message TEXT NOT NULL,
                    sources_json TEXT,
                    response_time_ms INTEGER,
                    search_score REAL
                )
            """)
            
            # Index'ler - hızlı sorgulama için
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_session 
                ON conversations(session_id)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp 
                ON conversations(timestamp)
            """)
            
            conn.commit()
    
    def create_session(self) -> str:
        """Yeni session ID oluştur"""
        return str(uuid.uuid4())
    
    def add_message(
        self,
        session_id: str,
        role: str,
        message: str,
        sources: Optional[List[Dict[str, Any]]] = None,
        response_time_ms: Optional[int] = None,
        search_score: Optional[float] = None
    ) -> int:
        """Konuşmaya mesaj ekle"""
        timestamp = datetime.now().isoformat()
        sources_json = json.dumps(sources, ensure_ascii=False) if sources else None
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO conversations 
                (session_id, timestamp, role, message, sources_json, response_time_ms, search_score)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (session_id, timestamp, role, message, sources_json, response_time_ms, search_score))
            
            conn.commit()
            return cursor.lastrowid
    
    def get_session_history(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Session'ın geçmişini getir"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            query = """
                SELECT * FROM conversations 
                WHERE session_id = ?
                ORDER BY timestamp ASC
            """
            
            if limit:
                query += f" LIMIT {limit}"
            
            cursor = conn.execute(query, (session_id,))
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "session_id": row["session_id"],
                    "timestamp": row["timestamp"],
                    "role": row["role"],
                    "message": row["message"],
                    "sources": json.loads(row["sources_json"]) if row["sources_json"] else None,
                    "response_time_ms": row["response_time_ms"],
                    "search_score": row["search_score"]
                }
                for row in rows
            ]
    
    def get_conversation_for_llm(
        self,
        session_id: str,
        max_messages: int = 10
    ) -> List[Dict[str, str]]:
        """LLM için formatlı geçmiş (sadece role + message)"""
        history = self.get_session_history(session_id, limit=max_messages)
        return [
            {"role": row["role"], "content": row["message"]}
            for row in history
        ]
    
    def delete_session(self, session_id: str) -> int:
        """Session'ı sil"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM conversations WHERE session_id = ?",
                (session_id,)
            )
            conn.commit()
            return cursor.rowcount
    
    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Tüm session'ları getir"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT DISTINCT session_id, MIN(timestamp) as created_at
                FROM conversations
                GROUP BY session_id
                ORDER BY created_at DESC
            """)
            rows = cursor.fetchall()
            return [
                {
                    "session_id": row["session_id"],
                    "created_at": row["created_at"]
                }
                for row in rows
            ]
    
    def get_history(self, session_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Session geçmişini getir (streamlit_app için uyumlu)"""
        return self.get_session_history(session_id, limit)
    
    def save_interaction(
        self,
        session_id: str,
        user_message: str,
        bot_response: str,
        sources: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Konuşma etkileşimini kaydet"""
        # User message
        self.add_message(
            session_id=session_id,
            role="user",
            message=user_message
        )
        
        # Bot response
        response_time_ms = metadata.get("response_time_ms") if metadata else None
        search_score = metadata.get("confidence") if metadata else None
        
        self.add_message(
            session_id=session_id,
            role="assistant",
            message=bot_response,
            sources=sources,
            response_time_ms=response_time_ms,
            search_score=search_score
        )
    
    def delete_session(self, session_id: str) -> bool:
        """Belirli bir session'ı tamamen sil"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    DELETE FROM conversations 
                    WHERE session_id = ?
                """, (session_id,))
                conn.commit()
            return True
        except Exception as e:
            print(f"Session silme hatası: {e}")
            return False