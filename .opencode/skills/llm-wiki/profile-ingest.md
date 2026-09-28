# Domain Profile — Nöbet Wiki · Ingest Katmanı

Bu dosya domain katmanının ingest-time içeriğini taşır: iş/appl sayfa
şablonları (§3) ve kaynak şablonu (§4). Manifest (kimlik, tanımlayıcılar,
lint, hard rules) `profile.md`'dedir; § numaraları üç dosya boyunca
ortaktır. Sadece ingest sırasında okunur — query anında gerekmez.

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

Her adım kaynak nöbet kaydına `[[PageName]]` ile cite edilir; adımlar
profile-query.md §6'daki yenilik kuralına göre en son dönem kayıtlarından
derlenir. Eski kayıttaki bir adım son dönemde uygulanmıyorsa geçerliliğini
yitirmiştir.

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

## Jobs Under this Appl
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
kayıtlarından derlenir (profile-query.md §6 yenilik kuralı: en son dönem
öncelikli).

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
Format ile ingest edilir; JOB/appl çıkarımı (profile.md §2) her iki
şablonda da yapılır.
