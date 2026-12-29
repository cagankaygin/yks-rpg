## Parkinson'dan büyük sayaç ve yeni odak tasarımı (V3.112)

**Büyük sayaç** artık Parkinson · Zaman Bütçesi başlığında ve çalışan dersin
satırında da bulunur. Çalışmayı başlatınca etkinleşir; yanlış analizi,
telafi ve o çalışmanın molasında aynı büyük görünümü açar. Başka bir güne
bakarken o günün düğmesi etkinleşmez. Koç, çalışan sayacı salt okunur açabilir.

Büyük ekran; ince rakamlar, sıcak koyu tonlar ve kalan süreyi gösteren sade
bir ilerleme çizgisiyle yenilendi. Dokunarak küçültme ve ekranı açık tutma
korundu. Sayaç, süre kayıtları, XP ve veri yapısı değişmez.

## Büyük sayaç ve ekranı açık tutma (V3.111)

Kronometre çalışırken sayaca veya **⛶ Büyük sayaç** düğmesine dokun.
Büyük görünüm, süre bütçeli çalışmalarda kalan süreyi; yanlış analizinde,
telafide ve serbest oturumlarda geçen süreyi gösterir. Molalar kendi
kalan/aşım süreleriyle görünür. Ekrana dokunmak veya Escape yalnızca görünümü
küçültür; çalışmayı durdurmaz. Tam ekran API’si olmayan cihazlarda tarayıcı
alanını kaplayan görünüm kullanılır.

Destekleyen HTTPS tarayıcılarında aktif çalışma/mola sırasında Screen Wake
Lock ile otomatik ekran uykusu önlenir. Durumu hem küçük hem büyük görünümde
görebilirsin; istek reddedilirse yeniden deneme düğmesi çıkar. Uygulama arka
plana alınıp geri gelince kilit yeniden istenir. Cihazın güç düğmesiyle ekranı
kapatması engellenemez; tarayıcı/enerji tasarrufu kilidi bırakabilir. Destek
yoksa durum açıkça belirtilir. Koç yalnızca büyük görünümü kendi isteğiyle
açtığında ekranı açık tutma istenir.

Görünüm ve ekran kilidi geçicidir; state, localStorage anahtarı, XP, Rank,
plan ve mevcut kronometre kayıt biçimi değişmez. Yenileme sonrası mevcut
kronometre sürer; büyük görünüm kullanıcı dokunuşuyla tekrar açılır.

```bash
python tests/test_focus_timer.py --supabase-js /path/to/supabase-browser.js
```

## Telafide kalan soru sayısı (V3.110)

Telafi satırındaki **Kalan soru** alanına sayıyı yazıp **Kaydet**'e bas.
Örneğin otomatik “2 test kaldı” bilgisi yerine “17 soru kaldı” gösterilir.
Soru adedini çözdükçe kendin güncelle; boş bırakıp kaydetmek asıl test/sayfa
birimine döner. Sıfır girilebilir, ancak görevi Bitir/Tamamla ile kapatırsın.
Bu bilgi asıl hedefi, kitap ilerlemesini, tamamlanmayı veya XP'yi değiştirmez.

Dünden kalan telafinin sayısı bugünkü referans üzerinden aynı asıl kayıtla
saklanır. Yenileme, JSON, mevcut Coach Sync ve plan yedekleri ile taşınır;
koç salt okunur, gelecek gün düzenlemesi kilitlidir. Görev silinirse soru
notu arşivde/yedekte korunur. Yeni programa kopyalarken bu kalan iş notu
kopyalanmaz. Sayaç duraklatılmaz, yeniden başlatılmaz veya süre eklenmez.

Veri: `studyTimer.parkRemainingQuestions[asılGün][asılKronometreAnahtarı]`.
Eski kayıtlar `{}` varsayılanıyla açılır; yeni tablo veya localStorage
anahtarı yoktur. Pazartesi analiz muafiyeti ve mevcut bakiye sıfırlama
sürümü korunur. Test: `tests/test_makeup_questions.py`.

## Önceki günlerden telafi (V3.107)

Bugünkü Parkinson → Telafi Havuzu altında **Önceki günlerden kalanlar**
görünür. Önceki bir günün süre bütçesini doldurup bitiremediğin görevleri
**Telafiye başla** ile bugün çalışabilirsin. Bugün boş planın olsa da havuz
kullanılabilir. Tamamlanan görev sonraki gün listeden çıkar; bitmeyenler kalır.

Görev bugüne kopyalanmaz. Kronometre, mola ve yanlış analizi bugünün süresine;
tamamlama ve XP asıl göreve yazılır. Normal görev için Asıl görevi tamamla,
sayfa/test için mevcut +1 / Bitir / −1 kontrollerini kullan. Asıl kaynak ve
hedef miktarı korunur; tamamlanmış eski çalışmaya yeniden XP verilmez.
Aktarılan ve günlere bölünmüş görevlerde de asıl hedef takip edilir. Önceki
analiz hedefleri mevcut soru telafisi ve son tarih kurallarını kullanır.

Dağıtılmış eski pay bugün çözülürse `sourceSchedules[key].makeupDays` eski
kota gününü gerçek çalışma gününe bağlar. `sourcePlans[key].days` ve kitap
ilerlemesi gerçek günü tutar; bugünün ayrıca planlanmış payı çift sayılmaz.
Yeniden dağıtımda bu ilerleme baselineda ve geçmiş kota kaydında korunur.
`makeup:<asıl gün>|<asıl kronometre anahtarı>` süre referansı yeni plan slotu
oluşturmaz. Mevcut JSON/localStorage/Coach Sync veriyi taşır; yeni tablo veya
saklama anahtarı yoktur. Koç salt okunur, gelecek gün kilitlidir.

Test: `tests/test_parkinson_carry.py`.

## Serbest Telafi Havuzu (V3.106)

Telafi Havuzu'ndaki **Telafiye başla** düğmesi ana program bitmeden de
kullanılabilir. Ana derslerle telafi arasında istediğin sırada çalışabilirsin.
Aynı anda tek kronometre çalışır; mola, yanlış analizi, süre kayıtları ve XP
kuralları korunur. Gelecek gün ve koç salt okunur kısıtları devam eder.

## Parkinson: yanlış analizi ek süresi (V3.105)

Parkinson satırında **Başlat'ın solundaki Yanlış analizi** kutucuğunu işaretle.
Aktif çözüm/telafi oturumu aynı kronometrede kaydedilir ve o derse ait analiz
süresi başlar. Kutuyu kaldırmak veya kronometrede Durdur'a basmak analizi
kaydeder. Tamamlanmış derslerde de kullanılabilir; kalan ana derslerin veya
Telafi Havuzu'nun açılmasını beklemez. Diğer bir dersin açık kronometresi
varken yeni analiz başlatılmaz. Erken, zamanında ve geç bitirme desteklenir.

Çözüm ve analiz ayrı oturumlardır; ders/gün/hafta toplamları ikisini bir kez
toplar. Örneğin 20 dk çözüm + 7 dk analiz = 27 dk net çalışma. Analiz çözüm
bütçesini tüketmez, süre dolunca otomatik kesilmez ve görev/XP/Rank/analiz
sorusu kotası vermez. Tamamlanma mevcut görev kartlarından yapılır. Molalar
her zamanki gibi net süreye katılmaz. Geçmiş süreler yeniden sınıflandırılmaz.

Yeni analiz oturumu `studyTimer.sessions[].parkMode: "analysis"`, aktif
kronometre aynı `running.parkMode` değeriyle taşınır. Eski kayıtlara alan
zorunluluğu yoktur. Mevcut localStorage/JSON/owner-coach state senkronizasyonu,
oturum düzenleme/silme ve sayfa yenilemede geri yükleme korunur. Koç ve
gelecek tarih kontrolleri salt okunurdur. Yeni tablo/saklama anahtarı yoktur.

Test: `tests/test_parkinson_analysis.py`.

## Günlük program kopyalama (V3.104)

Plan'da kaynak günün **📋 Kopyala**, hedef günün **📥 Yapıştır** düğmesini
kullan. Aynı uygulama oturumu içinde farklı haftalara da yapıştırabilirsin.
Dolu hedefte mevcut plana ekleme veya ana planın yerine koyma seçilebilir.
Önizleme dersleri, hedefleri, notları ve yeni görevlerin XP paylarını gösterir.

Ders/kaynak tanımı, hedef adetleri, kaydedilmiş veya düzenlenmekte olan plan
notları ve varsa atanmış Parkinson süre hedefleri kopyalanır. Tamamlanma,
kazanılmış XP, kronometre oturumları, aktarım ve kurtarma kayıtları kopyalanmaz.
Kaynak kitapların kalan kapasitesi topluca kontrol edilir. Üzerine yazmadan
önce onay ve haftalık yedek alınır; yapılmış çalışmalar arşive, süreler ve
kitap ilerlemesi yerinde korunur. Yeni görev kimlikleri eski süreleri devralmaz.
Başlanmış derslerin XP payları sabit kalır; tekrar yapıştırmayla ek XP üretilmez.
Başka günlerden gelen çalışmalar ve Ek Çalışma kayıtları yerinde kalır.

Yapıştırılan plan mevcut JSON/localStorage/Coach Sync içinde taşınır; yeni
tablo veya saklama anahtarı yoktur. Koç modunda kopyala/yapıştır salt okunur
kurallarıyla engellenir. Test: `tests/test_plan_copy.py`.

## Sade kurtarma planı (V3.102)

Günlük → Kurtarma merkezi → **Kurtarma planı hazırla**: çalışmaları seç,
başlangıç/bitiş tarihini belirle ve günlük dağılımı onayla. Panelde süre
tahmini, tempo, güvenli kapasite, dakika veya günlük ders sınırı yoktur.
Normal görev tek parça kalır; sayfa/testler tam adetlerle dağılır. Yoğun gün
payı 3, Pazartesi 2, Çarşamba/Perşembe 1'dir. Mevcut görevler dikkate alınır;
biletli veya kullanıcı tarafından kapatılmış günler atlanır. Bağlantılı
çalışmaların sırası korunur; uygun günü olmayanlar bekleyenlerde kalır.

Eski dağıtımlar otomatik değiştirilmez. Kaynak hedefi, XP bütçesi, ilerleme,
geçmiş günlük kotalar, kayıtlı süreler ve plan notları korunur. Başlamadan
önce son dağıtım aynı gün geri alınabilir. Mevcut kronometre, JSON yedekleme,
owner/coach bulut bağlantısı ve salt okunur koç görünümü korunmuştur.

Testler: `tests/test_sustainable_recovery.py`, `tests/test_recovery_distribution.py`
ve `tests/test_recovery_ui.py` (`--supabase-js /path/to/supabase-browser.js`).

## Zorunlu analiz: sonuçtan bağımsız sayım (V3.100)

“Çözebildim”, “Kısmen çözebildim” ve “Çözemedim” kayıtlarının tamamı günlük
zorunlu analiz hedefine sayılır. Hocaya gönderme şartı yoktur. Aynı soru aynı
günlük hedefte yalnız bir kez sayılır; sonradan yeniden denemek/çözmek ikinci
XP vermez. Kota, soru başına hedef ağırlığı ve hedefin XP ödülü değişmez.
Öğrenilme, başarılı çözüm istatistikleri ve tekrar tarihleri mevcut sonuç
kurallarını kullanmaya devam eder; analiz sayılması “öğrenildi” anlamına gelmez.

Bugün daha önce kaydedilmiş eksik analizler soru deneme geçmişinden tamamlanır.
Eski günlerin kota/Rank kayıtları otomatik değiştirilmez. Geçmiş hedef telafisine
aynı gerçek günde yazılmış soru bugünün hedefine ikinci kez yazılmaz. TYT/AYT
fazı, kapsam dışı sorular ve bilet muafiyeti korunur. Başarı/kısmi/başarısız ve
eski hocaya gönderme sonuçları JSON/localStorage/cloud kayıtlarında saklanır.
Koç görünümünde geri doldurma veya kayıt değişikliği yapılmaz. Storage key ve
Supabase schema/RPC'leri değişmez.

Test: `python tests/test_analysis_effort.py --supabase-js /path/to/supabase-browser.js`

## Plan sahibi kontrolü (V3.99)

Plan’daki Düzenle/Kaldır ve gün/hafta silme işlemleri tamamlanmış, aktarılmış,
planlanmış miktarı bölünmüş ve geçmiş gün derslerinde de kullanılabilir. Koç
modu salt okunurdur. Her yapısal değişiklikten önce onay ve haftalık yedek vardır.
Geçmiş günlerdeki açık plan tercihleri legacyPlanOverrides içinde saklanır; eski
planlar yalnız sahibi işlem yaptığında değişir.
Silinen görevin kazanılmış XP’si ve önceki hedef/not/dağıtım kaydı planHistory
arşivinde kalır; kaynak çözüm geçmişi ve süreler yerinde korunur. Aktif Rank
ve streak kalan plana göre hesaplanır; alınmış ödüller tekrar verilmez.
Hedef değişikliğinde önceki ilerleme arşivlenir ve tekrar XP kazanımı önlenir.
Arşiv Plan’dan görüntülenebilir; JSON, localStorage ve cloud sync ile taşınır.
Normal / Sayfa / Test arayüzü ve önceden tamamlanmış bölüm bilgileri korunmuştur.

Test: python tests/test_plan_owner_control.py --supabase-js /path/to/supabase-browser.js

# YKS RPG

Single-file study tracker in `index.html`. Serve it from the repository root:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

## Tasks and dated XP

Paragraph and Problem are never automatically added to the modern plan. They can
be planned explicitly (and then count toward Rank) or checked as Extra sessions
(with no Rank weight). The planner offers grouped General, Daily Study and Branch
Exam tasks with XP shown for the selected date. Exact duplicates are prevented;
normal Mathematics/Turkish study and their branch exams can coexist.

Historical IDs keep their meaning: `mat` is the Mathematics branch exam, `tr` is
the Turkish branch exam, and `tyt` is the old general TYT analysis. New tasks use
`mathStudy`, `turkishStudy`, `generalExam` and `generalExamAnalysis`.

`xpFor(date, taskKey)` applies the final economy from **17 October 2026**:

| Task | XP |
| --- | ---: |
| Paragraph | 60 |
| Problem / Mathematics study | 100 |
| Geometry | 125 |
| Physics | 115 |
| Chemistry | 100 |
| Biology | 90 |
| Turkish study | 85 |
| Grammar | 75 |
| TYT Geography / History | 65 |
| Mathematics branch exam | 120 |
| Turkish branch exam | 90 |
| General exam | 220 |
| General exam analysis | 160 |

The original base XP table remains intact for earlier dates. Original plans,
checks, swaps, balances, skills and histories are read without data migration.
Former mandatory Paragraph/Problem checks retain their study XP; when explicitly
planned they are counted once. Shop prices and existing bonuses are unchanged.

Plan and Swap use separate task pools. Swaps support normal/branch subject tasks
and retain the original slot's dated Rank weight while paying the incoming task's
dated XP. Paragraph, Problem and general exams are outside the Swap pool.

Extra sessions include all 15 planner choices, remain independent of main task
completion and display beside completed tasks with the EK badge. Mathematics and
Turkish Skills/Radar aggregate normal and branch work; general exams contribute
general XP, Boss and study statistics without awarding a subject Skill XP.

## Plan lesson notes

Students can add an optional note when adding a lesson in **Plan**, or edit/delete
notes below existing lessons. The daily task shows the same note, including after
completion. Swap labels identify the original planned lesson. All 15 planned
task kinds support notes, including Paragraph, Problem and general exams. Past
Extra sessions also reuse the note editor and store notes under `extra:<taskKey>`.

Notes are stored as `state.planNotes[date][taskKey]` in the existing
`yks-xp-final-v1` localStorage record and student state JSON. Old saves default to
`planNotes: {}`. JSON export/import and the existing owner/coach state RPCs carry
notes without any Supabase migration, new table, column or RPC. Coach mode is
fully read-only. No separate coach-note API or write permission is used.

Removing a lesson also removes its note after confirmation. Clearing a day/week
preserves Extra-session notes. Notes can be edited independently of completion.

## Editing historical days

Choose a past date in **Günlük**, then use **Seçili günün planını düzenle** to open
that week in the existing planner. Add lessons, reorder/remove slots, and edit
notes there; completion and Extra checkboxes stay on the selected daily screen.
Only the selected day's plan/checks are changed. Today's and future plans retain
their existing completion/Swap/ticket/shield locks. Coach mode can navigate past
plans and view records but cannot edit them.

Legacy days retain their defaults, task IDs, XP and count-based Rank until
explicitly edited. A saved empty plan stays empty rather than restoring default
tasks. No existing checks or time records are migrated on load. Deletion and
day/week clearing require confirmation; removing a swapped slot clears its
completion key and Swap for that day without affecting other slots.

Recorded sessions can be edited from **Seçili günün oturumlarını göster**;
**Süre ekle** records missing main/Extra study time using the same session store.
Editing preserves the session ID and original timestamps. Manual entries carry
an optional `manual: true` marker and are shown as manual records rather than
measured clock times. All sessions remain even when their lesson is removed.
Time changes update daily/weekly totals without changing XP or a running timer.

XP, Rank, streak, Comeback and perfect-week bonuses continue to be derived from
current checks and plans. Previously claimed chests/achievements, purchases and
ticket/shield records are retained; an edit never resets their claim guards.
Local saves, JSON backups and existing Coach Sync transport these records.

Run the backdated-edit regression suite with Python Playwright and Chromium:

```sh
python tests/test_past_plan_editing.py
```

The optional `--supabase-js` argument uses a local TLS-verified browser library.
The suite uses isolated fixtures, mocked cloud RPCs and a 360px viewport.

## Lock-In, breaks and question difficulty (V3.34)

Lock-In has its own tab. Bilim, University and Home share the common rules; the
daily screen shows a small indicator for today's active mode. Existing dated
Lock-In records are retained. The owner can assign daily plan slot IDs to any
number of periods, choose where the 60-minute meal break belongs, and remove a
period after confirmation. The planner itself is never rewritten. Period
completion is derived from the existing daily checkboxes, including Swap and
duplicate lesson slots.

The shared timer supports 5-minute short, 25-minute period and 60-minute meal
breaks, including standalone breaks between finished sessions. Breaks remain
active after the target duration and show silent overrun time until ended.
`studyTimer.breakRunning` and `studyTimer.breaks` retain their own IDs, dates,
types, planned durations, timestamps, elapsed time and overruns. Net work remains
in the existing session records and excludes all paused time. Reload, backups
and Coach Sync preserve both stores; legacy untyped pauses still resume safely.
Neither working nor taking a break changes task completion or grants XP.

Closing Lock-In opens a self-assessment. Four common rules award 10, 10, 15 and
20 XP, at most once per rule/day across all environments and restarts (55 XP).
Home additionally offers “Günlük ders programım tamamlanmadan televizyon
izlemedim.” for 10 XP once per day, bringing the available daily total to 65 XP.
This `tv` rule is absent from Bilim/University checklists and rewards; both the
live ledger and import normalization reject TV claims from those environments.
Old evaluations without a TV field remain unchanged. Each active
Lock-In session has a unique evaluation ID. Repeated submissions or duplicate
imported IDs cannot multiply a reward or penalty. Confirming that the student
abandoned the plan to socialize deducts 1500 XP from the balance. That evaluation
cannot also award the social rule's 20 XP. Emergencies, health issues and forced
schedule changes are explicitly excluded; an unchecked exit has no penalty.

Evaluations live in `lockIn.days[date].evaluations`; periods and the chosen meal
position also stay on that day's record. The daily ledger deduplicates rule
rewards and evaluation IDs. Existing task XP, Rank, skills, Boss, quests,
purchase records and chest claims are unchanged. Lock-In rewards enter earned
XP, penalties enter spent XP, and weekly/long-term XP summaries include the net
change. The Lock-In tab and Statistics show the transaction reason and amount.

Question difficulty is optional metadata: `medium`, `hard` or `brutal`. Normal,
quick, mock-exam and mathematics-analysis entry forms offer the same choices.
Old questions stay unassigned until edited. Cards show a small difficulty badge
and an owner-only selector; a read-only difficulty filter narrows visible ready,
due and source question lists. Difficulty never changes review scheduling,
mastery, XP or the existing due/overdue colors. All new writes are guarded in
coach mode. No new storage key, Supabase table, schema or RPC is introduced.

Run the focused suite with Python Playwright and Chromium:

```sh
python tests/test_lockin_protocol.py
python tests/test_home_tv_rule.py
```

Use `--supabase-js /path/to/supabase-browser.js` to use a local TLS-verified
library. Tests use synthetic records, mocked RPCs, deterministic time and a
360px viewport; no live student data is accessed.

## All-course study timer (V3.33)

The existing timer picker includes the selected day's plan plus **TYT subjects**,
**AYT subjects**, **branch exams**, **general exams** and **analysis tasks**.
Choices reuse the planner/Extra task definitions and question-vault subject list;
an empty daily plan does not limit which subject can be timed. Duplicate and
swapped main-plan slots remain separately selectable.

The shared **Derslere göre süreler** summary shows each subject's selected-day
and weekly net time, including saved sessions and an active timer. It uses saved
lesson labels to retain the actual subject after a plan/Swap changes. Original
session IDs, timestamps and task keys are preserved; there is no data migration.
Existing Extra choices keep `extra:<taskKey>` keys, while vault-only subjects
use their existing subject IDs, such as `aytPhysics`.

Starting, pausing or finishing a timer never adds a planned lesson, checks a task
or grants XP. Completion, Rank, skills, Boss and rewards still follow their
existing rules. The same expanded catalog is available in the existing manual
session editor. Coach mode can view time summaries but cannot change records.

Run the focused browser tests with Python Playwright and Chromium:

```sh
python tests/test_timer_catalog.py
```

Use `--supabase-js /path/to/supabase-browser.js` for a local TLS-verified library.
Tests cover old records, reload, JSON backup, mocked cloud sync, mobile layout
and the absence of plan/completion/XP side effects.

## Extra-work timers

Every Extra-work row uses the existing study timer. Start, pause/resume and finish
are available beside the task, including completed Extras. The same choices also
appear in the main timer picker, even when there is no daily main plan.

There is one shared `studyTimer.running` record. Saved sessions retain the same
`day`, `taskKey`, `label`, `seconds`, `startedAt` and `endedAt` fields; Extra task
keys use the existing `extra:<taskKey>` namespace. Per-task totals, daily totals
and weekly totals sum those sessions, excluding paused time. Reload, JSON backup
and the existing Coach Sync state JSON carry them without a new storage key,
state schema or database change. Coach mode remains read-only.

Finishing a timer saves time only. XP still comes from the existing completion
checkbox once per Extra; timing the same completed Extra again does not grant
more XP. Checking a matching task can finish its timer after confirmation;
checking another task leaves the current timer running. Timer buttons are
outside checkbox labels to prevent accidental completion on mobile.

Run the focused timer tests with Python Playwright and Chromium:

```sh
python tests/test_extra_study_timer.py
```

Use `--supabase-js /path/to/supabase-browser.js` for a local TLS-verified library.
The tests use deterministic time, temporary browser contexts, 360px viewports and
mock cloud RPCs. They never read or write live student data.

## Rename question-vault sources

The pencil button beside a source in the source map opens the name editor. Saving changes only that book's `name`; its ID, subject, progress
and linked question records remain intact. All question references, active
review sessions, filters, quick-add options and teacher-question views resolve
the new name through the existing book ID. Local saves, JSON backups and the
existing Coach Sync state JSON carry the change without new fields or tables.
Coach mode can see renamed sources but has no edit controls or write access.

Both source creation and renaming reject duplicate names across subjects after
Turkish case folding, Unicode normalization and whitespace cleanup. Names must
contain 1–160 characters. Existing duplicate sources are retained on load;
no books or questions are automatically merged or deleted.

Run the focused browser tests with Python Playwright and Chromium:

```sh
python tests/test_vault_book_rename.py
```

The optional `--supabase-js` argument accepts a local TLS-verified browser
library. Tests use synthetic records, mocked cloud RPCs and 360px viewports.

## Önceden tamamlanmış bölüm ve sıfır çözüm hedefi (V3.97)

Bölüm planında çözüm hedefi artık 0 olabilir. **Konu bitti** seçildiğinde konu
adımı oluşturulmaz; çözüm hedefi pozitifse sadece test/sayfa görevi eklenir.
Konu bitti ve çözüm hedefi 0 ise bölüm önceden tamamlanmış sayılır: özgün bölüm
numarası panelde görünür, fakat yeni görev, XP, tarih, kaynak rezervasyonu veya
ilerleme kaydı oluşturulmaz. 0 çözüm hedefiyle konu tamamlanmamışsa yalnız konu
görevi eklenir. Kalan adımlar ilk seçilen günden başlar ve sıralı bağımlılıklarını
korur. Tamamlanan eski işlemler için XP tekrar hesaplanmaz; mevcut veriler
otomatik dönüştürülmez. Tüm bölümler önceden tamamlanmışsa yeni plan gerekmez.

Metadata: `study.priorSections` önceki tamamlanmış bölüm numaralarını,
`study.topicDone` test-only adımda önceki konu tamamlanmasını taşır.
Mevcut görev dönüştürülürse ilk kalan adım aynı kimliği, XP payını ve notu
kullanır; başlanmamış dönüşüm kaldırıldığında asıl görev korunur.

## İsteğe bağlı çalışma türleri (V3.96)

Plan'da hem **Kaynak çalışması** hem **Serbest çalışma** üç bağımsız tür sunar:

- **Normal:** tek tamamlanma işareti. Kaynaklı görev kitapla ilişkili kalır ancak
  kitap adedi veya kaynak ödülleri değişmez.
- **Sayfa / adet:** sayfa, test veya soru hedefi (kaynak bölüm biriminde ise
  bağımsız bölüm adedi de seçilebilir). Kaynaksız hedeflerin kendi ilerlemesi
  vardır; kaynaklı hedef, sadece kayıtlı takip birimi ile eşleştiğinde ve toplamı
  tanımlandığında kitabın ilerlemesini artırır. Aksi halde yalnız görev ilerler.
- **Bölüm / test:** isteğe bağlı zincir; her bölüm tamamlandıktan sonra çözüm
  hedefi açılır. Sayfa tabanlı kaynak kullanılabilir, ikinci kitap zorunlu
  değildir. Bölüm birimiyle tanımlanmış kaynaklarda bölüm, uygun birimle
  tanımlanmış test kaynaklarında çözüm ilerlemesi kaydedilir. Diğer adımlar
  kitabın geçmişine dokunmadan görev düzeyinde izlenir.

Plan'daki bölüm başlıkları açılıp kapanır; oluşturma penceresi tek bir açıklayıcı
satır içi hata gösterir. Başka görevlerin tamamlanması veya aktarılması yeni
bölüm/adet görevlerinin eklenmesini engellemez. Aynı dersin XP payları işlem
görmüşse eski paylar aynen saklanır; yeni adımlar 0 XP ile eklenmeden önce bu
durum açıkça onaylanır. Bilet/koruyucu günleri ve var olan çalışılmış görevler
korunur. Eski planlar, kitap kayıtları, JSON/Cloud Sync ve kronometre kayıtları
otomatik dönüştürülmez. Takipsiz kaynak ilişkisi mevcut plan kaydında
`untracked:true`, tek işaretli görev ise `unit:"task"` olarak kaydedilir.

```sh
python tests/test_flexible_study_modes.py --supabase-js /path/to/supabase-browser.js
```

## Kaynaksız serbest bölüm / test planı (V3.95)

Kitap kaydı oluşturmadan aynı bölüm/test akışı kullanılabilir:

- **Plan → Serbest çalışma alanı → Bölüm → test olarak ekle:** Dersi ve
  notunu seç; konu, bölüm sayısı ve her bölümün test hedefini gir.
- **Mevcut ders satırı → Bölüm / test:** Başlanmamış serbest dersi ilk bölüm
  olarak kullanır. Orijinal görev kimliği, plan notu ve kronometre kayıtları
  korunur. Diğer günlerin mevcut dersleri silinmez.
- **Üst panel → Kaynaksız bölüm → test:** Kaynak gerekmeden yeni konu planı
  oluşturur. Test hedefi `test sayısı` veya `sayfa` olabilir; konu sayfaları
  isteğe bağlıdır. Birim değişince girilen hedefler kaybolmaz.

Bölüm tamamlanmadan testi, test tamamlanmadan sonraki bölümü kaydedemezsin.
Kısmen bile test çözülmüşse önceki bölümün tamamlanması geri alınamaz.
Günlükte adet ilerlemesi ve kısmi XP, mevcut görev/kronometre altyapısını
kullanır. Kaynaksız çalışma kitap rezervasyonu, kitap ilerlemesi veya kaynak
milestone ödülü oluşturmaz. Dersin günlük XP toplamı korunur; mevcut görev
bölünürken yalnız o görevin XP payı bölüm/test arasında paylaşılır. Aynı dersin
diğer başlanmış görevlerinin XP payları ve kazanılmış XP'si değişmez.

Kalan adımlar Kurtarma’dan mevcut 3:2:1 haftalık yoğunluk oranıyla dağıtılır;
ön koşullar, günlük paylar ve geçmiş kotalar korunur. Tamamlanmış veya
bağlantılı mevcut görevler dönüştürülmez. Başlanmamış dönüşüm topluca
kaldırılırsa orijinal serbest görev ve notu geri kalır; geçmiş dağıtım kotaları
olan plan silinmez. Her yapısal işlemden önce haftalık yedek alınır.

Yeni kayıtlar mevcut `sourcePlans` içinde isteğe bağlı `free: true` bayrağı ve
boş `bookId` ile taşınır; sahte kitap oluşturulmaz. `study.reused` ilk bölümün
mevcut görevden dönüştürüldüğünü belirtir. Eski kaynak kayıtları ve geçmiş
veri dönüştürülmez. LocalStorage anahtarı ve Supabase schema/RPC'leri değişmez.
Tam JSON, haftalık yedek ve mevcut state sync hedef/ilerleme/bağımlılıkları
korur; koç hepsini görür fakat değiştiremez.

```sh
python tests/test_free_study.py --supabase-js /path/to/supabase-browser.js
```

Sentetik veriler ve mocked cloud ile kitap olmadan oluşturma, serbest görev
dönüşümü, XP payları, bağımlılıklar, geri alma, haftalık dağıtım, kronometre,
JSON/reload, koç modu ve 360px/masaüstü görünümü test edilir.

## Mevcut göreve kaynak / bölüm bağlama (V3.94)

Plan’da ders satırındaki **📚 Kaynak / bölüm bağla** düğmesiyle aynı dersten
kaynağı seç ve bölüm/sayfa hedefini gir. `Bölüm` birimli kaynak seçildiğinde
alan açıkça **Bölüm sayısı** olarak görünür. **＋ Bölüm kaynağı tanımla**
kısayolu ders ve birimi hazır seçer; kaynak kaydedilince aynı bağlama ekranına
geri döner. Mevcut kitapların birimi veya ilerlemesi otomatik değiştirilmez.
Günün ayrı kaynak görevi ekleme alanında da hedef birimi açıkça gösterilir.

Bağlama yeni plan satırı oluşturmaz; aynı `day|slot` kaydını kullanır. Hem bu
görevin hem aynı dersin diğer görevlerinin mevcut XP payları sabitlenir.
Plan notları, tamamlanmış çalışma, kaynak ilerlemesi, süreler ve ödüller
korunur; işlemden önce haftalık yedek alınır. Başlanmamış bağımsız kaynak
hedefi **Kaynağı ayır** ile görev silinmeden geri alınabilir. Başlanmış,
tamamlanmış, swap/aktarım/dağıtım veya bölüm-test bağlantısı olan görevler
korunur. Geçmişteki modern, tamamlanmamış görev de bağlanabilir; kalan hedef
Kurtarma’dan günlere dağıtılır. 14 Ekim 2026 öncesi kayıtlar değiştirilmez.

Bu tek göreve kaynak hedefi bağlar. Bağlantılı konu/test sırası oluşturmak
istersen mevcut **Bölüm → test planı** akışını kullan. LocalStorage anahtarı,
state şeması ve Supabase RPC'leri değişmez; mevcut JSON/state sync kullanılır.
Koç bağlanan kaynak/hedefi görür, değiştiremez.

```sh
python tests/test_source_binding.py --supabase-js /path/to/supabase-browser.js
```

Testler sentetik verilerle gerçek bağlama/ayırma UI'sını, bölüm kaynağı
oluşturma kısayolunu, karma XP paylarını, ilerleme ve geçmiş korumasını,
JSON/reload, mocked cloud/koç modunu ve mobil/masaüstü görünümü doğrular.

## Bölüm / sayfa kurtarma merkezi (V3.93)

Plan → **Bölüm ve sayfa planı** iki çalışma türünü destekler:

- **Bölüm → test:** Konu anlatımı kaynağını `Bölüm`, aynı dersteki soru
  bankasını `Sayfa` biriminde tanımla. Örneğin Fonksiyonlar için 6 bölüm,
  her bölüm için en az 1 test sayfası ve isteğe bağlı konu sayfa aralığı gir.
  Başlangıçtan itibaren günde bir bölüm ve testi yerleşir; biletli günler atlanır.
  Bölüm bitmeden testi, test bitmeden sonraki bölümü kaydedemezsin. Testte
  ilerleme varken önceki bölüm geri alınamaz. Başlanmamış konular üst panelden
  topluca silinebilir; bağımlılıkları kıran tekil silmeler engellenir.
- **Bağımsız sayfa:** Mevcut kaynak ekleme akışını kullanır, bölüm şartı yoktur.
  Plan notuna sayfa aralığı eklenebilir. Eski sayfa görevleri de bu grupta görünür.

Günlük → **Kurtarma merkezi** bağlantılı konuları, bağımsız sayfaları,
önceki aktarım/zincirleri ve hocaya bırakılanları ayrı gösterir. **Kalan yükü
dağıt** ile tarih aralığını seç, gün gün yükü incele ve onayla. Varsayılan aralık
önümüzdeki 6 gündür; en fazla 60 gün seçilebilir. Haftalık ritim:

| Gün | Yük payı |
| --- | --- |
| Salı, Cuma, Cumartesi, Pazar | Yoğun · 3 |
| Pazartesi | Orta · 2 |
| Çarşamba, Perşembe | Hafif · 1 |

Bu paylar çalışma miktarını dağıtır; XP çarpanı değildir. Bağımsız sayfalar
orantılı tam adetlere ayrılır; az sayfada yoğun günler önceliklidir. Örneğin
Salı–Pazar aralığında 4 sayfa **1+0+0+1+1+1** olur. Pazartesi–Pazar aralığında
16 sayfa **2+3+1+1+3+3+3** olur. Eşit öncelikte erken tarih seçilir.
Bağlantılı konularda bölüm/test çifti bölünmez; yoğun günlere daha fazla
ardışık çift yerleşebilir. Bölüm sırası, asıl görev tarihi ve biletli günler
korunur. Tam sayıya yuvarlama ve ön koşullar nedeniyle küçük yüklerde oran
yaklaşık olur. Önizleme her günün yoğunluğunu, payını ve mevcut yükünü gösterir.
Sığmazsa aralık uzatılır; biletli günler atlanır. Kayıtlı dağıtımlar ve geçmiş
sonuçlar kendiliğinden değişmez; yeni ritim yalnızca onaylanan yeni/yeniden
dağıtımda uygulanır. Yeni miktar dağıtımı eski perşembe zincir sınırına bağlı değildir.

Günlükte **Bugüne dağıtılan çalışmalar** üzerinden yalnız o günün payı
kaydedilir. Toplam kaynak hedefi, tamamlanan miktarlar, kitap rezervasyonu,
notlar ve kronometre kayıtları korunur. Kronometrede bu paylar aynı altyapıyı
kullanır; süre tutmak XP veya tamamlanma üretmez.

Dağıtım asıl `sourcePlans[day|slot]` kaydını kopyalamaz. `sourceXPBudgets`
ile asıl XP payı sabitlenir, kazanılan XP mevcut sistemdeki gibi kaynak güne
yazılır; ikinci XP verilmez. Hedef günün Rank/plan uyumuna yalnız o günün
payının XP ağırlığı girer. Kaynak günün eski Rank kuralı korunur: asıl görev
bitene kadar eksik kalır. Yeniden dağıtım yalnız kalan miktarı taşır; geçmiş
payların kotası/sonucu (yapılmamış paylar dahil) sabit geçmiş kaydı olarak kalır.
Bugünün payına başlanmışsa kalan dağıtım yarından başlatılmalıdır.

Eski kayıtlar otomatik dönüştürülmez. Yeni `sourceSchedules` haritası `{}`
varsayılır; bölüm bilgileri isteğe bağlı `sourcePlans[*].study` metadatasıdır.
LocalStorage anahtarı, Supabase RPC'leri ve schema değişmez. Tam JSON
export/import ve mevcut state sync yeni alanları taşır. Haftalık güvenli
kayıtlar da dağıtım metadatasını içerir; kısmi haftalık geri yükleme bağlantılı
konuları ve çalışılmış günleri korur. Tam geri yükleme için tam JSON yedeği
kullanılır. Koç tüm paneli görebilir, veri değiştiremez.

```sh
python tests/test_recovery_distribution.py --supabase-js /path/to/supabase-browser.js
python tests/test_recovery_ui.py --supabase-js /path/to/supabase-browser.js
```

Testler sentetik kayıtlar ve mocked cloud RPC'leri kullanır; gerçek öğrenci
kayıtlarına dokunmaz. Dağıtım/yeniden dağıtım, gün kotası, bağımlılık ve geri
alma, XP/Rank, geçmiş kotalar, JSON/reload, koç modu ve 360px ekran kontrol edilir.

## Remove unfinished tasks from a started source group (V3.91)

An unfinished Plan task can be removed even after another task in the same
subject/source group has started. Removal asks for confirmation and captures a
weekly plan snapshot first. Remaining task XP shares stay fixed: the removed
share is not redistributed and previously earned task XP does not increase.
The source reservation and removed task's plan note are released; book progress,
source history, timer sessions and claimed rewards are retained. Started,
completed, swapped and transferred tasks keep their existing deletion guards.

Fixed shares live in the backwards-compatible `sourceXPBudgets` map (default
`{}`). Full JSON/state sync and manual plan snapshots carry these shares, so
reload and restoration cannot silently reallocate XP. Groups that have never
started retain their normal allocation behavior. Coach mode remains read-only.

Run `python tests/test_source_plan_removal.py` with Python Playwright/Chromium;
`--supabase-js` accepts a local TLS-verified library. The suite uses synthetic
records, mocked state RPCs and a 360px viewport.

## Yorum question difficulty (V3.90)

**🟤 Yorum** appears directly above **B · Zor**, below **A · Sağlam**, in every
question entry form, the active review editor, card selectors and the filter.
It is stored as `yorum` and has its own question/attempt/success statistics.
Existing difficulty assignments and historical attempts are not rewritten.
Yorum questions follow the normal review schedule and count toward applicable
analysis goals. Like the separate review category, no new quota is imposed;
the existing D/C/B/A/S mix weights and XP rules stay unchanged.
JSON backups and the existing cloud state carry the new category and history.

Run `python tests/test_vault_yorum.py` with Python Playwright and Chromium.
The optional `--supabase-js` argument accepts a local TLS-verified library;
tests use synthetic data, mocked cloud RPCs and a 360px viewport.

## Select today's review questions (V3.89)

Each question under **Bugün yapılacaklar** has a selection checkbox. Select the
questions to review and use **Seçilenleri çöz** to start only those questions.
**Tümünü seç**, **Seçimi temizle** and the existing **Tümünü çöz** action are also
available. The existing subject grouping, due priority, difficulty filter and
active analysis phase apply to the selected batch.

Today's selection is independent of the free-pool selection. It is temporary
UI state: checking a box never saves a review, changes XP or modifies a question.
Hidden, removed or no-longer-due questions are removed from the selection.
Recording a result uses the existing review/session functions, updates only the
reviewed question and credits its existing analysis goal rules. Questions left
unselected keep their records and remain due. Review dates, mastery celebration,
source progress, JSON backups and Coach Sync retain their current behavior.
Coach mode can see the due list but cannot select or start reviews.

Run the focused browser tests with Python Playwright and Chromium:

```sh
python tests/test_vault_due_selection.py
```

Use `--supabase-js /path/to/supabase-browser.js` for a local TLS-verified library.
Tests use synthetic records, mocked cloud RPCs, deterministic study dates and
360px viewports.

## Fully learned question celebration

The question-vault review schedule stays unchanged: the first independent check
opens after seven days; successful checks then schedule 14- and 28-day reviews.
Only the existing final `mastered` transition shows the congratulations card,
with a trophy and lightweight CSS confetti. It closes after 3.5 seconds, or
immediately with **Kapat** / Escape. Reduced-motion users get a static card.

The optional per-question `masteryCelebratedAt` timestamp is saved with existing
question data before showing the card and survives localStorage, JSON backups and
Coach Sync. Existing mastered questions never replay a celebration on load. This
is presentation metadata only: it awards no XP and does not change stages,
review dates or the stored question IDs. The global learned count appears in the
vault summary and the existing RPG long-term statistics. Batch sessions keep the
next question selected when a newly mastered question leaves the session list.

Run the focused tests with Python Playwright and Chromium:

```sh
python tests/test_vault_mastery_celebration.py
```

The optional `--supabase-js` argument accepts a local TLS-verified browser
library. Tests use isolated fixtures, mocked cloud calls and a 360px viewport;
no real student data is read or modified.

## Browser tests

Requires Python Playwright and Chromium. Run from the repository root:

```sh
python tests/test_plan_notes_browser.py
```

Tests start a temporary loopback server, use ephemeral 360px browser contexts and
mock all Supabase RPCs with synthetic tokens and an in-memory student state.
No live Supabase writes occur. The browser library is downloaded with TLS
verification; `--supabase-js /path/to/supabase-browser.js` can use a local copy.
`--baseline /path/to/previous/index.html` also compares preserved state, earned
XP/balance/spending, Rank, history, skills and statistics through 16 October with
the previous app. Separate 17 October checks exercise all new task kinds, dated
XP, grouped options, notes, weighted Rank, Swap, Extras and normal/branch Skills. Checks include note CRUD, task/Swap display,
lesson removal, resets, JSON round trips, reload, existing state sync, second
student device, coach read-only behavior, XSS safety and mobile overflow.

## V3.98 — Klasik çalışma biçimleri

V3.98, önceki sürümlerdeki bölüm planı oluşturma ve konu takip panelini kaldırır.
Plan'da kaynaklı ve serbest çalışma için yalnızca **Normal**, **Sayfa** ve **Test**
modları vardır. Normal çalışma tek işaretle, diğerleri adetle tamamlanır. Kaynağın
takip birimiyle eşleşen sayfa/test hedefleri kitap ilerlemesine yansır; diğerleri
yalnız görevde takip edilir. Konu/bölüm adını isteğe bağlı plan notuna yazabilirsin.

V3.97 ve önceki kayıtlar yüklenirken bölüm anlatımları normal, çözümler eski
sayfa/test hedefleri olarak görünür. Tarih ve görev kimliği, tamamlanan adetler,
XP payı, mevcut kaynak birimi/ilerlemesi, dağıtım geçmişi ve kronometre kayıtları
korunur. Eski bölüm bilgisi plan notuna eklenir ve `legacyStudy` alanında
saklanır; aktif önkoşullar kaldırılır. Dönüşüm yerel, bulut, JSON ve manuel
program yedeklerinde tekrarlanabilir; ikinci yükleme yeniden not eklemez.

Önceki sürüm başlıkları tarihsel sürüm notlarıdır. Bölüm oluşturma testlerinin
yerini klasik mod, eski bölüm verisi dönüşümü ve mevcut kurtarma regresyonları
almıştır.
