# Domain Profile — Nöbet Wiki · Query Katmanı

Bu dosya domain katmanının query-time içeriğini taşır: sorgu ayrıştırma ve
cevap kalitesi kuralları (§5), Job/Appl Lookup iş akışları ve sentez kaydı
(§6). Manifest (kimlik, tanımlayıcılar, lint, hard rules) `profile.md`'dedir;
§ numaraları üç dosya boyunca ortaktır. Query anında `profile.md` (§1–§2)
ile birlikte okunur; `profile-ingest.md` gerekmez.

## 5. Sorgu Ayrıştırma (Query Workflow öncesi)

| Pattern | Type | Example | Action |
|---|---|---|---|
| `JOB` + digits | Job ID | `JOB04091` | Job Lookup (§6) |
| All-caps 3–10 letter code | Appl code | `CLRLMT`, `MSCINCOM` | Appl Lookup (§6) |
| `<APPL> <number>` | Appl + step | `CLRLMT 4607` | Job Lookup via step → JOB ID |
| `<APPL>-<number>` | Appl + step | `MCMMATCH-4091` | Job Lookup via step |
| Free text | General query | "visa hataları" | Jenerik Query Workflow |

> Bir sorgu birden çok appl koduna eşleşıyorsa kullanıcıya sor. Adım numarası
> appl'siz geliyorsa `python tools/search.py "<adım>"` çıplak numarayı
> (yıl biçimi hariç) exact satır taramasıyla, satır içerikleriyle arar;
> BM25 pasajları bağlamı sıralar.
>
> Job Lookup ve Appl Lookup'a giren her sorgunun cevabı bir **Çözüm Adımları**
> bölümü içerir (§6'daki yenilik kuralına göre derlenir).

### Cevap kalitesi kuralları (tüm nöbet sorguları + sentezlerde zorunlu)

Bu kurallar Job Lookup, Appl Lookup ve jenerik nöbet sorgularının hepsinde
geçerlidir; syntheses'e kaydedilen cevaplar da aynı biçimi taşır:

- **Kendi kendine yeterli (self-contained):** çözüm için gereken her şey
  cevabın içinde durur — SQL, komut, sunucu/servis adları, adım sırası,
  istisnalar ve yapılmaması gerekenler kaynak sayfalardan cevaba taşınır.
  Nöbetçi hiçbir wiki sayfasını açmadan çözümü uygulayabilmelidir. Atıf
  yapılan bir sayfanın içeriği (örn. [[HsmServiceRestart]]'ın restart
  adımları) cevap gövdesine kopyalanır; "bkz." bırakılmaz.
- **Açıklayıcı:** her hata ve adım "bu ne demek → neden olur → çözüm neden
  işe yarar" düzeyinde, nöbetçinin dilinde düz Türkçeyle yazılır. Terimler
  ilk geçişte açıklanır (örn. `resubmit` = işi kuyruğa yeniden alma).
- **Gövde linksiz:** cevap metninde `[[wikilink]]` kullanılmaz. İç wiki
  jargonu (entity, concept, slug, sayfa türleri) cevaba taşınmaz.
- **Sonda kaynak listesi:** kaynak sayfalar yalnızca cevabın en sonunda
  `## Kaynak Sayfalar` başlığı altında `[[SayfaAdı]]` biçiminde listelenir;
  bu liste cevaptaki tek link yeridir (graf ve izlenebilirlik için korunur).
- **Düzen:** cevap şu akışta olur: ne olduğu (kısa) → Çözüm Adımları
  (numaralı: Kontrol → Aksiyon → Doğrulama) → Dikkat edilecekler →
  Kaynak Sayfalar.

## 6. Özel Sorgular

### Job Lookup (`query job: <JOB-id>`)

> Hız hedefi: job sorgusu **tek `search.py` çağrısı + sentezle** 1 dakikanın
> altında dönmeli. Identifier taraması hit satırlarının **içeriğini**,
> dedicated page (entity) ve kayıtlı synthesis sayfalarının içeriğini
> çıktıda taşır; ek sayfa okumaları istisnadır.

1. `python tools/search.py "<JOB-id>"` çalıştır — identifier taraması tüm
   wiki+raw'da dosya:satır isabetlerini satır içerikleriyle verir, eşleşen
   entity sayfası varsa içeriği de çıktıdadır; job'ı kapsayan kayıtlı bir
   synthesis (`wiki/syntheses/<job>-*.md`) varsa onun içeriği de aynı
   çıktıda inline gelir; BM25 pasajları bağlamı sıralar
2. **Kayıtlı synthesis varsa cevabı onun üzerine kur, yeniden üretme:**
   synthesis'ın olay tablosu, Çözüm Adımları ve Dikkat Edilecekleri cevabın
   iskeletidir. Yalnızca hit satırlarında synthesis'ın `last_updated`
   tarihinden daha yeni kayıt varsa onları tabloya/adımlara ekle ve
   "sentez sonrası gelişme" notu düş. Synthesis yoksa hit satırlarından
   derle (bu domainde tek satır = tek kayıt: tarih, sorun, sebep/müdahale)
3. Çıktı çoğunlukla tek başına yeter: hit satırları + entity sayfası içeriği
   cevap malzemesini taşır. Yalnızca içerik yetersiz kalırsa (uzun bölüm,
   geniş bağlam) ilgili slice'ı oku; gerektiğinde `--context N` ile genişlet
4. Sentezle: job ne yapar (appl sayfasından — yoksa kayıtlardan), her kayıtlı
   hata + tarih, tekrar eden örüntüler, uygulanan çözümler, kim çözdü
   (logluysa)
5. **Çözüm Adımları** üret (aşağıdaki yenilik kuralına göre) ve cevaba ekle;
   adımların dayandığı sayfaların içeriği cevaba taşınır (cevap kalitesi
   kuralları). Kayıtlı synthesis'ın adımları güncelse aynen kullanılır
6. Kaynak sayfaları cevabın sonundaki `## Kaynak Sayfalar` listesinde
   `[[PageName]]` ile topla — gövdeye link yazma
7. Kullanıcıya `wiki/syntheses/` altına kaydetmek isteyip istemediğini sor;
   cevap mevcut bir synthesis'tan geldiyse güncelleme olarak da kaydedilebilir

**Yenilik kuralı (Çözüm Adımları derleme sırası):**

- Kaynak nöbet kayıtları **yeniden eskiye** sıralanır. Ölçüt kaynak
  **başlığındaki dönem aralığıdır** (örn. `arsiv-2023-07-2024-02` >
  `2022-08-2023-07` > `2022-01-2022-08`); başlığında dönem taşımayan
  kaynaklar (örn. detay çözüm logu) en eski havuza düşer ve tie-break
  amaçlı kullanılır.
- Çözüm adımları derlenirken **en son dönem kayıtları önceliklendirilir**:
  eski kayıttaki bir adım son dönemde uygulanmıyorsa geçerliliğini
  yitirmiştür; adım değişmişse her iki versiyonu da tarih notuyla verilir.

### Appl Lookup (`query appl: <APPL-code>`)

1. `python tools/search.py "<APPL> [<adim>]"` çalıştır — identifier taraması
   hem tek başına (`CLRLMT`) hem önek biçimlerini (`CLRLMT-4607`,
   `CLRLMT 4607`) tek çağrıda bulur; eşleşen appl concept sayfasının ve bu
   appl'i kapsayan kayıtlı synthesis'ların içeriği de çıktıdadır; BM25
   pasajları bağlamı sıralar
2. Hit satırları (dosya başına ilk 20 isabet, içerikli) genelde yeterli;
   appl'i referans veren kalan kaynak ve job entity sayfalarını yalnız sentez
   için eksik kaldığında oku (`wiki/index.md` sayfa listesi için). Kayıtlı
   synthesis eşleştiyse cevabı onun üzerine kur (Job Lookup adım 2)
3. Sentezle: appl akışı ne yapar, altındaki tüm job'lar, ortak hata
   örüntüleri, tipik çözüm yaklaşımları, sıklık analizi
4. **Çözüm Adımları** üret: ortak çözümü Job Lookup'taki yenilik kuralına
   göre (en son dönem kayıtları öncelikli) derle; dayanak sayfaların
   içeriği cevaba taşınır (cevap kalitesi kuralları)
5. Kaynak sayfaları cevabın sonundaki `## Kaynak Sayfalar` listesinde
   `[[PageName]]` ile topla — gövdeye link yazma; syntheses kayıt sorusunu sor
