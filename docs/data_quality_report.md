# Data keyfiyyəti hesabatı

| Yoxlama | Nəticə | Status | Qərar |
|---|---|---|---|
| Fayl strukturu | 2025: `;`, CRLF; 2026: `,`, BOM, 4 boş sütun | Uyğunsuzluq | ayrı oxuyucular |
| Tarix formatı | başlıq "gün.ay.il", dəyərlər ISO `YYYY-MM-DD 00:00:00,000`; təqvim `ay/gün/il` | Uyğunsuzluq | vahid tarixə çevrildi |
| Stansiya adları | 48 ad → 27 stansiya (2025: Azərbaycan hərfləri, 2026: latın transliterasiyası) | Uyğunsuzluq | **golden record** `station_master.csv` |
| Dublikatlar | 0 | OK | – |
| Qeyri-müsbət dəyər | 0 | OK | – |
| Tamlıq | 77 çatışmayan stansiya-gün (Avtovağzal 38, Xocəsən 39) | Diqqət | 23.09.2026-dan ödənişsiz giriş → ölçmə artefaktı; stansiyalar müqayisədən çıxarıldı |
| Ekstremal aşağı | Avtovağzal 2026-09-25: 8 gediş (adi ~11 628) | Diqqət | analizdən xaric |
| Rəsmi statistika ilə uzlaşma | 2025 ili: 226 803 167 vs 226 803 100 (+67, 0.00003%); yan–sen 2025: +80 | OK | – |
| İstehsalat təqvimi | 308 sətir → 303 unikal tarix (5 üst-üstə düşən bayram) | Həll edildi | adlar birləşdirildi |
| Təqvim əhatəsi | iş şənbələri yoxdur | Məhdudiyyət | şənbə/bazar özümüz hesablanır |
| Xətt məlumatı | mənbədə yoxdur | Məhdudiyyət | analitik təyin edib; təsdiq lazımdır |

## Golden record
Hər fiziki stansiya üçün bir `station_id`; 2025 və 2026 yazılışları `name_canonical` / `name_2026_variant` kimi saxlanır. Nəticədə eyni stansiya iki ildə iki fərqli ad altında "iki ayrı stansiya" kimi sayılmır.

## Data sahibinə təkliflər
Sabit sxem və fayl formatı; `station_id`, `line` sütunları; vahid tarix formatı; data lüğəti; ödənişsiz giriş stansiyaları üçün ayrıca sayğac.
