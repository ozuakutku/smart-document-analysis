# Akıllı Doküman Analiz ve Asistan Sistemi

Modern yapay zeka teknolojileri (Gelişmiş RAG, OpenAI dil modelleri ve Vektör Veritabanları) kullanılarak geliştirilmiş, kurumsal kullanıma uygun akıllı doküman analiz ve bilgi çıkarma sistemi.

## 🚀 Öne Çıkan Özellikler

- **Çoklu Format Desteği:** PDF, DOCX, TXT ve MD formatlarındaki belgeleri güvenli ve asenkron bir şekilde sisteme yükleyin.
- **Akıllı Arama ve Q&A:** Yüklediğiniz belgeler üzerinde RAG (Retrieval-Augmented Generation) mimarisiyle semantik arama yapın. Sorduğunuz sorulara doğrudan belgelerin içerisinden, sayfa referanslarıyla doğrulanabilir cevaplar alın.
- **Gelişmiş Modern Arayüz:** Next.js ve TailwindCSS altyapısıyla oluşturulmuş, kullanıcı dostu, hızlı ve akıcı bir web deneyimi. Karanlık ve aydınlık mod tam uyumluluğu.
- **Tam Güvenlik ve Uyolasyon:** Sisteme yüklediğiniz belgeler ve yaptığınız sohbetler sadece size aittir. JWT tabanlı güvenli kimlik doğrulama ile tam oturum izolasyonu sağlanır.
- **Yönetim Paneli (Admin):** Sistem yöneticileri için, kayıtlı kullanıcıların ve tüm yüklenen dokümanların trafiğini denetleyebilecekleri raporlama arayüzü.

## 🏗️ Teknoloji Yığını

- **Backend:** FastAPI, Python, SQLAlchemy (SQLite Database)
- **Yapay Zeka (AI):** OpenAI (`gpt-4o-mini`, `text-embedding-3-small`), LangChain tabanlı RAG pipeline
- **Vektör Veritabanı:** Qdrant (Lokal yüksek performanslı arama motoru)
- **Frontend:** Next.js (React), Tailwind CSS, Lucide Icons, Markdown İşleme
- **Altyapı & Dağıtım:** Docker, Docker Compose

---

## ⚡ Hızlı Başlangıç (Docker ile Tek Satırda Kurulum)

Projeyi çalıştırmak Docker altyapısı sayesinde tamamen otomatikleştirilmiş ve son derece basittir. Bilgisayarınızda herhangi bir Python veya Node.js kurulumuna ihtiyaç duymadan sistemi ayağa kaldırabilirsiniz.

### 1. Ortam Değişkenlerini Ayarlama

Öncelikle projenin temel yapılandırmalarını oluşturmalıyız. Proje klasöründeyken şu komutları çalıştırıp `.env` (gizli ayar) dosyalarını oluşturun:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

**⚠️ ÖNEMLİ:** Yapay zekanın yanıt üretebilmesi için bir OpenAI API anahatarına ihtiyacınız var. Oluşturduğunuz `backend/.env` dosyasını bir metin editörüyle açın ve aşağıdaki satıra kendi API anahtarınızı yapıştırın:

```env
OPENAI_API_KEY="sk-proj-BURAYA_KENDI_API_KEYINIZI_YAZIN"
```
*(Dosyadaki diğer ayarlarda hiçbir değişiklik yapmanıza gerek yoktur. Qdrant ve API adresleri gibi ayarlar Docker için zaten optimize edilmiştir.)*

### 2. Projeyi Başlatma

Terminalde projenin kök (ana) dizininde (yani `docker-compose.yml` dosyasının bulunduğu yerde) olduğunuza emin olun ve şu tek komutu çalıştırın:

```bash
docker compose up --build
```

*(Bu komut gerekli arka plan (backend), ön yüz (frontend) ve veritabanı (qdrant) servislerini otomatik indirip kuracaktır. Sadece internet hızınıza bağlı olarak ilk seferde birkaç dakika sürebilir, sonrasında saniyeler içinde açılır.)*

### 3. Uygulamaya Erişim

Kurulum tamamlandığında ve logların durulduğunu gördüğünüzde tarayıcınızı açarak aşağıdaki adreslerden sisteme erişebilirsiniz:

- 🎨 **Kullanıcı Arayüzü:** [http://localhost:3000](http://localhost:3000)
- ⚙️ **Backend API (Sağlık kontrolü):** [http://localhost:8000](http://localhost:8000)
- 📚 **Geliştirici Swagger API Dokümantasyonu:** [http://localhost:8000/docs](http://localhost:8000/docs)

**Giriş Yapmak İçin:**
Sistem ayağa kalktığında arayüzdeki "Hesap Oluştur" adımından saniyeler içinde yepyeni bir üyelik açabilirsiniz. 

**Admin Paneline Giriş Yapmak İçin:**
Ayrıca yetkili arayüzünü incelemek isterseniz, sistem ayağa kalkarken otomatik oluşan yönetici hesabını kullanabilirsiniz:
- **E-posta:** `admin@example.com`
- **Şifre:** `admin123`

---

## 📁 Proje Yapısı ve Görevleri

\`\`\`text
/
├── backend/                  # Sınırların çizildiği, iş mantığının yapıldığı API Kalbi
│   ├── app/                  # RAG Mimarisi, endpointler ve PDF parse işlemleri
│   ├── data/                 # Kullanıcılardan gelen dosyaların lokal olarak saklandığı sandık
│   └── requirements.txt      # Gerekli python paketleri listesi
├── frontend/                 # Son kullanıcıya dokunan modern yüz
│   ├── app/                  # Tüm sayfalar ve ekran akışları (Next.js)
│   └── components/           # Tekrar kullanılabilen küçük arayüz blokları
└── docker-compose.yml        # Parçaları bir araya getirip orkestra şefliği yapan dosya
\`\`\`

---

## 🛠️ Yerel Makinede Geliştirme (Lokal Kurulum)

Sistemi Docker **kullanmadan** doğrudan kendi bilgisayarınızda geliştirmek/çalıştırmak isterseniz:

**Backend (1. Terminal):**
```bash
cd backend
python3 -m venv .venv               # Sanal ortam yaratır
source .venv/bin/activate           # Sanal ortamı başlatır (Windows: .venv\Scripts\activate)
pip install -r requirements.txt     # Kütüphaneleri kurar
uvicorn app.main:app --reload --port 8000 # Sunucuyu canlandırır
```

**Frontend (2. Terminal):**
```bash
cd frontend
npm install                         # Gerekli kütüphaneleri indirir
npm run dev                         # Canlı arayüz tasarlama modunda ayağa kaldırır
```
