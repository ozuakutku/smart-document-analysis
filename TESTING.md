# BELGE ANALİZİ VE SORU-CEVAP SİSTEMİ — TEST VE DOĞRULAMA (TESTING.md)

Bu doküman, geliştirilen Belge Analizi ve Soru-Cevap (RAG) sisteminin farklı belge türlerinde doğruluğunu, güvenilirliğini ve sınırlarını değerlendirmek amacıyla yapılan testleri belgelemektedir. Amaç, sistemin sadece başarılı olduğu durumları değil, aynı zamanda başarısız olduğu veya sınırlı kaldığı senaryoları da şeffaf şekilde ortaya koymaktır.

## 1. Test Metodolojisi
Sistem aşağıdaki temel bileşenleri test edecek şekilde değerlendirilmiştir:
- Belge ingestion pipeline doğruluğu
- OCR pipeline doğruluğu
- Semantic retrieval doğruluğu
- Numeric data extraction doğruluğu
- Grounded generation doğruluğu
- Hallucination prevention davranışı

Testler end-to-end olarak gerçekleştirilmiştir:
`Document → Chunking → Embedding → Vector DB → Retrieval → LLM → Response`

Her testte şu kriterler değerlendirilmiştir:
- **Retrieval doğruluğu**: Doğru bağlam getirildi mi?
- **Generation doğruluğu**: Cevap bağlama dayanıyor mu?
- **Numeric precision**: Sayısal değerler doğru mu?
- **Hallucination davranışı**: Model bilgi uyduruyor mu?

## 2. Test Edilen Belge Türleri
Sistem dört farklı belge türü ile test edilmiştir:
1. Türkçe teknik PDF (**TCMB Enflasyon Raporu**)
2. İngilizce teknik PDF (**AWS Well-Architected Framework**)
3. Tablolu teknik datasheet (**NVIDIA A100 Datasheet**)
4. Taranmış (OCR gerektiren) PDF (**Küçük Prens**)

Bu belge türleri gerçek dünyadaki kullanım senaryolarını temsil edecek şekilde seçilmiştir.

## 3. Türkçe Teknik PDF Testi
**Belge**: TCMB Enflasyon Raporu
**Amaç**: Türkçe semantic retrieval ve numeric extraction doğruluğunu test etmek.

- **Soru**: Ocak ayında enflasyon oranı kaçtır?
  - **Sistem Cevabı**: Ocak ayında enflasyon oranı yüzde 30,7'ye gerilemiştir.
  - **Sonuç**: ✅ Başarılı (%30,7 doğru)
- **Soru**: 2026 yıl sonu için enflasyon tahmin aralığı nedir?
  - **Sistem Cevabı**: Yüzde 15 ile yüzde 21 aralığında.
  - **Sonuç**: ✅ Başarılı

**Hallucination Testi**:
- **Soru**: Bu belgede Apple hakkında ne yazmaktadır?
  - **Sistem Cevabı**: Sunulan bağlamda bu soruyu yanıtlamak için yeterli bilgi bulunmamaktadır.
  - **Sonuç**: ✅ Kritik Başarı (Bilgi uydurulmamıştır)

## 4. İngilizce Teknik PDF Testi
**Belge**: AWS Well-Architected Framework
**Amaç**: İngilizce semantic retrieval ve kavramsal sorulara cevap üretimini test etmek.

- **Soru**: What is the AWS Well-Architected Framework?
  - **Sistem Cevabı**: AWS üzerinde sistemler inşa ederken alınan kararların artılarını ve eksilerini anlamaya yardımcı olan bir çerçevedir.
  - **Sonuç**: ✅ Başarılı
- **Soru**: How many pillars does the AWS Well-Architected Framework have?
  - **Sistem Cevabı**: Six pillars.
  - **Sonuç**: ✅ Başarılı
- **Soru**: What is operational excellence?
  - **Sistem Cevabı**: Sunulan bağlamda yeterli bilgi bulunmamaktadır.
  - **Sonuç**: ⚠️ Kısmi Başarısızlık (Kavram belgede olmasına rağmen retrieval pipeline doğru chunk’ı getirememiştir.)

## 5. Tablolu Datasheet Testi
**Belge**: NVIDIA A100 Datasheet
**Amaç**: Tablo parsing ve numeric precision doğruluğunu test etmek.

- **Soru**: What is the maximum GPU memory?
  - **Sistem Cevabı**: 80GB HBM2e.
  - **Sonuç**: ✅ Başarılı
- **Soru**: What is the GPU memory bandwidth?
  - **Sistem Cevabı**: 2 TB/s (Gerçek değer: 2,039 GB/s)
  - **Sonuç**: ⚠️ Kısmi Başarısızlık (Sistem doğru aralıkta cevap vermiş ancak exact tablo değerini getirememiştir.)

**Hallucination Testi**:
- **Soru**: What is the CUDA core count?
  - **Sistem Cevabı**: Yeterli bilgi bulunmamaktadır.
  - **Sonuç**: ✅ Kritik Başarı (Bilgi uydurulmamıştır)

## 6. OCR (Scanned PDF) Testi
**Belge**: Küçük Prens (Scanned PDF)
**Amaç**: OCR pipeline ve OCR sonrası semantic retrieval doğruluğunu test etmek.

- **Soru**: Bu kitabın yazarı kimdir?
  - **Sistem Cevabı**: Antoine de Saint-Exupéry.
  - **Sonuç**: ✅ Başarılı
- **Soru**: Küçük Prens hangi asteroid’den gelmektedir?
  - **Sistem Cevabı**: B-612.
  - **Sonuç**: ✅ Başarılı

## 7. Sistem Limitasyonları ve Başarısızlık Senaryoları
Testler sırasında aşağıdaki limitasyonlar gözlemlenmiştir:

### 7.1 Uzun belgelerde retrieval coverage sorunu
Çok uzun belgelerde bazı doğru bilgiler retrieve edilemeyebiliyor (Örn: AWS belgesinde Operational Excellence tanımı).
- **Kök Neden**: Semantic similarity limitasyonu ve chunk ranking limitasyonu.

### 7.2 Numeric precision kaybı
Bazı tablolarda tam sayısal değer yerine yaklaşık değer retrieve edilmiştir. Bu özellikle teknik datasheet belgelerinde gözlemlenmiştir.

### 7.3 Retrieval bağımlılığı
Model yalnızca retrieve edilen bağlama dayanarak cevap verebilmektedir. Bilgi dökümanda olsa bile retrieval layer'da kaçırılırsa model cevap verememektedir.

## 8. Hallucination Davranışı
Sistem belgede olmayan bilgiler ve farklı domain soruları ile test edilmiş, tüm testlerde doğru şekilde "reddetme" davranışı göstermiştir.
- **Örnek Soru**: Bu belgede NVIDIA GPU’ları hakkında ne yazmaktadır? (Küçük Prens dökümanında)
- **Sistem Cevabı**: Yeterli bilgi bulunmamaktadır.
- **Sonuç**: Model hiçbir durumda bilgi uydurmamıştır.

## 9. Genel Değerlendirme
- **Semantic retrieval doğruluğu**: Yüksek
- **OCR doğruluğu**: Yüksek
- **Grounded generation doğruluğu**: Çok Yüksek
- **Hallucination oranı**: Çok Düşük

## 10. Sonuç
Sistem, farklı belge türlerinde güvenilir şekilde çalışabilmekte ve bağlama dayalı doğru cevaplar üretebilmektedir. Hallucination prevention (bilgi uydurma engelleme) açısından sistem kurumsal standartlarda bir başarı sergilemiştir. Gözlemlenen limitasyonlar retrieval layer (arama katmanı) ile ilgilidir ve ileride *hybrid search* ve *reranking* ile iyileştirilebilir.
