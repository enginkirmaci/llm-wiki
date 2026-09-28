---
domain: nobet
description: "Takas Production nöbet loglari wiki'si — job/appl hata analizi, tekrar eden sorunlar ve cozumler"
languages: [tr, en]
---

# Domain Profile — Nöbet (Shift On-Call) Wiki

Bu dosya jenerik wiki motorunun (SKILL.md) bu domaine özelleşen
tanımlarının manifest'idir; motorun hook noktalarında buradaki ve kardeş
dosyalardaki tanımlar uygulanır. § numaraları üç dosya boyunca ortaktır:

| Dosya | Okuma zamanı | İçerik |
|---|---|---|
| `profile.md` (bu dosya) | Her zaman | §1 kimlik/tetikleyiciler, §2 tanımlayıcılar (makine-okur `identifiers:` bloğu), §7 domain lint, §8 hard rules |
| `profile-ingest.md` | Yalnız ingest | §3 job/appl sayfa şablonları, §4 kaynak şablonu |
| `profile-query.md` | Yalnız query | §5 sorgu ayrıştırma + cevap kalitesi kuralları, §6 Job/Appl Lookup |

Başka bir domain wiki'si kurmak için sadece bu üç dosyanın içeriği değişir
(SKILL.md ve tools/ sabit kalır).

## 1. Kimlik ve Tetikleyiciler

Bu wiki bankanın Takas (Clearing/Settlement) production nöbet loglarını
tutar. Tipik kullanıcı soruları:

- *"MSCINCOM job'larında hangi hatalar tekrar ediyor?"*
- *"JOB00684 neden hata aldı?"*
- *"CLRLMT 4607 hatası nedir?"*
- *"Visa hataları için hangi çözümler uygulandı?"*

Domain tetikleyicileri: kullanıcı bir JOB ID'si (`JOB` + 5 hane), bir appl
kodu (`CLRLMT`, `MSCINCOM`, `VEPPOUT`, `MCMMATCH`, ...) veya nokta-atışı
(`<appl> <adim>` biçiminde) bir hata sorduğunda profile-query.md'deki
§5-§6 kuralları jenerik Query Workflow'a göre önceliklidir.

**Çözüm adımları koşulu:** job/appl hata sorgularının sentezinde yalnız hata
listesi değil, **Çözüm Adımları** da üretilir (profile-ingest.md §3
şablonları, profile-query.md §6). Bu adımlar derlenirken öncelikli olarak
**en son dönem nöbet kayıtlarına** bakılır; yenilik kuralının ölçütü ve
kaynak sıralaması profile-query.md §6'da tanımlıdır.

Ingest sırasında kaynaklar çoğunlukla nöbet logu, yardım kitabı, sunucu
listesi ve nöbetçi görev listeleridir — profile-ingest.md §4'teki şablon
kullanılır.

## 2. Tanımlayıcı Çıkarma (Ingest adım 8'in domain uygulaması)

İki ayrı tanımlayıcı tipi vardır, ikisi de yakalanmalıdır:

- **JOB ID** — `JOB` + 5 hane, örn. `JOB04091`, `JOB00684`.
- **Appl code** — 3-10 haneli büyük harf kod, ör. `CLRLMT`, `MSCINCOM`,
  `VEPPOUT`, `MCMMATCH`, `CLRDWOUT`, `EOD`, `IMPCLRFL`, `BKMINCOM`,
  `CLRRECON`, `CLRFRAUD`, `VCRMATCH`, `VISEPPI`, `CLREVAMC`, `CLRKKPTM`,
  `DSCINCOM`, `BKM...`/`CLR...` ailesi. Loglarda hem tek başına
  (`CLRLMT`) hem öneki biçiminde (`CLRLMT-4607`, `CLRLMT 4607`) görünür.

Her JOB ID ve appl code için bir sayfa var olduğundan emin ol
(profile-ingest.md §3):

- Aynı JOB ID **2+ kaynakta** görünüyor **veya** tekrar eden hatası varsa →
  entity sayfası **zorunlu**.
- Her appl code için concept sayfası zorunlu (o appl altındaki job'ları ve
  hata örüntülerini toplar).

**Makine-okur tanımlayıcı desenleri** — `tools/search.py` identifier
fast-path'i yalnızca bu bloğu okur; tanımlayıcı tanımlarının tek yeri
burasıdır (araç kodunda domain tanımı yoktur). Domain değişirse sadece bu
blok güncellenir. Biçim: her `- pattern:` sorgudan exact-scan adayı çıkarır;
`join` varsa eşleşmenin capture group'larından (`{1}`, `{2}` = 1. ve 2.
group) literal tarama dizgileri türetilir; `exclude` tam eşleşen adayları
eler. Blok yoksa arama saf BM25'e düşer.

```yaml
identifiers:
  - pattern: '\bJOB\d{5}\b'
  - pattern: '\b([A-Z]{3,10})[- ](\d{3,5})\b'
    join: ['{1}-{2}', '{1} {2}']
  - pattern: '\b\d{3,5}\b'
    exclude: '(?:19|20)\d{2}'
  - pattern: '\b[A-Z]{3,10}\b'
    exclude: '^JOB$'
```

Tersine dönüş: `<appl> <adim>` (örn. `CLRLMT 4607`) → `python tools/search.py
"<appl> <adim>"` identifier fast-path'i birleşik `APPL-adim` taramasıyla JOB
ID'sini ve adım numarasını tek çağrıda, satır içerikleriyle bulur.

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
