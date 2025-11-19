

from typing import Dict, Any
from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate


def create_rewriter_node(llm, get_chat_history=None):

    
    def rewriter_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Rewriter node - soruyu iyileştirir"""
        messages = state.get("messages", [])
        if not messages:
            state["rewritten_question"] = state.get("original_question", "")
            return state
        
        last_message = messages[-1]
        if not isinstance(last_message, HumanMessage):
            state["rewritten_question"] = state.get("original_question", "")
            return state
        
        original_question = last_message.content
        state["original_question"] = original_question
        
        chat_history_text = ""
        context_product = ""
        
        if get_chat_history:
            try:
                chat_history = get_chat_history(max_messages=6) 
                if chat_history:
                    import re
                    
                    # Önce context product'ı bul (TÜM mesajlardan - user VE assistant)
                    product_patterns = [
                        r'(CoffeeMaster\s+Pro\s+CM-\d+)',          # CoffeeMaster Pro CM-2000
                        r'(OvenMaster\s+OM-\d+)',                  # OvenMaster OM-3000
                        r'(CoffeeMaster\s+Pro)',                   # CoffeeMaster Pro
                        r'(OvenMaster)',                           # OvenMaster
                        r'(\b[A-Z][a-zA-Z]+Master\s+[A-Z][a-zA-Z]+\s+[A-Z]{2}-\d+)',  # Generic pattern
                    ]
                    
                    # DEBUG: Tüm mesajları göster
                    print(f"   🔎 Chat history'de {len(chat_history)} mesaj var:")
                    for i, msg in enumerate(chat_history, 1):
                        # Dict mi Object mi kontrol et
                        if isinstance(msg, dict):
                            content = msg.get('message', msg.get('content', ''))
                            msg_type = msg.get('role', 'unknown')
                        else:
                            content = msg.content
                            msg_type = msg.type
                        
                        preview = content[:80] + "..." if len(content) > 80 else content
                        print(f"      {i}. [{msg_type}] {preview}")
                    
                    # En son bahsedilen ürünü bul (reversed - yeniden eskiye)
                    for msg in reversed(chat_history):
                        # Dict mi Object mi kontrol et
                        if isinstance(msg, dict):
                            content = msg.get('message', msg.get('content', ''))
                            msg_type = msg.get('role', 'unknown')
                        else:
                            content = msg.content
                            msg_type = msg.type
                        
                        for pattern in product_patterns:
                            match = re.search(pattern, content)
                            if match:
                                context_product = match.group(1)
                                print(f"   🔍 Context bulundu: '{context_product}' (kaynak: {msg_type})")
                                break
                        if context_product:
                            break
                    
                    # Chat history formatla (hem user hem assistant - context için)
                    if chat_history:
                        chat_history_text = "\n\nÖNCEKİ KONUŞMA:\n"
                        for msg in chat_history:
                            # Dict mi Object mi kontrol et
                            if isinstance(msg, dict):
                                content = msg.get('message', msg.get('content', ''))
                                msg_type = msg.get('role', 'unknown')
                            else:
                                content = msg.content
                                msg_type = msg.type
                            
                            role = "Kullanıcı" if msg_type in ["human", "user"] else "Asistan"
                            # Uzun cevapları kısalt
                            content_short = content[:150] + "..." if len(content) > 150 else content
                            chat_history_text += f"{role}: {content_short}\n"
            except Exception as e:
                print(f"⚠️ Chat history hatası: {e}")
                pass
        
        # Rewriter prompt - Context-aware
        system_prompt = """Sen bir soru iyileştirme uzmanısın. Kullanıcı sorularını daha net, 
arama dostu ve anlaşılır hale getirirsin.

KURALLAR:
1. ÖNCEKİ KONUŞMAYI dikkate al - kullanıcı önceki ürün/konu hakkında konuşuyor olabilir
2. Sorunun anlamını koru
3. Belirsiz ifadeleri MUTLAKA netleştir
4. Arama motorları için optimize et
5. Türkçe dilbilgisi hatalarını düzelt

⚠️ KRİTİK: Eğer kullanıcı şunları kullanıyorsa ÜRÜN ADINI EKLE:
   - Zamirler: "bunu", "onu", "bu", "şu"
   - Belirsiz ifadeler: "nasıl temizlenir", "içeriğinde ne var", "fiyatı ne kadar"
   - İmplicit sorular: "10 kişi için ne kadar su kahve" → hangi kahve makinesi için?"""

        if context_product:
            system_prompt += f"\n\n🎯 MEVCUT CONTEXT: Kullanıcı '{context_product}' hakkında konuşuyor."
            system_prompt += f"\n   → Belirsiz ifadeleri '{context_product}' ile somutlaştır!"
        else:
            system_prompt += "\n\n⚠️ Context bulunamadı - soruyu olduğu gibi düzelt."
        
        system_prompt += chat_history_text
        system_prompt += "\n\nSadece iyileştirilmiş soruyu döndür, başka açıklama yapma."
        
        rewriter_prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "Orijinal soru: {question}\n\nİyileştirilmiş soru:")
        ])
        
        try:
            # Debug: Context kontrolü
            if context_product:
                print(f"   📌 Context Product: '{context_product}'")
            else:
                print(f"   ⚠️ Context Product: Bulunamadı!")
            
            chain = rewriter_prompt | llm
            response = chain.invoke({"question": original_question})
            rewritten = response.content.strip()
            
            # Context varken değişmemişse UYAR
            if context_product and original_question.lower() in ["bunu", "onu", "bu", "nasıl temizlenir", "içeriğinde", "fiyatı"]:
                if context_product.lower() not in rewritten.lower():
                    print(f"   ⚠️ UYARI: Context var ama rewriter ürün adını eklemedi!")
            
            print(f"📝 Rewriter: '{original_question}' → '{rewritten}'")
            state["rewritten_question"] = rewritten
        except Exception as e:
            print(f"❌ Rewriter HATA: {e}")
            # Hata durumunda orijinal soruyu kullan
            state["rewritten_question"] = original_question
        
        return state
    
    return rewriter_node

