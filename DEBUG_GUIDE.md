# 🔍 SuperGraph Debug Kılavuzu

Bu dosya, SuperGraph'ın çalışma akışını izlemek için debug sisteminin nasıl kullanılacağını açıklar.

---

## 🎯 Ne İşe Yarar?

SuperGraph'ın:
- Hangi node'ları çalıştırdığını
- Her node'un ne zaman başladığını/bittiğini
- State'in nasıl değiştiğini
- Hangi ekip kararı verildiğini

**CANLI** olarak görebilirsiniz!

---

## 🚀 Kullanım Yöntemleri

### **YÖNTEM 1: Terminal'de Basit Test (Önerilen Başlangıç)**

```bash
# Debug modu AÇIK
export SUPERGRAPH_DEBUG=true
python test_debug.py
```

### **YÖNTEM 1B: Rewriter'ı Özel Test Et**

```bash
# Rewriter'ın context-aware olup olmadığını test et
export SUPERGRAPH_DEBUG=true
python -c "
from backend.core.super_graph import SuperGraph
graph = SuperGraph()

print('TEST 1: İlk soru')
graph.query('CoffeeMaster Pro özellikleri neler?')

print('\n\nTEST 2: Context-aware test (bunu = CoffeeMaster Pro olmalı)')
graph.query('Bunu nasıl temizlerim?')
"
```

**Ne olacak:**
- Her node çalıştığında terminal'de göreceksin
- State değişimlerini göreceksin
- Her testten sonra Enter'a basarak devam edeceksin

---

### **YÖNTEM 2: VS Code Debugger (Detaylı Debug)**

#### Adım 1: Breakpoint Koy
```python
# Örneğin super_graph.py'da query() fonksiyonuna:
def query(self, question: str):
    breakpoint()  # VEYA satır numarasına tıkla (kırmızı nokta)
    ...
```

#### Adım 2: Debug Başlat
1. VS Code'da **F5** bas
2. "🔧 Test SuperGraph (Debug)" seç
3. Program breakpoint'te duracak

#### Adım 3: Adım Adım İlerle
- **F10** → Bir satır atla (Step Over)
- **F11** → Fonksiyon içine gir (Step Into)
- **Shift+F11** → Fonksiyondan çık (Step Out)
- **F5** → Sonraki breakpoint'e kadar devam et

#### Adım 4: State'i İzle
Sol panelde "Variables" bölümünden:
- `state` → Mevcut state'i gör
- `result` → Node sonucunu gör
- `self` → SuperGraph instance'ını gör

---

### **YÖNTEM 3: Streamlit ile Debug**

```bash
# Debug modu AÇIK
export SUPERGRAPH_DEBUG=true

# Streamlit başlat
python main.py
```

**Ne olacak:**
- Terminal'de tüm node akışını göreceksin
- Aynı anda Streamlit UI'da chat yapabilirsin
- Her mesajda terminal'de hangi node'ların çalıştığını göreceksin

---

### **YÖNTEM 4: VS Code Debugger + Streamlit**

1. VS Code'da **F5** bas
2. "🚀 Streamlit App (Debug Mode)" seç
3. Breakpoint koyduğun yerlerde duracak
4. Browser'da chat yaparken debug yapabilirsin

---

## 📊 Ne Göreceksin?

### Örnek Terminal Çıktısı:

```
================================================================================
▶️  REWRITER NODE BAŞLADI
================================================================================
📊 State Özeti:
   • Original Q: Kahve makinesi nasıl temizlenir?
   • Rewritten Q: N/A...
   • Team Decision: N/A
   • Retrieved Docs: 0 adet
📝 Rewriter: 'Kahve makinesi nasıl temizlenir?' → 'CoffeeMaster Pro kahve makinesini nasıl temizlerim?'
✅ REWRITER NODE BİTTİ
================================================================================

================================================================================
▶️  SUPERVISOR NODE BAŞLADI
================================================================================
📊 State Özeti:
   • Original Q: Kahve makinesi nasıl temizlenir?
   • Rewritten Q: CoffeeMaster Pro kahve makinesini nasıl tem...
   • Team Decision: N/A
   • Retrieved Docs: 0 adet
🎯 Supervisor: Karar = retriever
✅ SUPERVISOR NODE BİTTİ
================================================================================

================================================================================
▶️  RETRIEVER TEAM NODE BAŞLADI
================================================================================
📊 State Özeti:
   • Original Q: Kahve makinesi nasıl temizlenir?
   • Rewritten Q: CoffeeMaster Pro kahve makinesini nasıl tem...
   • Team Decision: retriever
   • Retrieved Docs: 0 adet
🔍 Retriever Team: Azure Search sorgusu yapılıyor...
   ✅ 5 döküman bulundu
✅ RETRIEVER TEAM NODE BİTTİ
================================================================================

================================================================================
▶️  COMPOSER NODE BAŞLADI
================================================================================
📊 State Özeti:
   • Original Q: Kahve makinesi nasıl temizlenir?
   • Rewritten Q: CoffeeMaster Pro kahve makinesini nasıl tem...
   • Team Decision: retriever
   • Retrieved Docs: 5 adet
✍️ Composer: Final cevap oluşturuluyor...
✅ COMPOSER NODE BİTTİ
================================================================================

📊 SONUÇ:
--------------------------------------------------------------------------------
Cevap: CoffeeMaster Pro kahve makinesini temizlemek için şu adımları izleyin...
Kaynak sayısı: 5
Süre: 2340ms
--------------------------------------------------------------------------------
```

---

## 🛠️ Debug Mode Açma/Kapama

### macOS/Linux (Terminal):
```bash
# AÇMAK için:
export SUPERGRAPH_DEBUG=true

# KAPATMAK için:
export SUPERGRAPH_DEBUG=false
```

### Windows (PowerShell):
```powershell
# AÇMAK için:
$env:SUPERGRAPH_DEBUG = "true"

# KAPATMAK için:
$env:SUPERGRAPH_DEBUG = "false"
```

---

## 🎯 Hangi Yöntemi Kullanmalıyım?

| Durum | Önerilen Yöntem |
|-------|-----------------|
| İlk kez öğreniyorum | ✅ Yöntem 1 (Terminal Test) |
| Belirli bir hatayı bulmak istiyorum | ✅ Yöntem 2 (VS Code Debugger) |
| Production'a yakın test | ✅ Yöntem 3 (Streamlit + Log) |
| Kompleks bug | ✅ Yöntem 4 (Streamlit + Debugger) |

---

## 🔍 Breakpoint Önerileri

### super_graph.py:
```python
# Line ~270: Query başlangıcı
def query(self, question: str):
    breakpoint()  # Buraya koy

# Line ~280: Initial state oluşturma
initial_state = {...}
breakpoint()  # State'i incele

# Line ~290: Graph invoke
final_state = self.graph.invoke(initial_state)
breakpoint()  # Final state'i gör
```

### Node'larda:
```python
# rewriter.py - Line ~40
rewritten = response.content.strip()
breakpoint()  # Rewrite sonucunu gör

# supervisor.py - Line ~50
decision = response.content.strip().lower()
breakpoint()  # Karar ne?

# retriever_team.py - Line ~30
docs = self.hybrid_search.search(...)
breakpoint()  # Kaç döküman bulundu?
```

---

## 💡 İpuçları

1. **Her node'un çıktısına dikkat et**
   - Rewriter düzgün çalışıyor mu?
   - Supervisor doğru karar veriyor mu?
   - Retriever döküman buluyor mu?

2. **State değişimlerini izle**
   - `original_question` vs `rewritten_question`
   - `team_decision` ne?
   - `retrieved_docs` kaç tane?

3. **Süreleri kontrol et**
   - Hangi node uzun sürüyor?
   - Optimize edilebilir mi?

4. **Hata durumlarını test et**
   - Azure Search down ise ne olur?
   - LLM timeout'a düşerse ne olur?
   - Belirsiz soru sorulursa ne olur?

---

## 🐛 Sık Karşılaşılan Sorunlar

### 1. "SUPERGRAPH_DEBUG değişkeni tanınmıyor"
**Çözüm:**
```bash
# Her terminal oturumunda export yapmalısın
export SUPERGRAPH_DEBUG=true

# VEYA .bashrc / .zshrc'ye ekle:
echo 'export SUPERGRAPH_DEBUG=true' >> ~/.zshrc
source ~/.zshrc
```

### 2. "Breakpoint çalışmıyor"
**Çözüm:**
- VS Code'da Python Debugger extension yüklü mü?
- `justMyCode: false` ayarı var mı? (launch.json'da)
- Doğru launch configuration seçili mi? (F5'te)

### 3. "Çok fazla log var, okuyamıyorum"
**Çözüm:**
```bash
# Log'u dosyaya yönlendir:
python test_debug.py > debug_output.txt 2>&1

# Sonra dosyayı aç:
code debug_output.txt
```

---

## ✅ Başarılı Debug Örneği

```bash
$ export SUPERGRAPH_DEBUG=true
$ python test_debug.py

🚀 SUPERGRAPH DEBUG TEST
================================================================================

1️⃣ SuperGraph başlatılıyor...
   ✅ Session ID: abc-123-def

================================================================================
📝 TEST 1/4: Merhaba
================================================================================

[REWRITER NODE BAŞLADI]
📝 Rewriter: 'Merhaba' → 'Merhaba'
[REWRITER NODE BİTTİ]

[SUPERVISOR NODE BAŞLADI]
🎯 Supervisor: Karar = general
[SUPERVISOR NODE BİTTİ]

[GENERAL TEAM NODE BAŞLADI]
💬 General Team: Genel cevap oluşturuluyor...
[GENERAL TEAM NODE BİTTİ]

[COMPOSER NODE BAŞLADI]
✍️ Composer: Final cevap oluşturuluyor...
[COMPOSER NODE BİTTİ]

📊 SONUÇ:
--------------------------------------------------------------------------------
Cevap: Merhaba! Size nasıl yardımcı olabilirim?
Kaynak sayısı: 0
Süre: 1240ms
--------------------------------------------------------------------------------

▶ Devam etmek için Enter'a basın...
```

---

## 🎓 Sonraki Adımlar

1. ✅ Terminal'de test et (`python test_debug.py`)
2. ✅ VS Code debugger'ı dene (F5)
3. ✅ Kendi test sorularını yaz
4. ✅ Farklı senaryoları test et
5. ✅ Node'ları optimize et

---

**Başarılar! 🚀**
