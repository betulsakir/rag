# RAG Mini3 - Sağlık ve Sanat RAG Chatbot

Sağlık ve sanat alanlarında yüklenmiş PDF'ler için modüler ve basit bir **Retrieval Augmented Generation (RAG)** chatbot projesi.

## 🎯 Özellikler

### Domain-Specific RAG
- **Sağlık Domaini**: Yeme bozuklukları ve duygusal düzenleme konularında uzmanlaşmış
- **Sanat Domaini**: Sanat terapisi ve zihinsel sağlık konularında uzmanlaşmış
- **Otomatik Domain Tespiti**: Soru tipine göre otomatik olarak domain seçimi

### Modüler Mimari
- **LangGraph**: Node bazlı orkestrasyon
- **4 Aşamalı Pipeline**:
  - 📝 **Rewriter** – Soruyu domain-specific olarak iyileştirir
  - 🎯 **Supervisor** – Domain tespiti ve routing
  - 🔍 **Retriever** – Azure Search üzerinde hibrit arama (vector + keyword)
  - 🤖 **Composer** – Domain-specific prompt ile final cevap oluşturur

### Hibrit Arama
- **Hybrid Search**: Azure Search'te hibrit arama (vector + keyword)
- **Domain Filtering**: Sadece ilgili domain'deki dokümanları arar
- **Doküman Retrieval**: İlgili dokümanları bulup context olarak kullanma

### UI
- **Streamlit** ile modern chat arayüzü
- ChatGPT tarzı konuşma geçmişi
- Kaynak gösterimi
- Streaming durum mesajları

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
source .venv/bin/activate  # Windows: .venv\Scripts\activate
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

### 5. PDF Dosyalarını Hazırlayın

PDF dosyalarınızı şu klasörlere yerleştirin:
- `settings/sağlık/sağlık.pdf`
- `settings/sanat/sanat.pdf`

PDF'ler Azure Search'e indexlenmiş olmalıdır. Indexleme için Azure Search Manager kullanılabilir.

## 🎯 Kullanım

### Uygulamayı Başlatın

```bash
python main.py

# Özel port ile:
python main.py --port 8080
```

Tarayıcıda açın: `http://127.0.0.1:7860`

### RAG Pipeline

1. **Rewriter**: Kullanıcı mesajı domain-specific olarak iyileştirilir
2. **Supervisor**: Soru tipi analiz edilir ve domain tespiti yapılır
3. **Retriever**: Azure Search'te hibrit (vektör + keyword) arama yapılır, sadece ilgili domain'deki dokümanlar filtrelenir
4. **Composer**: Domain-specific prompt ile dokümanlardan nihai cevap hazırlanır; kaynak listesi oluşturulur

## 📁 Proje Yapısı

```
rag-mini3/
├── backend/
│   ├── api/
│   │   └── streamlit_app.py      # Streamlit UI
│   ├── generators/
│   │   ├── cache.py              # Cache kontrol ve güncelleme node'ları
│   │   ├── rewriter.py           # Soru iyileştirme node
│   │   ├── supervisor.py         # Domain tespiti ve routing node
│   │   ├── document_retriever.py # Doküman arama ve tool call detection node
│   │   ├── tool_node.py          # Tool execution node
│   │   └── composer.py           # Final cevap oluşturma node
│   ├── utils/
│   │   ├── azure_search_manager.py  # Azure Search yönetimi
│   │   └── prompt_loader.py         # Domain-specific prompt loader
│   ├── config_manager.py         # Konfigürasyon yönetimi
│   ├── chat_history.py           # SQLite chat history yönetimi
│   └── super_graph.py            # Ana LangGraph orkestratörü
├── settings/
│   ├── sağlık/
│   │   ├── prompts.py            # Sağlık domain prompt'ları
│   │   └── sağlık.pdf
│   └── sanat/
│       ├── prompts.py            # Sanat domain prompt'ları
│       └── sanat.pdf
├── data/
│   └── chat_history.db           # SQLite veritabanı
├── main.py                       # Ana giriş noktası
└── requirements.txt
```

## 🔄 İş Akışı

```
Kullanıcı Sorusu
    ↓
[Rewriter Node]
    ↓ Domain-specific prompt ile soru iyileştirme
[Supervisor Node]
    ↓ Domain tespiti (saglik/sanat/general)
[Retriever Node]
    ↓ Domain filter ile hibrit arama
[Composer Node]
    ↓ Domain-specific prompt ile cevap oluşturma
Final Cevap + Kaynaklar
```

## 📝 Domain-Specific Prompt'lar

Her domain için özel prompt'lar `settings/` klasöründe tanımlıdır:

- **Sağlık**: `settings/sağlık/prompts.py`
- **Sanat**: `settings/sanat/prompts.py`

Prompt'lar otomatik olarak yüklenir ve domain tespitine göre kullanılır.

## 🧪 Test

Uygulamayı test etmek için:

```bash
python main.py
```

Tarayıcıda açılan arayüzden örnek sorular sorabilir veya kendi sorularınızı test edebilirsiniz.

## 📚 Teknolojiler

- **LangGraph**: Workflow orkestrasyonu
- **LangChain**: LLM entegrasyonu
- **Azure OpenAI**: GPT ve embedding modelleri
- **Azure AI Search**: Vector ve keyword search
- **Streamlit**: Web arayüzü
- **SQLite**: Chat history saklama

## 📄 Lisans

Bu proje özel kullanım içindir.
