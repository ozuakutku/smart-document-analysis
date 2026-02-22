# BELGE ANALİZİ VE SORU-CEVAP SİSTEMİ — GELİŞTİRME GÜNLÜĞÜ (DEVLOG.md)

Bu doküman, sistemin geliştirilme sürecini kronolojik olarak, alınan kararları, başarısız denemeleri, teknik engelleri ve düşünce sürecini kayıt altına almak amacıyla tutulmuştur. Amaç, sadece ortaya çıkan sonucu değil, o sonuca ulaşırken izlenen yolu ve öğrenilen dersleri de belgelemektir.

## 1. Problemi Anlama ve Parçalama
Projeye ilk başladığımda, problemi yüzeysel olarak "PDF yükle ve soru sor" şeklinde tanımlamak mümkün olsa da, bunun gerçekte birden fazla alt problem içerdiğini biliyordum.

Problemi şu temel sorulara bölerek analiz ettim:
- Belgeler nasıl güvenilir şekilde parse edilecek?
- Metin olmayan içerikler (görseller, tablolar, şemalar) nasıl anlamlandırılacak?
- Kullanıcı sorusu ile doğru belge parçaları nasıl eşleştirilecek?
- Modelin bağlam dışı cevap üretmesi nasıl engellenecek?
- Birden fazla kullanıcının belgeleri birbirinden nasıl izole edilecek?

Bu analiz sonucunda sistemi şu ana bileşenlere ayırmaya karar verdim:
1. Belge ingestion pipeline
2. Parsing ve layout extraction
3. Embedding ve vektör indexleme
4. Retrieval ve context oluşturma
5. LLM üzerinden cevap üretimi
6. Kullanıcı ve admin yönetimi

Bu ayrım, geliştirme sürecinde karmaşıklığı yönetilebilir hale getirdi.

## 2. İlk Yaklaşım: Basit Bir RAG Pipeline Kurmak
İlk hedefim mümkün olan en hızlı şekilde çalışan minimal bir RAG pipeline kurmaktı.

Başlangıç pipeline’ı şu şekildeydi:
`PDF → text extraction → chunking → embedding → vector DB → retrieval → LLM`

Bu aşamada `PyPDFLoader` kullandım çünkü kurulumu hızlıydı ve LangChain ile uyumluydu. Ancak ilk testlerde ciddi bir problem fark ettim: Tablo içeren belgelerde metin sırası tamamen bozuluyordu.

**Örnek:**
*Gerçekte:*
- Motor Gücü | 1500 HP
- Ağırlık | 2300 kg

*Extract edilen metin:*
`Motor Gücü Ağırlık 1500 HP 2300 kg`

Bu durumda model yanlış eşleşmeler yapıyordu. Bu noktada şu kararı verdim: **Metin extraction kalitesi, embedding kalitesinden daha kritikti.** Bu nedenle parsing layer’ı değiştirmeye karar verdim.

## 3. Parsing Layer’ı Yeniden Tasarlama
Alternatifleri araştırdım: `PyPDFLoader`, `pdfplumber`, `unstructured.io`, `Docling`.

`Docling`’in layout-aware parsing yaptığını gördüm. Yani sadece metni değil, doküman yapısını da koruyordu. Docling’e geçtikten sonra şu iyileşmeleri gördüm:
- Tablo yapısı korunuyordu.
- Başlıklar doğru ayırt ediliyordu.
- Chunk kalitesi ciddi şekilde arttı.

Bu değişiklik retrieval doğruluğunu gözle görülür şekilde artırdı. Önemli bir ders öğrendim: **"Garbage in → garbage out" prensibi RAG sistemlerinde çok daha kritiktir.**

## 4. OCR ve Görsel İçerik Problemi
Başlangıçta sadece metin extraction yeterli olur diye varsaydım. Ancak test belgelerinde şunları fark ettim: Mimari diyagramlar, teknik şemalar ve taranmış PDF’ler tamamen anlamsız kalıyordu.

Bu görselleri retrieval pipeline’a nasıl dahil edebileceğimizi düşündüm. Çözüm olarak **Vision model** kullanarak görseller için açıklama üretmeye karar verdim. Pipeline şu şekilde genişledi:
`image → vision model → description → embedding → vector DB`

Bu sayede sistem artık şu tip soruları cevaplayabiliyordu: *"Bu diyagram neyi gösteriyor?"* Bu özellik başlangıç planında yoktu, ancak sistemin gerçek kullanım değerini ciddi şekilde artırdı.

## 5. Kritik Bir Güvenlik Problemi: Session Isolation
Test sırasında kritik bir risk fark ettim: Vector database globaldi. Bu, User A'nın yüklediği belgenin User B'nin sorgusunda retrieve edilebileceği anlamına geliyordu. Bu kabul edilemez bir durumdu.

Bu problemi çözmek için **metadata filtering** ekledim. Her chunk şu metadata ile saklandı: `session_id`, `user_id`, `document_id`. Retrieval query şu filtre ile yapıldı: `session_id == current_session`. Bu değişiklik veri izolasyonunu garanti altına aldı.

## 6. Streaming Entegrasyonu Sırasında Yaşanan Sorun
Streaming response eklemek istediğimde beklemediğim bir problem ortaya çıktı: **FastAPI'nin SQLAlchemy session lifecycle'ı ile SSE recovery/lifecycle çatışıyordu.**

Streaming başladıktan sonra DB session kapanıyor ve `Session closed error` alıyordum. Bu problemi çözmek için streaming başlamadan önce tüm gerekli verileri memory içine aldım ve stream sırasında DB erişimini tamamen kaldırdım. Bu çözüm stabil çalıştı.

## 7. Embedding ve Retrieval Kalitesi Üzerine Gözlemler
İlk başta sadece vector similarity kullandım. Ancak bazı spesifik keyword içeren sorularda (Örn: "F-16") retrieval başarısız olabiliyordu; embedding similarity bazen bu exact terimleri kaçırıyordu.

Bu noktada **hybrid search**’in (Vector + BM25) gerekli olduğunu fark ettim. Zaman kısıtı nedeniyle bu case kapsamında tam entegre edemedim ancak baştan başlasaydım hibrit aramayı en baştan kurardım.

## 8. Prompt Engineering Üzerine Iterasyonlar
İlk system prompt sadece *"Answer the question based on context"* şeklindeydi ve yeterli değildi. Model bazen bağlam dışı cevaplar veriyordu. Prompt’u şu şekilde sertleştirdim:
- Only use provided context
- Do not use prior knowledge
- Say insufficient information if missing

Bu değişiklik hallucination oranını gözle görülür şekilde azalttı.

## 9. Admin Panel Kararı
Başlangıçta sadece tek kullanıcı için sistem kurmayı planlıyordum ancak gerçek dünya senaryolarını (belge ve kullanıcı yönetimi ihtiyacı) düşündüğümde bir admin panelinin elzem olduğuna karar verdim. Bu karar geliştirme süresini artırdı ancak sistemin profesyonelliğini ve kullanılabilirliğini ciddi şekilde artırdı.

## 10. Zamanın Nasıl Harcandığı
Toplam süre yaklaşık 7 gün sürdü. Tahmini dağılım:
- **Architecture design**: %15
- **Document parsing pipeline**: %20
- **Vector DB ve retrieval**: %20
- **Frontend**: %15
- **Debugging ve fixes**: %20
- **Prompt optimization ve testing**: %10

En fazla zaman beklediğimden farklı olarak debugging ve stabilizasyona gitti.

## 11. En Çok Zaman Kaybettiren Yanlış Varsayımlar
1. "PDF text extraction solved problem" (Gerçekte parsing en zor kısımlardan biriydi).
2. "Vector similarity tek başına yeterli" (Gerçekte anahtar kelime tabanlı arama desteği de gerekiyor).

## 12. Baştan Başlasaydım Farklı Yapacaklarım
- Hybrid search en baştan entegre edilirdi.
- Parsing layer (Docling vb.) daha en başında seçilirdi.
- Task queue (Redis/Celery) döküman işleme için en baştan kurulurdu.
- Prompt engineering daha erken aşamada optimize edilirdi.

## 13. Sonuç
Bu proje sırasında en önemli çıkarımım şudur: **RAG sistemlerinde en zor kısım model değil, veri pipeline’ıdır.** Parsing, chunking ve retrieval kalitesi doğrudan sistem kalitesini belirler; model sadece bu sürecin son halkasıdır.
