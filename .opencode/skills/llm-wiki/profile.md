---
domain: nobet
description: "Takas Production nöbet loglari wiki'si — job/appl hata analizi, tekrar eden sorunlar ve cozumler"
languages: [tr, en]
---

# Domain Profile — Nöbet (Shift On-Call) Wiki

Bu dosya jenerik wiki motorunun (SKILL.md) bu domaine özelleşen her şeyini
taşır. Motorun işaret ettiği hook noktalarında buradaki tanımlar uygulanır.
Başka bir domain wiki'si kurmak için sadece bu dosyanın içeriği değişir.

## 1. Kimlik ve Tetikleyiciler

Bu wiki bankanın Takas (Clearing/Settlement) production nöbet loglarını
tutar. Tipik kullanıcı soruları:

- *"MSCINCOM job'larında hangi hatalar tekrar ediyor?"*
- *"JOB00684 neden hata aldı?"*
- *"CLRLMT 4607 hatası nedir?"*
- *"Visa hataları için hangi çözümler uygulandı?"*

Domain tetikleyicileri: kullanıcı bir JOB ID'si (`JOB` + 5 hane), bir appl
kodu (`CLRLMT`, `MSCINCOM`, `VEPPOUT`, `MCMMATCH`, ...) veya nokta-atışı
(`<appl> <adim>` biçiminde) bir hata sorduğunda aşağıdaki §5-§6 kuralları
jenerik Query Workflow'a göre önceliklidir.

**Çözüm adımları koşulu:** job/appl hata sorgularının sentezinde yalnız hata
listesi değil, **Çözüm Adımları** da üretilir (§3 şablonları, §6). Bu adımlar
derlenirken öncelikli olarak **en son dönem nöbet kayıtlarına** bakılır;
yenilik kuralının ölçütü ve kaynak sıralaması §6'da tanımlıdır.

Ingest sırasında kaynaklar çoğunlukla nöbet logu, yardım kitabı, sunucu
listesi ve nöbetçi görev listeleridir — §4'teki şablon kullanılır.

## 2. Tanımlayıcı Çıkarma (Ingest adım 8'in domain uygulaması)

İki ayrı tanımlayıcı tipi vardır, ikisi de yakalanmalıdır:

- **JOB ID** — `JOB` + 5 hane, örn. `JOB04091`, `JOB00684`.
- **Appl code** — 3-10 haneli büyük harf kod, ör. `CLRLMT`, `MSCINCOM`,
  `VEPPOUT`, `MCMMATCH`, `CLRDWOUT`, `EOD`, `IMPCLRFL`, `BKMINCOM`,
  `CLRRECON`, `CLRFRAUD`, `VCRMATCH`, `VISEPPI`, `CLREVAMC`, `CLRKKPTM`,
  `DSCINCOM`, `BKM...`/`CLR...` ailesi. Loglarda hem tek başına
  (`CLRLMT`) hem öneki biçiminde (`CLRLMT-4607`, `CLRLMT 4607`) görünür.

Her JOB ID ve appl code için bir sayfa var olduğundan emin ol (§3):

- Aynı JOB ID **2+ kaynakta** görünüyor **veya** tekrar eden hatası varsa →
  entity sayfası **zorunlu**.
- Her appl code için concept sayfası zorunlu (o appl altındaki job'ları ve
  hata örüntülerini toplar).

Tersine dönüş: `<appl> <adim>` (örn. `CLRLMT 4607`) → JOB ID'sini ara
(`wiki/entities/JOB*.md` + kaynak sayfalarında 4607 araması).

## 3. Özel Sayfa Şablonları

### Job Page — `wiki/entities/JOBxxxxx.md`

```markdown
---
title: "JOB04091 — MCMMATCH MCOM Queue"
type: entity
tags: [job, mscmatch]
sources: [nobet-log-2022-q2]
last_updated: YYYY-MM-DD
---

## Summary
Short description of what this job does.

## Application
- **Appl code:** MCMMATCH
- **Category:** Mastercard matching

## Recurring Errors
- **<Date>:** <error description and resolution>
- **<Date>:** <error description and resolution>

## Pattern
Recurring KMU connection error. Resolution typically involves HSM service
restart on kwaklapp02, then resubmit.

## Known Resolutions
- [[ResubmitWorkflow]] — first-line approach
- [[HsmServiceRestart]] — when KMU connection fails
- [[CompleteStatus]] — when retry won't resolve

## Çözüm Adımları
1. **Kontrol:** <hangi tablo/dosya/servis kontrol edilir>
2. **Aksiyon:** <sıralı operasyonel adımlar — sorgu, status update, trigger,
   dosya taşıma, servis restart, resubmit/complete kararı>
3. **Doğrulama:** <adımın başarısının teyidi>

Her adım kaynak nöbet kaydına `[[PageName]]` ile cite edilir; adımlar §6
yenilik kuralına göre en son dönem kayıtlarından derlenir. Eski kayıttaki
bir adım son dönemde uygulanmıyorsa geçerliliğini yitirmiştir.

## Connections
- [[MCMMATCH]] — parent application
- [[JOBxxxxx]] — related job
```

### Appl Page — `wiki/concepts/APPLCODE.md`

```markdown
---
title: "MCMMATCH — Mastercard Matching"
type: concept
tags: [appl, mscmatch]
sources: []
last_updated: YYYY-MM-DD
---

## Summary
What this application flow does.

## Jobs Under This Appl
- [[JOB04091]] — recurring KMU/queue issue
- [[JOBxxxxx]] — ...

## Common Errors
- **KMU Connection Hatasi:** recurring across multiple dates; see
  [[HsmServiceRestart]]
- **SoapException:** see [[ResubmitWorkflow]]

## Çözüm Adımları
1. **Kontrol:** <appl altındaki job'larda ortak izlenen kontrol adımı>
2. **Aksiyon:** <ortak çözümün sıralı adımları>
3. **Doğrulama:** <başarı teyidi>

Adımlar alt job sayfalarının Çözüm Adımları bölümlerinden ve kaynak nöbet
kayıtlarından derlenir (§6 yenilik kuralı: en son dönem öncelikli).

## Connections
- [[Mastercard]] — scheme
- [[ResubmitWorkflow]] — common resolution
```

## 4. Domain Kaynak Şablonu — Nöbet Logu

Kaynak bir production nöbet logu / nöbet arşivi ise jenerik Source Page
Format yerine bu şablon kullanılır:

```markdown
---
title: "Nöbet Logu — <Date Range>"
type: source
tags: [nobet, on-call]
date: YYYY-MM-DD
source_file: raw/...
---

## Dönem Özeti
2–4 sentence summary covering the shift period.

## Tekrar Eden Hatalar
- [[JOB04091]] (MCMMATCH) — recurring KMU connection error; resolved via
  HSM client reinstall on kwaklapp02
- [[JOB00684]] (CLRDWOUT) — 3M transaction threshold exceeded; see [[BkmClearingTxn]]

## Kritik Olaylar
- **<Date>:** description of critical incident

## Çözüm Adımları
- [[ResubmitWorkflow]] — most common resolution; retry after transient
  errors (DB lock, KMU connection, service restart)
- [[CompleteStatus]] — manual completion when retry won't help (missing
  files, known issues)

## Nöbetçi Listesi
- <Name> — <Date>

## Connections
- [[JOB04091]] — recurring MCOM Queue issue
- [[MSCINCOM]] — Mastercard incoming flow
- [[VEPPOUT]] — Visa EP outgoing flow
```

Diğer kaynak tipleri (yardım kitabı, sunucu listesi) jenerik Source Page
Format ile ingest edilir; JOB/appl çıkarımı (§2) her iki şablonda da yapılır.

## 5. Sorgu Ayrıştırma (Query Workflow öncesi)

| Pattern | Type | Example | Action |
|---|---|---|---|
| `JOB` + digits | Job ID | `JOB04091` | Job Lookup (§6) |
| All-caps 3–10 letter code | Appl code | `CLRLMT`, `MSCINCOM` | Appl Lookup (§6) |
| `<APPL> <number>` | Appl + step | `CLRLMT 4607` | Job Lookup via step → JOB ID |
| `<APPL>-<number>` | Appl + step | `MCMMATCH-4091` | Job Lookup via step |
| Free text | General query | "visa hataları" | Jenerik Query Workflow |

> Bir sorgu birden çok appl koduna eşleşıyorsa kullanıcıya sor. Adım numarası
> appl'siz geliyorsa hem `wiki/entities/JOB*.md` hem kaynak sayfalarında ara.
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

1. Grep ile tüm wiki sayfalarında job ID'yi ara
2. `wiki/entities/<JOBID>.md` varsa oku
3. Job ID'yi anan her kaynak sayfasını oku
4. Sentezle: job ne yapar (appl sayfasından), her kayıtlı hata + tarih,
   tekrar eden örüntüler, uygulanan çözümler, kim çözdü (logluysa)
5. **Çözüm Adımları** üret (aşağıdaki yenilik kuralına göre) ve cevaba ekle;
   adımların dayandığı sayfaların içeriği cevaba taşınır (cevap kalitesi
   kuralları)
6. Kaynak sayfaları cevabın sonundaki `## Kaynak Sayfalar` listesinde
   `[[PageName]]` ile topla — gövdeye link yazma
7. Kullanıcıya `wiki/syntheses/` altına kaydetmek isteyip istemediğini sor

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

1. `wiki/concepts/<APPLCODE>.md` varsa oku
2. Grep ile appl kodunu tüm wiki'de ara — hem tek başına (`CLRLMT`) hem
   önek biçimleri (`CLRLMT-4607`, `CLRLMT 4607`)
3. Appl'i referans veren tüm kaynak ve job entity sayfalarını oku
4. Sentezle: appl akışı ne yapar, altındaki tüm job'lar, ortak hata
   örüntüleri, tipik çözüm yaklaşımları, sıklık analizi
5. **Çözüm Adımları** üret: ortak çözümü Job Lookup'taki yenilik kuralına
   göre (en son dönem kayıtları öncelikli) derle; dayanak sayfaların
   içeriği cevaba taşınır (cevap kalitesi kuralları)
6. Kaynak sayfaları cevabın sonundaki `## Kaynak Sayfalar` listesinde
   `[[PageName]]` ile topla — gövdeye link yazma; syntheses kayıt sorusunu sor

## 7. Domain Lint Kontrolleri

Jenerik lint kontrollerine ek olarak:

- **Missing Job pages** — 3+ sayfada görünen ama sayfası olmayan JOB ID'ler
- **Missing Appl pages** — job entity sayfalarında **Appl code** alanı
  doldurulmuş ama `wiki/concepts/<APPLCODE>.md` olmayan kodlar
- **Appl-page drift** — appl concept sayfası altındaki job'ları listelemiyor
  veya yeni job hatalarını Common Errors'a eklememişse uyar

## 8. Domain Hard Rules

| ID | Rule | Rationale |
|---|---|---|
| HG-WA-03 | Job entity pages MUST use the exact JOB ID as the wikilink target | `[[JOB04091]]` must resolve to `entities/JOB04091.md`; never abbreviate or strip leading zeros |
| HG-WA-04 | Appl concept pages MUST use the exact appl code as the wikilink target | `[[CLRLMT]]` must resolve to `concepts/CLRLMT.md`; case-sensitive |
