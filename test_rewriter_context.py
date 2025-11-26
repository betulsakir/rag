"""
🔍 Rewriter Context Test
Rewriter'ın chat history'yi kullanıp kullanmadığını test et
"""
import sys
import os
from pathlib import Path

# Debug mode
os.environ["SUPERGRAPH_DEBUG"] = "true"

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.core.super_graph import SuperGraph


def test_context_awareness():
    """Context-aware rewriting test"""
    
    print("\n" + "="*80)
    print("🔍 REWRITER CONTEXT-AWARE TEST")
    print("="*80 + "\n")
    
    graph = SuperGraph()
    
    print("📝 SENARYO: Kullanıcı CoffeeMaster Pro hakkında ardışık sorular soruyor\n")
    print("🎯 BEKLENTİ: Rewriter her soruda önceki context'i kullanmalı\n")
    print("-"*80 + "\n")
    
    # Test 1: İlk soru (context oluştur)
    print("1️⃣ İLK SORU (Context Oluştur)")
    print("Soru: 'CoffeeMaster Pro kahve makinesi özellikleri neler?'")
    print("-"*40)
    result1 = graph.query("CoffeeMaster Pro kahve makinesi özellikleri neler?")
    print(f"\n✅ Cevap alındı: {result1['answer'][:100]}...\n")
    
    input("▶ Enter'a bas - İkinci soru için...")
    
    # Test 2: Belirsiz soru (context kullanmalı)
    print("\n" + "="*80)
    print("2️⃣ İKİNCİ SORU (Context Kullanmalı)")
    print("Soru: 'Bunu nasıl temizlerim?'")
    print("❓ 'Bunu' = CoffeeMaster Pro olmalı")
    print("-"*40)
    result2 = graph.query("Bunu nasıl temizlerim?")
    print(f"\n✅ Cevap alındı: {result2['answer'][:100]}...\n")
    
    input("▶ Enter'a bas - Üçüncü soru için...")
    
    # Test 3: Daha belirsiz soru
    print("\n" + "="*80)
    print("3️⃣ ÜÇÜNCÜ SORU (İmplicit Context)")
    print("Soru: '10 kişi için ne kadar su kahve lazım'")
    print("❓ 'Kahve' = CoffeeMaster Pro kahve makinesi için olmalı")
    print("-"*40)
    result3 = graph.query("10 kişi için ne kadar su kahve lazım")
    print(f"\n✅ Cevap alındı: {result3['answer'][:100]}...\n")
    
    input("▶ Enter'a bas - Dördüncü soru için...")
    
    # Test 4: Tamamen farklı soru
    print("\n" + "="*80)
    print("4️⃣ DÖRDÜNCÜ SORU (Context Shift)")
    print("Soru: 'Fiyatı ne kadar?'")
    print("❓ 'Fiyatı' = CoffeeMaster Pro'nun fiyatı olmalı")
    print("-"*40)
    result4 = graph.query("Fiyatı ne kadar?")
    print(f"\n✅ Cevap alındı: {result4['answer'][:100]}...\n")
    
    # Özet
    print("\n" + "="*80)
    print("📊 DEĞERLENDİRME")
    print("="*80)
    print("\nTerminal çıktısını kontrol et:")
    print("  ✅ Rewriter her soruda 'CoffeeMaster Pro' ekledi mi?")
    print("  ✅ 'Bunu', 'fiyatı' gibi zamirleri somutlaştırdı mı?")
    print("  ❌ Eğer hayır ise → Rewriter chat history kullanmıyor!")
    print("\n" + "="*80 + "\n")


def test_without_context():
    """Context olmadan aynı soruları test et"""
    
    print("\n" + "="*80)
    print("🔍 KONTROL TESTİ: Context Olmadan")
    print("="*80 + "\n")
    
    graph = SuperGraph()
    
    print("📝 SENARYO: Her soru ayrı session'da sorulmuş gibi\n")
    print("-"*80 + "\n")
    
    test_questions = [
        "Bunu nasıl temizlerim?",
        "10 kişi için ne kadar su kahve lazım",
        "Fiyatı ne kadar?"
    ]
    
    for i, question in enumerate(test_questions, 1):
        print(f"{i}️⃣ Soru: '{question}'")
        print("-"*40)
        
        # Her soru için YENİ graph oluştur (context yok)
        new_graph = SuperGraph()
        result = new_graph.query(question)
        
        print(f"✅ Cevap alındı\n")
        
        if i < len(test_questions):
            input("▶ Enter'a bas...")
    
    print("\n" + "="*80)
    print("📊 BEKLENTİ: Rewriter bu sorularda context bulamayacak")
    print("="*80 + "\n")


def main():
    print("\n" + "="*80)
    print("🧪 REWRITER CONTEXT TEST SÜİTİ")
    print("="*80)
    print("\nHangi testi çalıştırmak istersin?\n")
    print("1️⃣ - Context-aware test (4 ardışık soru)")
    print("2️⃣ - Context olmadan test (kontrol)")
    print("3️⃣ - Her ikisini de çalıştır")
    
    choice = input("\nSeçim (1/2/3): ").strip()
    
    if choice == "1":
        test_context_awareness()
    elif choice == "2":
        test_without_context()
    elif choice == "3":
        test_context_awareness()
        input("\n▶ İkinci teste geçmek için Enter...")
        test_without_context()
    else:
        print("❌ Geçersiz seçim!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Test durduruldu")
    except Exception as e:
        print(f"\n❌ Hata: {e}")
        import traceback
        traceback.print_exc()
