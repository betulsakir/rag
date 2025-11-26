<<<<<<< HEAD
# rag
=======
# RAG Mini3 - SuperGraph ile Geliştirilmiş RAG Projesi

Bu proje, **LangGraph framework** kullanarak geliştirilmiş bir **Retrieval Augmented Generation (RAG)** chatbot projesidir. SuperGraph (Ana Orkestratör) yapısı ile çok aşamalı RAG sistemi kullanarak, ev aletleri hakkında sorulara cevap verir.

## 🚀 Özellikler

### SuperGraph - Ana Orkestratör
- **LangGraph**: Node yapısı ile workflow orchestration
- **Agent-Based Architecture**: Tools kullanarak akıllı cevaplar
- **Çok Aşamalı İşleme**: Soru iyileştirme, ekip seçimi, doküman arama ve cevap oluşturma
- **Graph Nodes**:
  - 📝 **Rewriter**: Soruyu düzelt/iyileştir
  - 🎯 **Supervisor**: Hangi ekibi görevlendirecek?
  - 🔍 **Retriever Team**: RAG ile doküman retrieval
  - 💬 **General Answer Team**: Genel sorular için cevap
  - 🤖 **Agent Team**: Tools kullanarak akıllı cevaplar
  - 🔧 **Tool Executor**: Tool call'ları execute eder
  - ✍️ **Composer**: Final cevabı oluştur
  
### Hibrit Arama
- **Hybrid Search**: Azure Search'te hibrit arama (vector + keyword)
- **Doküman Retrieval**: İlgili dokümanları bulup context olarak kullanma

### Veri Seti
- 7 farklı ev aleti ürünü (Kahve Makinesi, Blender, Tost Makinesi, Mikrodalga, Süpürge, Ütü, Fırın)
- Her ürün için detaylı kullanım kılavuzu
- Sorun giderme, teknik özellikler, garanti bilgileri

### UI
- **Streamlit** ile modern chat arayüzü
- ChatGPT tarzı konuşma geçmişi
- Kaynak gösterimi
- SuperGraph workflow ile çok aşamalı işleme

## 📋 Gereksinimler

- Python 3.8+
- Azure OpenAI hesabı
- Azure AI Search servisi
- `.env` dosyası ile konfigürasyon

## 🛠️ Kurulum

### 1. Repository'yi Klonlayın

```bash
git clone <repository-url>
cd rag-mini3
```

### 2. Virtual Environment Oluşturun

```bash
python -m venv .venv
source .venv/bin/activate  
```

### 3. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 4. Konfigürasyon

`settings/.env` dosyasını oluşturun ve aşağıdaki değişkenleri doldurun:

```env
# Azure Search
SEARCH_ENDPOINT=https://your-search-service.search.windows.net
SEARCH_API_KEY=your-search-api-key
INDEX_NAME=your-index-name

# Azure OpenAI - GPT
OPENAI_ENDPOINT=https://your-openai.openai.azure.com
OPENAI_API_KEY=your-openai-api-key
OPENAI_DEPLOYMENT=gpt-4
OPENAI_API_VERSION=2024-08-01-preview

# Azure OpenAI - Embeddings
EMBEDDING_ENDPOINT=https://your-openai.openai.azure.com
EMBEDDING_API_KEY=your-embedding-api-key
EMBEDDING_DEPLOYMENT=text-embedding-ada-002
EMBEDDING_API_VERSION=2023-05-15
```

### 5. Index Oluşturma

Azure Search index'ini oluşturmak için:

```bash
python backend/utils/azure_search_manager.py
```

Bu komut:
- Index'i oluşturur
- JSON dosyasındaki verileri chunk'lara böler
- Her chunk için embedding oluşturur
- Index'e yükler

## 🎯 Kullanım

### Uygulamayı Başlatın

```bash
python main.py

# Özel port ile:
python main.py --port 8080
```

Tarayıcıda açın: `http://127.0.0.1:7860`

### SuperGraph Workflow

Proje **SuperGraph** (Ana Orkestratör) yapısı kullanır. Çok aşamalı işleme ile:
1. Soruyu iyileştirir (Rewriter)
2. Hangi ekibin cevap vereceğine karar verir (Supervisor)
3. **Ekip seçimi:**
   - **Retriever Team**: RAG ile doküman araması
   - **General Team**: Genel sorulara cevap
   - **Agent Team**: Tools kullanarak akıllı cevaplar (hesaplama, ürün listesi, vb.)
4. **Tool Executor**: Agent'ın tool call'larını execute eder
5. Final cevabı oluşturur (Composer)

### Tools (Agent Araçları)

Agent Team şu tools'ları kullanabilir:
- 🔍 **document_search**: Doküman araması (query, top_k)
- 📦 **get_product_info**: Ürün bilgisi (product_id)
- 🧮 **calculate**: Matematiksel hesaplama (expression)
- 📋 **list_all_products**: Tüm ürünleri listele



### Dosya İlişkileri

```
main.py
  └── streamlit_app.py
        └── super_graph.py (SuperGraph - Ana Orkestratör)
              ├── ConfigManager
              ├── ChatHistoryManager
              ├── AzureChatOpenAI (LLM)
              ├── AzureOpenAIEmbeddings
              │
              ├── HybridSearch
              │     └── AzureSearch (Vector Store)
              │
              └── Graph Nodes
                    ├── Rewriter Node (Soruyu iyileştir)
                    ├── Supervisor Node (Ekip seçimi)
                    ├── Retriever Team Node (Doküman arama)
                    ├── General Answer Team Node (Genel sorular)
                    ├── Agent Team Node (Tools ile akıllı cevaplar)
                    ├── Tool Executor Node (Tool execution)
                    └── Composer Node (Final cevap)
```

## 🐛 Debug ve Test

### Test Script

Projeyi test etmek için:

```bash
python test_supergraph.py
```

Test modları:
1. **Tek Sorgu Test**: Basit debug için
2. **Context Memory Test**: 2 ardışık soru (context takibi)
3. **Node-by-Node Test**: Her node'u ayrı test et
4. **Hepsi**: Tüm testleri çalıştır

### VS Code Debug

`.vscode/launch.json` hazır! F5'e basıp seç:
- 🐛 **Debug SuperGraph Test** - Test script debug
- 🌐 **Debug Streamlit App** - UI debug
- 🔍 **Debug Azure Search Manager** - Indexleme debug
- 📝 **Debug Current File** - Aktif dosya debug

#### Breakpoint Noktaları:

**SuperGraph Query:**
- `backend/core/super_graph.py` Line 225 (User mesajı kayıt)
- `backend/core/super_graph.py` Line 242 (Graph invoke)

**Node'lar:**
- `backend/core/nodes/rewriter.py` Line 46 (Chat history)
- `backend/core/nodes/supervisor.py` Line 55 (Karar)
- `backend/core/nodes/retriever_team.py` Line 28 (Arama)
- `backend/core/nodes/composer.py` Line 30 (Context oluşturma)

Detaylı dokümantasyon:
- 📖 [İş Akışları Detaylı Rehber](docs/WORKFLOW_DETAILED.md) - Tüm senaryolar ve node detayları
- 🐛 [Debug Rehberi](docs/DEBUG_GUIDE_DETAILED.md) - Adım adım debug ve breakpoint noktaları
- 🔄 [İş Akışları](docs/WORKFLOW.md) - Genel mimari ve akış

### Logs

Terminal'de debug logları görmek için:

```bash
# Streamlit çalıştır (loglar terminal'de görünür)
python main.py

# Test script çalıştır
python test_supergraph.py
```

Loglar:
- 📝 `Rewriter: 'soru' → 'iyileştirilmiş soru'`
- 🎯 `Supervisor: Karar = retriever`
- 🔍 `Retriever: 5 doküman bulundu`
- ✍️ `Composer: 5 doküman alındı`




>>>>>>> 807db1a (first version of rag - kullanım kılavuzu)
