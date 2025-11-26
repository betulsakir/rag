"""
🔍 SuperGraph Debug Test Script
Bu script SuperGraph'ın tam akışını görmek için kullanılır
"""
import sys
from pathlib import Path

# Project root'u ekle
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.core.super_graph import SuperGraph


def test_supergraph():
    """SuperGraph'ı test et ve tüm node'ları izle"""
    
    print("\n" + "="*80)
    print("🚀 SUPERGRAPH DEBUG TEST")
    print("="*80 + "\n")
    
    # SuperGraph oluştur
    print("1️⃣ SuperGraph başlatılıyor...")
    graph = SuperGraph()
    print(f"   ✅ Session ID: {graph.session_id}\n")
    
    # Test soruları
    test_queries = [
        "Merhaba",
        "CoffeeMaster Pro özellikleri neler?",
        "Nasıl temizlenir?",  # Context aware test
        "2+2 kaç eder?"  # Agent/tool test
    ]
    
    for i, query in enumerate(test_queries, 1):
        print("\n" + "="*80)
        print(f"📝 TEST {i}/{len(test_queries)}: {query}")
        print("="*80 + "\n")
        
        # Query çalıştır
        result = graph.query(query)
        
        # Sonuçları göster
        print("\n" + "-"*80)
        print("📊 SONUÇ:")
        print("-"*80)
        print(f"Cevap: {result['answer']}")
        print(f"Kaynak sayısı: {len(result.get('sources', []))}")
        print(f"Süre: {result.get('response_time_ms', 0)}ms")
        print("-"*80 + "\n")
        
        input("▶ Devam etmek için Enter'a basın...")


if __name__ == "__main__":
    try:
        test_supergraph()
    except KeyboardInterrupt:
        print("\n\n⚠️ Test durduruldu")
    except Exception as e:
        print(f"\n❌ Hata: {e}")
        import traceback
        traceback.print_exc()
