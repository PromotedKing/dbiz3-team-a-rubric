# UI conventions and label reference: Mother & Baby 360

Shared UI conventions of the wireframes and the mapping from English source labels to the Vietnamese text drawn on the wireframes. The app uses these translations when Vietnamese is selected; English uses the source labels (`app/mb360/ui.py`, D-79, proposed D-110). User-authored and clinical free text remains in the language in which it was written.

## UI conventions

Text version of the UI-conventions page `00-QUY-UOC` of the wireframe (the page has no Screen ID, so its image is not in `screens/img/`), **revised by D-79 (28/10/2026) to match the existing Thu Cuc patient app (TCI app)** from screenshots of its Home and Profile screens, **and by D-80 (02/11/2026) to follow the UI package** in `screens/ui-final/`. Source decisions: **D-27**, **D-79**, **D-80**. Applies to every screen. Implemented in `app/mb360/static/tci.css` (tokens and components of the package; `staff.css` for the clinical web) and `app/mb360/templates/base.html` (header, tab bar, S-083).

Markers: **[measured]** = colour sampled from the TCI screenshots (±2–3 units, JPG compression); **[estimated]** = inferred from the screenshots, to confirm with TCI's own design file if one exists; **[added]** = the TCI app has no such element, derived from the TCI palette for this product.

### 1. Type (5 levels)

Font family: the native system sans-serif (SF Pro on Apple devices). Sizes converted from the screenshots, assuming a 390 pt wide screen **[estimated]**. Only weights 400 (regular) and 700 (bold); no italics.

| Level | Size | Weight | Line height | Colour | Reference in the TCI app |
|---|---|---|---|---|---|
| Display (highlighted figure) | 24 (was 22) | 700 | 28 | `color-primary` | "Member", "250" |
| Page title | 19 (was 18) | 700 | 24 | `color-text-primary` | the member's name; "Thu Cuc Health System – TCI" (in `color-primary`) |
| Section title | 19 (was 18) | 700 | 24 | `color-text-primary` | "Customer guide", "Profile", "Account & security" |
| Body | 17 (was 15) | 400 | 24 | `color-text-primary` | menu rows, article card titles |
| Caption | 14 (was 12) | 400 | 20 | `color-text-secondary` | tab-bar labels, "Member tier", "Available points" |

**D-128 (proposed, lecturer review 09/12/2026: "a UI convention, at least about 18 px").** The mother's app (`tci.css`) uses the sizes above: body 17 px and **nothing under 14 px**, every former 10 – 13 px text is 14 px. The clinical web (`staff.css`) keeps its desktop sizes but **nothing under 13 px**. Checked by `tests/integration/test_lecturer_review_1209.py`. The lecturer's 18 px was weighed against a 390 px phone: 17 px body with 19 px titles keeps forms on one line; the team can raise the body to 18 px later in one place.

The tagline under the logo ("Lifelong health care for you!") is Body 15/400 in `color-primary`; it is used only for brand subtitles.

### 2. Colours

**2.1 Brand and background**

| Token | Value | Used for | Source |
|---|---|---|---|
| `color-primary` | `#00803F` (was `#00A651`, 3.19:1 on white) | primary button, active tab, menu icons, highlighted figures, emphasised titles | [measured]; darkened to 5.05:1 for WCAG AA — D-122 proposed, QA BUG-24. `#00A651` stays for icons and charts (3:1 is enough there) |
| `color-primary-light` | `#48D07C` | light end of the gradient of the round middle tab button | [measured] |
| `color-primary-pressed` | `#006B34` (was `#008C44`) | pressed state of the primary button | [added] darker than primary (D-122) |
| `color-primary-soft` | `#CCF6D2` | round background under feature icons | [measured] |
| `color-hero-gradient` | `#D3EDD2` → `#C3EAD5` | hero card (member card at the top of Profile; gestational-week card) | [measured] |
| `color-accent` | `#C2410C` (was `#F66A0B`, 3.01:1) | floating call / hotline button and urgent CTAs only — never for general use | [measured]; darkened to 5.18:1 — D-122 proposed, QA BUG-24 |
| `color-avatar` | `#007A6E` *(D-179: was `#009788`, white text needs 4.5 : 1)* | initials avatar background | [measured] |
| `color-bg` | `#F5F5F5` | screen background behind cards | [measured] |
| `color-surface` | `#FFFFFF` | cards, header, tab bar | [measured] |

**2.2 Text and lines**

| Token | Value | Used for |
|---|---|---|
| `color-text-primary` | `#212121` | page title, section title, body |
| `color-text-secondary` | `#6F6F6F` | caption, secondary text, chevron › |
| `color-text-disabled` | `#B4B4B4` | disabled button; ~~inactive tab label / icon~~ — the inactive tab label now uses `color-text-secondary` `#6F6F6F` (5.02:1; was 2.07:1 — D-122 proposed, QA BUG-24) |
| `color-border` | `#E0E0E0` | card border, divider between menu rows |

**2.3 Business states [added]** — the TCI screenshots have no threshold labels or warnings; derived from the TCI palette:

| Token | Background / text | Used for |
|---|---|---|
| `color-status-normal` | `#E6F6EC` / `#00733A` *(D-179: was `#00873F`)* | threshold label "Normal" |
| `color-status-alert` | `#FEEDE1` / `#A3440A` *(D-179: was `#C4520A`)* | threshold label "Above threshold"; the Alert on S-028 (same family as `color-accent`) |
| `color-status-unrated` | `#EEEEEE` / `#666666` *(D-179: was `#6F6F6F`)* | threshold label "Not assessed" |
| `color-error` | `#D64545` | network error, input error |
| `color-info` | `#3B7DD8` | neutral information |
| `color-status-urgent` | `#FDECEC` / `#B3261E` (strip `#D32F2F`) | clinical web only (23/11 review): "Above threshold" and alarm symptoms on the overview, board, list and case page — a case that needs a look first |
| `color-stage-nurse` | `#FFF4DB` / `#8A5300` (strip `#E3A008`) | clinical web only: case waiting for the nurse ("Not viewed", "Viewed") |
| `color-stage-doctor` | `#E7F0FB` / `#1F5FBF` (strip `#3B7DD8`) | clinical web only: case waiting for the doctor ("Escalated to doctor") |
| `color-stage-done` | `#E6F6EC` / `#00733A` *(D-179: was `#00873F`)* (strip `#00A651`) | clinical web only: case done ("Resolved") |

Do not use `color-accent` as a solid background for "Above threshold", so that it is not confused with the hotline / promotion buttons. Colour only supplements the text of a label, never replaces it.

### 3. Spacing and shape

| Token | Value | Source |
|---|---|---|
| `space-unit` | 4 px (multiples 8, 12, 16, 24) | unchanged |
| `space-screen-x` | 16 px left / right screen margin | [estimated] |
| `radius-card` | 16 px | [estimated] |
| `radius-banner` | 12 px | [estimated] |
| `radius-button` | 12 px | [added] |
| `radius-tag` | 999 px (pill) | unchanged |
| `border-width` | 1 px, `color-border` | [measured] |
| `shadow-card` | `0 2px 8px rgba(0,0,0,0.06)` | [estimated] |

Two card styles: **floating card** (white, `shadow-card`, no border) on a `color-bg` screen; **bordered card** (white, 1 px `color-border`, no shadow) on a white screen.

### 4. Buttons

| Type | Background | Text | Height | Corners |
|---|---|---|---|---|
| Primary (filled) | `color-primary` | white, 15/700 | 48 px | `radius-button` |
| Secondary (outline) | transparent, `color-primary` border | `color-primary`, 15/700 | 48 px | `radius-button` |
| Small – primary | `color-primary` | white, 13/700 | 36 px | `radius-button` |
| Small – secondary | transparent, `color-border` border | `color-text-primary`, 13/400 | 36 px | `radius-button` |
| Disabled (any type) | `#EEEEEE` | `color-text-disabled` | as above | as above |
| Text link | none | `color-primary`, not underlined, with `›` | — | — |

**Tap targets (D-128, proposed):** a button or row the mother taps is at least 44 px high (48 px for a main action), and two tap targets are at least 8 px apart; on a screen that ends with two actions they are stacked, full width, 12 px apart (booking confirmation, the next steps after "Save metrics"). Status colours are fixed: green = Normal / done, red = outside the threshold or urgent, amber = waiting, grey = not assessed.

**Fixed CTAs** — each action always uses the same label:

| Action | Button label |
|---|---|
| Enter Group 1 metrics | **Save metrics** |
| Report a Group 2 metric / symptoms | **Submit report** |
| Open S-026 | **View status** |
| Open a report from a list | **View report** |
| Open the history screen | **View metric history** |

### 5. Icons

| Context | Style | Size | Colour |
|---|---|---|---|
| Menu rows, shortcuts | outline, ~1.5 – 2 px stroke | 24 px | `color-primary` |
| Tab bar | filled | 24 px | active `color-primary` / inactive `color-text-disabled` |
| Feature grid (TCI Home) | multi-colour illustration on a `color-primary-soft` circle | ~64 px | per illustration |
| Chevron › at the end of a row | outline | 20 px | `color-text-secondary` |

### 6. Threshold labels

Only 3 labels: **Normal** · **Above threshold** · **Not assessed** (D-17), Caption 12/700, `radius-tag`, colours of §2.3. Red only if the team decides to add a critical level. **Decided 23/11 (review of the clinical web): on the clinical web (nurse and doctor) "Above threshold" and alarm symptoms are red (`color-status-urgent`), and each stage of a case has its own colour (§2.3); the mother's app is unchanged. Still 3 labels, no new level, and the colour never replaces the text.**

### 7. Data source labels

Three labels: **From visit** · **Self-entered** · **Doctor-assigned** (D-10).

"Doctor-assigned" = a value the mother reports for a metric that is in the Doctor's instructions. "Self-entered" is used for Group 1 metrics and the weight declared on S-007 (D-33 revised). *(D-175)* It is also used for a Group 2 value reported with no active instruction, possible since D-164.

### 8. Report status (same for the mother and clinical staff)

**Not viewed → Viewed → Escalated to doctor → Resolved** (D-18). Status only moves forward; "Escalated to doctor" may be skipped (D-43), and the system records "Viewed" when it is skipped.

Only reports that clinical staff need to see have a status. A Normal report with no symptoms has no status.

### 9. Formats

| Type | Example |
|---|---|
| Date | 26/09/2026 |
| Time | 20:15 |
| Date + time | 26/09/2026 · 20:15 |
| Blood pressure | 150/95 mmHg |
| Fetal heart rate / heart rate | 145 bpm |
| Weight | 56.5 kg |
| Temperature | 36.8 °C |

### 10. Terms

| Term in documents | Label on screen |
|---|---|
| Watch-flag | **Doctor's instructions** |
| Report | **Report** |
| Alert (S-028 only) | **Alert** |
| Routine tracking | **Self-tracked metrics** |

The word "Alert" (on screen: "Cảnh báo") is used only for an above-threshold report on S-028 (D-22).

### 11. Header and navigation

- **Header (child screens):** 56 px, `color-surface`, 1 px `color-border` bottom line, no shadow; ← 24 px · left-aligned page title · action icons · ✕ 24 px. Only Home and the first-time setup screen have no ←. Home uses the brand header: logo + "Mother & Baby 360" + tagline in `color-primary`.
- **Bottom bar, 5 tabs** (64 px, `color-surface`; D-80): Home (S-008) · Timeline (S-048) · Chatbot (S-031 → S-034) · From doctor (S-009, with the unread badge in `color-accent`) · Profile (S-103). Active tab `color-primary`, inactive `color-text-disabled`, labels Caption 12/400. Only these 5 root screens have the bar; other screens have ←. The round floating button (~56 px, gradient) exists only on the "Book" tab of the TCI app.
- ✕ is on Home and first-time setup and opens S-083 (close the sub-app, D-01) as a centred dialog. S-043 has no ←, ✕ or tab bar (D-50).

### 12. Shared states

| State | Look |
|---|---|
| **Empty** | Dashed frame: round icon, one sentence describing the state, CTA if needed |
| **Loading** | Grey `#EEEEEE` placeholders in place of content, layout unchanged |
| **Load error** | "⚠ Could not load data." + "Retry" |
| **Input error** | Field border in `color-error` + "⚠ Value outside the valid range" directly under the field, in `color-error` |

Valid ranges per metric are not set yet (**D-16, Pending SME**).

### Changes made by D-79

| Item | Before (D-27) | Now (D-79) |
|---|---|---|
| Font | not set (wireframe: Inter) | Native system sans-serif |
| Type scale | 18 / 15 / 13 / 11 (4 levels) | 22 / 18 / 18 / 15 / 12 (5 levels) |
| Primary colour | moss green `#2F6F5E` (wireframe) | TCI green `#00A651` |
| Screen background | `#F7F8FA` | `#F5F5F5` |
| Text primary / secondary / disabled | `#1A1D1F` / `#6B7280` / `#B0B5BB` | `#212121` / `#6F6F6F` / `#B4B4B4` |
| Border | `#E2E5E9` | `#E0E0E0` |
| New tokens | — | `color-primary-light`, `color-primary-soft`, `color-hero-gradient`, `color-accent`, `color-avatar` |
| Removed | `color-surface-alt` `#F1F5F3` | replaced by `color-primary-soft` / `color-bg` |
| Icons | one outline style | 3 styles by context |
| Cards | one style | floating / bordered |
| Text link | underlined | not underlined, `color-primary` |
| Appointments tab | ordinary tab | round floating middle button; **removed by D-80** |

## UI label reference

The wireframe images show on-screen text in Vietnamese. This table maps English source labels to the Vietnamese text used when Vietnamese is selected; English mode displays the source labels. Free text remains as authored (D-79; bilingual preference proposed by D-110).

| Group | English (used in documents) | On-screen text (wireframe) |
|---|---|---|
| Status (case / report) | Not viewed | Chưa xem |
| Status (case / report) | Viewed | Đã xem |
| Status (case / report) | Escalated to doctor | Đã chuyển bác sĩ |
| Status (case / report) | Resolved | Đã xử lý |
| Status (case / report) | No action needed | Không cần xử lý |
| Status (case / report) | No doctor escalation needed | Không cần chuyển bác sĩ |
| Threshold label | Normal | Bình thường |
| Threshold label | Above threshold | Vượt ngưỡng |
| Threshold label | Not assessed | Chưa đánh giá |
| Data source label | From visit | Từ lần khám |
| Data source label | Self-entered | Mẹ tự nhập |
| Data source label | Doctor-assigned | Bác sĩ chỉ định |
| Case source | Metric report | Báo cáo chỉ số |
| Case source | Symptom | Triệu chứng |
| Case source | Chatbot | Chatbot |
| Metric group | Group 1 | Nhóm 1 |
| Metric group | Group 2 | Nhóm 2 |
| Metric group | Visit | Lần khám |
| Metric | Weight | Cân nặng |
| Metric | Temperature | Nhiệt độ |
| Metric | Heart rate | Nhịp tim |
| Metric | Sleep | Giấc ngủ |
| Metric | Blood pressure | Huyết áp |
| Metric | Blood glucose | Đường huyết |
| Metric | Urine protein | Protein niệu |
| Metric | Fetal heart rate | Tim thai |
| Urine protein level | Negative / Trace / 1+ / 2+ / 3+ | Âm tính / Vết / 1+ / 2+ / 3+ |
| Glucose context (code) | fasting / post_1h / post_2h (UI: Fasting / 1 h after meal / 2 h after meal) | Lúc đói / Sau ăn 1 giờ / Sau ăn 2 giờ |
| Symptom | No symptoms | Không có triệu chứng |
| Symptom (D-73) | Vaginal bleeding | Ra máu âm đạo |
| Symptom (D-73) | Severe abdominal pain | Đau bụng dữ dội |
| Symptom (D-73) | Waters breaking or fluid leakage (UI: Waters breaking / fluid leakage) | Vỡ ối / rỉ ối |
| Symptom (D-73) | Severe headache, dizziness or blurred vision (UI: Severe headache / dizziness / blurred vision) | Đau đầu dữ dội / chóng mặt / hoa mắt |
| Symptom (D-73) | Absence of fetal movement | Không cảm nhận được cử động thai |
| Symptom | Palpitations | Hồi hộp |
| Symptom | Other | Khác |
| Diary mood | Happy / Calm / Nervous / Tired / Worried | Vui / Bình yên / Hồi hộp / Mệt / Lo lắng |
| Message author | Mother / Father | Mẹ / Bố |
| Role | Mother / Nurse / Doctor | Mẹ / Y tá / Bác sĩ |
| Notification type | Report / Visit result / Appointment / Instruction reminder | Báo cáo / Kết quả khám / Lịch hẹn / Nhắc theo chỉ dẫn |
| Notification setting | Report responses | Phản hồi báo cáo |
| Notification setting | New visit results | Kết quả khám mới |
| Notification setting | Appointment reminders | Nhắc lịch hẹn |
| Notification setting | Doctor's-instruction reminders | Nhắc theo Chỉ dẫn của bác sĩ |
| Hospital record link | Pending link / Linked | Chờ liên kết / Đã liên kết |
| Due-date source | Self-entered / Hospital record | Mẹ tự nhập / Hồ sơ bệnh viện |
| Chatbot hand-off | Connect to nurse / No, thanks | Kết nối y tá / Không, cảm ơn |
| Chatbot notice (D-76; never "Alert") | Signs that need medical attention | Dấu hiệu cần chú ý y tế |
| Sex (D-71) | Female | Nữ |
| Journey stage (D-75) | First trimester / Second trimester / Third trimester / Full journey | Tam cá nguyệt 1 / Tam cá nguyệt 2 / Tam cá nguyệt 3 / Cả hành trình |
| Answer rating (not built — BOT-02) | Was this answer helpful? Yes / No | Câu trả lời có hữu ích? Có / Không |
| Term | Doctor's instructions (entity: Watch-Flag) | Chỉ dẫn của bác sĩ |
| Term | Self-tracked metrics | Chỉ số tự theo dõi |
| Term | Alert (used only on S-028) | Cảnh báo |
| Term | Report | Báo cáo |
| Term | case | ca |
| Term | mother / nurse / doctor / clinical staff | mẹ / y tá / bác sĩ / nhân viên y tế |
| Term | Red flag | Cờ đỏ |
| Term | TCI app (Thu Cuc app) / TCI account / TCI identity | app TCI / tài khoản TCI / danh tính TCI |
| Term | Mother & Baby 360 sub-app | sub-app Mẹ & Bé 360 |
| Term | gestational week | tuần thai |
| Term | due date (EDD) / first day of last menstrual period (LMP) | ngày dự sinh / ngày đầu kỳ kinh cuối |
| Term | visit | lần khám |
| Term | medical record number | mã hồ sơ khám |
| Term | Above-threshold guidance | Hướng dẫn khi vượt ngưỡng |
| Term | Guidance template | Mẫu hướng dẫn |
| Term | Safety note | Lưu ý an toàn |
| Term | Messages to Baby | Lời nhắn gửi con |
| Term | diary | nhật ký |
| Screen text (S-029) | Type: All ▾ | Loại: Tất cả ▾ |
| Screen text (S-023) | (reference range 110–160 bpm) | (tham chiếu 110–160 bpm) |
| Screen text (S-008, S-023) | 2 reports being handled | 2 báo cáo đang xử lý |
| Screen text (S-009) | Reminder: measure and report Blood pressure | Nhắc đo và báo cáo Huyết áp |
| Screen text (S-009) | Doctor's instructions · Dr. … | Chỉ dẫn của bác sĩ · BS. … |
| Term | Pregnancy timeline | Thai kỳ theo tuần |
| Screen title | Mother & Baby 360 | Mẹ & Bé 360 (tile) |
| Screen title | Pregnancy setup | Khai báo thai kỳ |
| Screen title | Home | Trang chủ |
| Screen title | Notifications | Thông báo |
| Screen title | Notification settings | Cài đặt thông báo |
| Screen title | Edit profile | Chỉnh sửa hồ sơ |
| Screen title | Health metrics | Chỉ số sức khỏe |
| Screen title | Enter self-tracked metrics | Nhập chỉ số tự theo dõi |
| Screen title | Metric history | Lịch sử chỉ số |
| Screen title | Report a metric | Báo cáo chỉ số |
| Screen title | Report status | Trạng thái báo cáo |
| Screen title | Metric alert | Cảnh báo chỉ số |
| Screen title | My reports (S-029; the former tab "Risk assessment" is removed) | Báo cáo của tôi |
| Screen title | Health chatbot | Trợ lý thai sản |
| Screen title | Pregnancy timeline | Thai kỳ theo tuần |
| Screen title | Add diary entry | Thêm nhật ký |
| Screen title | Cases to handle | Ca cần xử lý |
| Screen title | Mother quick profile | Hồ sơ nhanh của mẹ |
| Screen title | Close Mother & Baby 360? | Đóng Mẹ & Bé 360? |
| Screen title | Profile | Hồ sơ |
| Screen title | Session expired | Phiên làm việc hết hạn |
| Screen title (S-104, D-74) | Onboarding guide | Hướng dẫn sử dụng |
| Screen title (S-105, D-75) | My journey | Hành trình của mẹ |
| Screen text (S-007 / S-046, D-72) | Date of first antenatal check-up (optional) | Ngày khám thai đầu tiên (không bắt buộc) |
| Screen text (S-048, D-75) | Indicators this week / No indicators this week. | Chỉ số trong tuần / Tuần này chưa có chỉ số. |
| CTA (S-105, D-75) | Export PDF album | Xuất album PDF |
| CTA (S-104, D-74) | Skip / Next / Get started | Bỏ qua / Tiếp / Bắt đầu |
| Tab | Home / Timeline / Chatbot / From doctor / Profile | Trang chủ / Thai kỳ / Chatbot / Thông báo / Hồ sơ |
| CTA | Save metrics | Lưu chỉ số |
| CTA | Submit report | Gửi báo cáo |
| CTA | View status | Xem trạng thái |
| CTA | View report | Xem báo cáo |
| CTA | View metric history | Xem lịch sử chỉ số |
| CTA | + Report metric / + Report symptoms ("+ Report another metric" removed — D-11 revised) | + Báo cáo chỉ số / + Báo cáo triệu chứng |
| CTA | + Enter self-tracked metrics | + Nhập chỉ số tự theo dõi |
| CTA | + Add diary entry | + Thêm nhật ký |
| CTA | + Message from Mom / + Message from Dad | + Mẹ nhắn con / + Bố nhắn con |
| CTA | Save diary entry | Lưu nhật ký |
| CTA | Save changes | Lưu thay đổi |
| CTA | Save instruction | Lưu chỉ dẫn |
| CTA | Agree & continue / Later | Đồng ý & tiếp tục / Để sau |
| CTA | Confirm / Cancel / Close / Edit / Send | Xác nhận / Hủy / Đóng / Sửa / Gửi |
| CTA | Stay / Close app | Ở lại / Đóng app |
| CTA | Back to TCI app | Quay lại app TCI |
| Error screen (15/11/2026) | Could not complete this | Chưa thực hiện được |
| Error screen (15/11/2026) | Some of the information sent is not valid. Go back and try again. | Một số thông tin gửi đi chưa hợp lệ. Mẹ hãy quay lại và thử lại. |
| Error screen (15/11/2026) | This is not available for this account. | Nội dung này không dành cho tài khoản đang dùng. |
| Error screen (15/11/2026) | This page or item is no longer available. | Trang hoặc nội dung này không còn nữa. |
| Error screen (15/11/2026) | This was already changed, maybe on another screen. Open it again to see the latest state. | Việc này đã được thực hiện, có thể trên một máy khác. Hãy mở lại để xem trạng thái mới nhất. |
| Error screen (15/11/2026) | Something went wrong. Please try again. | Đã có lỗi xảy ra. Vui lòng thử lại. |
| Error screen (15/11/2026) | Go to Home | Về Trang chủ |
| Error screen (15/11/2026) | Go to the case list | Về danh sách ca |
| Error screen (15/11/2026) | This case was already updated, maybe on another screen. Its current status is shown below. | Ca này vừa được cập nhật, có thể trên một màn hình khác. Trạng thái hiện tại hiển thị bên dưới. |
| CTA | Retry / Refresh | Thử lại / Làm mới |
| CTA | Mark all as read | Đánh dấu đã đọc tất cả |
| CTA | Mark as viewed | Đánh dấu Đã xem |
| CTA | Escalate to doctor | Chuyển bác sĩ |
| CTA | Close case | Đóng ca |
| CTA | Send guidance | Gửi hướng dẫn |
| CTA | Emergency call / Call hotline / nurse | Gọi khẩn cấp / Gọi tổng đài / y tá |
| CTA | Book a visit ↗ | Đặt lịch khám ↗ |
| CTA | I know my due date / I know the first day of my last period | Tôi biết ngày dự sinh / Tôi biết ngày đầu kỳ kinh cuối |
| Message | Calculated by the system | Hệ thống tính được |
| Message | Report submitted / Metrics saved / Diary entry saved / Changes saved | Đã gửi báo cáo / Đã lưu chỉ số / Đã lưu nhật ký / Đã lưu thay đổi |
| Message | Sent to a nurse | Đã chuyển cho y tá |
| Message | This needs a proper consultation. | Vấn đề này cần được tư vấn kỹ. |
| Message | ⚠ Could not load data. | ⚠ Không tải được dữ liệu. |
| Message | ⚠ Value outside the valid range | ⚠ Giá trị ngoài khoảng hợp lệ |
| Message | No visit this week. | Tuần này chưa có lần khám. |
| S-029 | No matching reports found. | Không tìm thấy báo cáo phù hợp. |
| S-029 | Report type | Loại báo cáo |
| Message | You have not submitted any reports. | Mẹ chưa gửi báo cáo nào. |
| Message | You have no notifications. | Mẹ chưa có thông báo nào. |
| Message | No cases to handle. | Không có ca nào cần xử lý. |
| Message | Your doctor has not given you any instructions yet. | Bác sĩ chưa có chỉ dẫn nào cho mẹ. |

### Labels added for the app (D-79) — proposed, to be reviewed by the owners of `screens/` (Chi, Ánh)

Text the screens need that the wireframes do not show (form labels, messages, demo pages). Same columns as above; `{name}` marks a value filled in by the app.

| Group | English (used in documents) | On-screen text (wireframe) |
|---|---|---|
| App shell (D-79) | Back | Quay lại |
| App shell (D-79) | Mother & Baby 360 is for expectant mothers. | Mẹ & Bé 360 dành cho mẹ bầu. |
| App shell (D-79) | TCI app (simulated host) | App TCI (mô phỏng) |
| App shell (D-79) | Thu Cuc Health System – TCI | Hệ Thống Y Tế Thu Cúc – TCI |
| App shell (D-79) | Lifelong health care for you! | Chăm sóc sức khoẻ trọn đời cho bạn! |
| TCI sign-in screen (proposed D-208) | Choose a mother's account to open the TCI app. | Chọn tài khoản của mẹ để vào app TCI. |
| TCI sign-in screen (proposed D-208) | {n} weeks pregnant | Thai {n} tuần |
| TCI sign-in screen (proposed D-208) | No visit yet | Chưa khám lần nào |
| TCI sign-in screen (proposed D-208) | The doctor asked her to come early | Bác sĩ hẹn khám sớm |
| TCI sign-in screen (proposed D-208) | Check-up tomorrow | Ngày mai có lịch khám |
| TCI sign-in screen (proposed D-208) | Create a test account | Tạo tài khoản thử |
| TCI sign-in screen (proposed D-208) | Choose a sample account | Chọn tài khoản có sẵn |
| TCI sign-in screen (proposed D-208) | Enter invented details to see the first opening of the app. | Nhập thông tin giả để xem lần đầu mở app. |
| TCI sign-in screen (proposed D-208) | Check the full name, date of birth and phone number. | Mẹ xem lại họ tên, ngày sinh và số điện thoại nhé. |
| TCI sign-in screen (proposed D-208) | This is a simulation; everyone here is invented. | Bản mô phỏng, mọi người ở đây đều là giả. |
| TCI sign-in screen (proposed D-208) | Change account, now {name} | Đổi tài khoản, đang là {name} |
| TCI sign-in screen (proposed D-208) | Reset the sample data | Đặt lại dữ liệu mẫu |
| TCI sign-in screen (proposed D-208) | Back to the sign-in screen | Về màn đăng nhập |
| App shell (D-79) | TCI app booking flow | Luồng đặt lịch của app TCI |
| App shell (D-79) | Booking happens in the TCI app. This page stands in for it; no appointment is stored in Mother & Baby 360. | Việc đặt lịch diễn ra trong app TCI. Trang này chỉ đứng thay cho nó; Mẹ & Bé 360 không lưu lịch hẹn nào. |
| App shell (D-79) | Back to Mother & Baby 360 | Quay lại Mẹ & Bé 360 |
| App shell (D-79) | Demo start page | Trang bắt đầu demo |
| App shell (D-79) | Mother side — open from the TCI app | Phía mẹ — mở từ app TCI |
| App shell (D-79) | Consent, guide and pregnancy setup the first time, then Home. | Lần đầu: đồng ý, hướng dẫn và khai báo thai kỳ; các lần sau vào thẳng Trang chủ. |
| App shell (D-79) | Clinical web | Web nhân viên y tế |
| App shell (D-79) | Nurses and doctors handle the mothers' reports. | Y tá và bác sĩ xử lý báo cáo của mẹ. |
| App shell (D-79) | Go straight to a mother's Home (demo) | Vào thẳng Trang chủ của một mẹ (demo) |
| App shell (D-79) | You can come back at any time from the TCI app. | Mẹ sẽ quay lại app TCI. Dữ liệu đã lưu vẫn được giữ, lần sau mở lại không cần đăng nhập. |
| App shell (D-79) | Record no. {code} | Mã hồ sơ {code} |
| App shell (D-79) | Week {n} | Tuần {n} |
| App shell (D-79) | ‹ Week {n} | ‹ Tuần {n} |
| App shell (D-79) | Week {n} › | Tuần {n} › |
| App shell (D-79) | All | Tất cả |
| App shell (D-79) | Male | Nam |
| App shell (D-79) | Full name | Họ tên |
| App shell (D-79) | Date of birth | Ngày sinh |
| App shell (D-79) | Sex | Giới tính |
| App shell (D-79) | Phone number | Số điện thoại |
| App shell (D-79) | Medical record number | Mã hồ sơ khám |
| ACC screens (D-79) | Connect to your TCI account | Kết nối với tài khoản TCI của mẹ |
| ACC screens (D-79) | Mother & Baby 360 will use the following information from the TCI app: | Mẹ & Bé 360 sẽ dùng các thông tin sau từ app TCI, không cần đăng nhập lại: |
| ACC screens (D-79) | Full name, date of birth, phone number | Họ tên, ngày sinh, số điện thoại |
| ACC screens (D-79) | Medical record number at Thu Cuc | Mã hồ sơ khám tại Thu Cúc |
| ACC screens (D-79) | Results of your prenatal visits | Kết quả các lần khám thai |
| ACC screens (D-79) | I agree to the Terms and the Privacy Policy | Tôi đồng ý với Điều khoản và Chính sách quyền riêng tư |
| ACC screens (D-79) | Page {n} of {total} | Trang {n}/{total} |
| ACC screens (D-79) | Health dashboard | Bảng sức khỏe |
| ACC screens (D-79) | See the results of your visits and the metrics your doctor asked you to watch. | Xem kết quả các lần khám và các chỉ số bác sĩ dặn mẹ theo dõi. |
| ACC screens (D-79) | Report a metric or symptom | Báo cáo chỉ số hoặc triệu chứng |
| ACC screens (D-79) | Tell the care team when a watched metric or a symptom worries you. | Báo cho đội ngũ chăm sóc khi một chỉ số cần theo dõi hoặc một triệu chứng khiến mẹ lo lắng. |
| ACC screens (D-79) | Pregnancy timeline & diary | Dòng thời gian & nhật ký thai kỳ |
| ACC screens (D-79) | Follow your pregnancy week by week and keep your memories. | Theo dõi thai kỳ từng tuần và lưu giữ kỷ niệm. |
| ACC screens (D-79) | Ask general questions about pregnancy and baby care. | Hỏi các câu hỏi chung về thai kỳ và chăm sóc bé. |
| ACC screens (D-79) | Pregnancy information | Thông tin thai kỳ |
| ACC screens (D-79) | So the app knows which gestational week you are in. | Để app biết mẹ đang ở tuần thai thứ mấy. |
| ACC screens (D-79) | Due date | Ngày dự sinh |
| ACC screens (D-79) | Due date * | Ngày dự sinh * |
| ACC screens (D-79) | First day of last period * | Ngày đầu kỳ kinh cuối * |
| ACC screens (D-79) | The due date your doctor set after an ultrasound (if any). | Ngày dự sinh bác sĩ đã xác định sau siêu âm (nếu có). |
| ACC screens (D-79) | Week {n} · day {d} | Tuần {n} · ngày {d} |
| ACC screens (D-79) | Today {today} · Due {edd} | Hôm nay {today} · Dự sinh {edd} |
| ACC screens (D-79) | Height (optional) | Chiều cao (không bắt buộc) |
| ACC screens (D-79) | Current weight (optional) | Cân nặng hiện tại (không bắt buộc) |
| ACC screens (D-79) | Hello, {name}! | Xin chào, Mẹ {name}! |
| ACC screens (D-79) | Due date: {date} | Ngày dự sinh: {date} |
| ACC screens (D-79) | {n} reports being handled | {n} báo cáo đang xử lý |
| ACC messages (D-79) | Please tick the box to agree to the Terms and the Privacy Policy. | Mẹ hãy tích vào ô để đồng ý với Điều khoản và Chính sách quyền riêng tư. |
| ACC messages (D-79) | Choose: I know my due date, or I know the first day of my last period. | Hãy chọn: Tôi biết ngày dự sinh, hoặc Tôi biết ngày đầu kỳ kinh cuối. |
| ACC messages (D-79) | Enter the date. | Hãy nhập ngày. |
| ACC messages (D-79) | Enter a number. | Hãy nhập một số. |
| ACC messages (D-79) | The first check-up date must be within this pregnancy and not in the future. | Ngày khám thai đầu tiên phải nằm trong thai kỳ này và không ở tương lai. |
| HLT screens (D-79) | Data updated. | Đã cập nhật dữ liệu. |
| HLT screens (D-79) | Latest visit results | Kết quả lần khám gần nhất |
| HLT screens (D-79) | Visit date {date} · not editable | Ngày khám {date} · không chỉnh sửa được |
| HLT screens (D-79) | (reference range {range}) | (tham chiếu {range}) |
| HLT screens (D-79) | No visit results yet. | Chưa có kết quả khám. |
| HLT screens (D-79) | {n} metrics: {names} | {n} chỉ số: {names} |
| HLT screens (D-79) | No self-tracked metrics yet. | Chưa có chỉ số tự theo dõi. |
| HLT screens (D-79) | Optional. Enter the metrics you want to track; you can leave fields you don't need blank. | Không bắt buộc. Mẹ nhập các chỉ số muốn theo dõi; có thể bỏ trống các ô không cần. |
| HLT screens (D-79) | Enter value | Nhập giá trị |
| HLT screens (D-79) | Measured at | Thời điểm đo |
| HLT screens (D-79) | Bedtime | Giờ đi ngủ |
| HLT screens (D-79) | Wake-up time | Giờ thức dậy |
| HLT screens (D-79) | No threshold check, no report created. | Không so ngưỡng, không tạo báo cáo. |
| HLT messages (D-79) | Value outside the valid range | Giá trị ngoài khoảng hợp lệ |
| HLT messages (D-79) | Enter the measured time. | Hãy nhập thời điểm đo. |
| HLT messages (D-79) | The measured time cannot be later than now. | Thời điểm đo không được muộn hơn hiện tại. |
| HLT messages (D-79) | Enter the bedtime. | Hãy nhập giờ đi ngủ. |
| HLT messages (D-79) | Enter the wake-up time. | Hãy nhập giờ thức dậy. |
| HLT messages (D-79) | The wake-up time must be after the bedtime (within 24 hours). | Giờ thức dậy phải sau giờ đi ngủ (trong vòng 24 giờ). |
| HLT messages (D-79) | The wake-up time cannot be later than now. | Giờ thức dậy không được muộn hơn hiện tại. |
| HLT messages (D-79) | Enter at least one metric. | Hãy nhập ít nhất một chỉ số. |
| HLT messages (D-79) | Set up the pregnancy first. | Hãy khai báo thai kỳ trước. |
| ALR screens (D-79) | Report symptoms | Báo cáo triệu chứng |
| ALR screens (D-79) | Change metric ▾ | Đổi chỉ số ▾ |
| ALR screens (D-79) | Symptoms only | Chỉ báo cáo triệu chứng |
| ALR screens (D-79) | Systolic (mmHg) | Tâm thu (mmHg) |
| ALR screens (D-79) | Diastolic (mmHg) | Tâm trương (mmHg) |
| ALR screens (D-79) | Measurement time | Thời điểm đo trong ngày |
| ALR screens (D-79) | Choose… | Chọn… |
| ALR screens (D-79) | Blood glucose (mmol/L) | Đường huyết (mmol/L) |
| ALR screens (D-79) | Choose the measurement time to see the threshold. | Chọn thời điểm đo để xem ngưỡng. |
| ALR screens (D-79) | Above threshold when ≥ {value} | Vượt ngưỡng khi ≥ {value} |
| ALR screens (D-79) | Accompanying symptoms (select multiple) | Triệu chứng kèm theo (chọn nhiều) |
| ALR screens (D-79) | Describe other symptom (max 100 characters) | Mô tả triệu chứng khác (tối đa 100 ký tự) |
| ALR screens (D-79) | Note | Ghi chú |
| ALR screens (D-79) | Your report has been sent to clinical staff. | Đã gửi báo cáo tới nhân viên y tế. |
| ALR screens (D-79) | Doctor's guidance | Hướng dẫn của bác sĩ |
| ALR screens (D-79) | Hotline number pending | Số tổng đài đang chờ xác nhận |
| ALR screens (D-79) | Call hotline / nurse | Gọi hotline bệnh viện |
| ALR screens (D-79) | Your question: | Câu hỏi của mẹ: |
| ALR screens (D-79) | Sent | Gửi lúc |
| ALR screens (D-79) | Report code {code} | Mã báo cáo {code} |
| ALR screens (D-79) | Measured | Đo lúc |
| ALR screens (D-79) | Submitted | Gửi lúc |
| ALR screens (D-79) | Symptom report | Báo cáo triệu chứng |
| ALR screens (D-79) | Symptoms: | Triệu chứng: |
| ALR screens (D-79) | Mother's note: | Ghi chú của mẹ: |
| ALR screens (D-79) | Handling progress | Tiến trình xử lý |
| ALR screens (D-79) | Dr. {name} | BS. {name} |
| ALR screens (D-79) | Nurse {name} | Y tá {name} |
| ALR screens (D-79) | Response from Dr. {name} | Phản hồi từ BS. {name} |
| ALR screens (D-79) | Response from Nurse {name} | Phản hồi từ y tá {name} |
| ALR messages (D-79) | Choose a metric from your Doctor's instructions, or report symptoms. | Hãy chọn một chỉ số trong Chỉ dẫn của bác sĩ, hoặc báo cáo triệu chứng. |
| ALR messages (D-79) | Please select your symptoms | Mẹ hãy chọn triệu chứng |
| ALR messages (D-79) | Choose symptoms from the list. | Hãy chọn triệu chứng trong danh sách. |
| ALR messages (D-79) | "No symptoms" cannot be combined with other symptoms. | "Không có triệu chứng" không chọn cùng triệu chứng khác được. |
| ALR messages (D-79) | Describe the other symptom. | Hãy mô tả triệu chứng khác. |
| ALR messages (D-79) | Only when "Other" is selected. | Chỉ nhập khi đã chọn "Khác". |
| ALR messages (D-79) | At most {n} characters. | Tối đa {n} ký tự. |
| ALR messages (D-79) | Enter a whole number (mmHg). | Hãy nhập số nguyên (mmHg). |
| ALR messages (D-79) | Enter a number (mmol/L). | Hãy nhập một số (mmol/L). |
| ALR messages (D-79) | Choose the measurement time. | Hãy chọn thời điểm đo trong ngày. |
| ALR messages (D-79) | Choose a level. | Hãy chọn mức. |
| TML screens (D-79) | Visit {date} | Lần khám {date} |
| TML screens (D-79) | Ultrasound image, {date} | Ảnh siêu âm, {date} |
| TML screens (D-79) | Fetal length | Chiều dài thai |
| TML screens (D-79) | Estimated weight | Cân nặng ước tính |
| TML screens (D-79) | Measurements per ultrasound report dated {date} | Số đo theo phiếu siêu âm ngày {date} |
| TML screens (D-79) | Doctor's note | Ghi chú của bác sĩ |
| TML screens (D-79) | Family | Gia đình |
| TML screens (D-79) | From Mom | Mẹ nhắn |
| TML screens (D-79) | From Dad | Bố nhắn |
| TML screens (D-79) | Diary | Nhật ký |
| TML screens (D-79) | Diary photo, {date} | Ảnh nhật ký, {date} |
| TML screens (D-79) | No diary entry this week. | Tuần này chưa có nhật ký. |
| TML screens (D-79) | Week {n} – current week | Tuần {n} – tuần hiện tại |
| TML screens (D-79) | Date {date} (automatic) | Ngày {date} (tự động) |
| TML screens (D-79) | Content * | Nội dung * |
| TML screens (D-79) | Mood (optional) | Tâm trạng (không bắt buộc) |
| TML screens (D-79) | Photos (optional) — Take photo / Library, JPG or PNG, up to 5, 10 MB each | Ảnh (không bắt buộc) — Chụp ảnh / Thư viện, JPG hoặc PNG, tối đa 5 ảnh, mỗi ảnh 10 MB |
| TML screens (D-79) | The diary entry is linked to the current week. | Nhật ký được gắn với tuần thai hiện tại. |
| TML messages (D-79) | Please write something about today. | Mẹ hãy viết vài dòng về hôm nay. |
| TML messages (D-79) | Choose one of the moods. | Hãy chọn một tâm trạng. |
| TML messages (D-79) | At most {n} photos. | Tối đa {n} ảnh. |
| TML messages (D-79) | Photos must be JPG or PNG. | Ảnh phải là JPG hoặc PNG. |
| TML messages (D-79) | Each photo must be 10 MB or smaller. | Mỗi ảnh tối đa 10 MB. |
| BOT screens (D-79) | The chatbot provides general reference information only and does not replace your doctor's advice. | Chatbot chỉ cung cấp thông tin tham khảo chung, không thay thế lời khuyên của bác sĩ. |
| BOT screens (D-79) | Hello, Mom! | Xin chào mẹ! |
| BOT screens (D-79) | I can answer general questions about pregnancy and baby care. | Mình có thể trả lời các câu hỏi chung về thai kỳ và chăm sóc bé. |
| BOT screens (D-79) | Suggested questions | Câu hỏi gợi ý |
| BOT screens (D-79) | How can I eat beef safely during pregnancy? | Ăn thịt bò thế nào cho an toàn khi mang thai? |
| BOT screens (D-79) | How can I produce more breast milk? | Làm sao để có nhiều sữa mẹ hơn? |
| BOT screens (D-79) | What should I look for when choosing formula for my baby? | Nên chú ý gì khi chọn sữa công thức cho bé? |
| BOT screens (D-79) | How should Dad read to the baby during pregnancy? | Bố nên đọc truyện cho bé trong bụng mẹ thế nào? |
| BOT screens (D-79) | For reference only; does not replace your doctor's advice. | Chỉ để tham khảo; không thay thế lời khuyên của bác sĩ. |
| BOT screens (D-79) | Your question relates to your own health, so the chatbot does not answer it directly. If you agree, your question will be sent to a nurse. | Câu hỏi liên quan đến sức khỏe của chính mẹ nên chatbot không trả lời trực tiếp. Nếu mẹ đồng ý, câu hỏi sẽ được chuyển cho y tá. |
| BOT screens (D-79) | If you have any emergency signs, call {hotline}. | Nếu có dấu hiệu khẩn cấp, mẹ hãy gọi {hotline}. |
| BOT screens (D-79) | Type your question… | Nhập câu hỏi của mẹ… |
| BOT messages (D-79) | I can only help with pregnancy, prenatal care, nutrition and postpartum wellness. Could you ask me a pregnancy question? | Mình chỉ hỗ trợ các chủ đề thai kỳ, chăm sóc trước sinh, dinh dưỡng và sức khỏe sau sinh. Mẹ hãy hỏi một câu về thai kỳ nhé? |
| BOT messages (D-79) | [Sample chatbot answer] | [Câu trả lời mẫu của chatbot] |
| BOT messages (D-79) | Type your question. | Mẹ hãy nhập câu hỏi. |
| BOT messages (D-79) | ⚠ Could not get an answer. Retry | ⚠ Chưa nhận được câu trả lời. Thử lại |
| BOT messages (D-79) | I can't give a safe answer to this question here. Please ask your doctor or a nurse. | Câu này mình chưa thể trả lời an toàn ở đây. Mẹ hãy hỏi bác sĩ hoặc y tá nhé. |
| BOT data lookup (D-89) | The chatbot only repeats your data from the app and does not assess it. If you are worried, ask a nurse. | Chatbot chỉ nhắc lại dữ liệu của mẹ trong app, không đánh giá. Nếu lo lắng, mẹ hãy hỏi y tá. |
| BOT data lookup (D-89) | View in the app | Xem trong app |
| BOT data lookup (D-89) | You have no upcoming appointment in the TCI app. | Mẹ chưa có lịch hẹn sắp tới trong app TCI. |
| BOT data lookup (D-89) | Your next appointment: {day}, {at}, {place}. | Lịch hẹn tới của mẹ: {day}, {at}, tại {place}. |
| BOT data lookup (D-89) | That is today. | Tức là hôm nay. |
| BOT data lookup (D-89) | That is tomorrow. | Tức là ngày mai. |
| BOT data lookup (D-89) | That is in {days} days. | Tức là còn {days} ngày nữa. |
| BOT data lookup (D-89) | There is no visit in the app yet. | Trong app chưa có lần khám nào. |
| BOT data lookup (D-89) | {days} days ago | {days} ngày trước |
| BOT data lookup (D-89) | Your latest visit: {date} ({ago}). | Lần khám gần nhất của mẹ: ngày {date} ({ago}). |
| BOT data lookup (D-89) | Recorded at that visit: {items}. | Ghi nhận ở lần khám đó: {items}. |
| BOT data lookup (D-89) | There is no {metric} value in the app yet. | Trong app chưa có giá trị {metric} nào. |
| BOT data lookup (D-89) | Latest {metric}: {value}, {date} ({source}). | Chỉ số {metric} gần nhất: {value}, {date} ({source}). |
| BOT data lookup (D-89) | This is the only {metric} value in the app. | Đây là giá trị {metric} duy nhất trong app. |
| BOT data lookup (D-89) | The one before: {value}, {date}. | Lần trước đó: {value}, {date}. |
| BOT data lookup (D-89) | Change: {change}. | Chênh lệch: {change}. |
| BOT data lookup (D-89) | systolic {s}, diastolic {d} mmHg | tâm thu {s}, tâm trương {d} mmHg |
| BOT data lookup (D-89) | Your pregnancy profile is not set up yet. | Mẹ chưa khai báo thông tin thai kỳ. |
| BOT data lookup (D-89) | You are in week {week} of your pregnancy. | Mẹ đang ở tuần thai thứ {week}. |
| BOT data lookup (D-89) | Due date: {edd}, in {days} days. | Ngày dự sinh: {edd}, còn {days} ngày. |
| BOT data lookup (D-89) | You have no unread notices. | Mẹ không có thông báo nào chưa đọc. |
| BOT data lookup (D-89) | You have {n} unread notices. | Mẹ có {n} thông báo chưa đọc. |
| BOT data lookup (D-89) | Latest: {title}, {at}. | Mới nhất: {title}, {at}. |
| BOT data lookup (D-89) | None of your reports is being handled now. | Hiện không có báo cáo nào của mẹ đang được xử lý. |
| BOT data lookup (D-89) | Reports being handled: {n}. The latest is {status}. | Báo cáo đang được xử lý: {n}. Báo cáo mới nhất: {status}. |
| BOT data lookup (D-89) | Your doctor has no tracking instruction for you now. | Hiện bác sĩ không có chỉ dẫn theo dõi nào cho mẹ. |
| BOT data lookup (D-89) | Your doctor asked you to track: {metrics}. | Bác sĩ dặn mẹ theo dõi: {metrics}. |
| BOT data lookup (D-93) | There is no fetal measurement in the app yet. | Trong app chưa có số đo thai nhi nào. |
| BOT data lookup (D-93) | Latest fetal measurements ({date}): {items}. | Số đo thai nhi gần nhất ({date}): {items}. |
| BOT data lookup (D-93) | estimated weight {w} g | cân nặng ước tính {w} g |
| BOT data lookup (D-93) | length {l} cm | chiều dài {l} cm |
| BOT data lookup (D-93) | The chatbot cannot do this for you. You can do it yourself in the app. | Chatbot chưa làm thay mẹ việc này được. Mẹ tự làm trong app ở đây nhé. |
| BOT data lookup (D-93) | Booking, changing or cancelling an appointment is done in the TCI app. Your appointments are here. | Đặt, đổi hoặc huỷ lịch khám làm trong app TCI. Lịch hẹn của mẹ ở đây. |
| BOT data lookup (D-94) | Medical record number: {code}. | Mã hồ sơ khám: {code}. |
| BOT data lookup (D-94) | Hospital record link: {status}. | Liên kết hồ sơ bệnh viện: {status}. |
| BOT data lookup (D-94) | Height: {h} cm. | Chiều cao: {h} cm. |
| BOT data lookup (D-94) | Blood type, history and allergies are not shown in the app: please ask your doctor at your next visit. | Nhóm máu, tiền sử và dị ứng không có trong app: mẹ hỏi bác sĩ ở lần khám tới nhé. |
| BOT data lookup (D-94) | Doctor's note: “{note}” | Ghi chú của bác sĩ: “{note}” |
| BOT data lookup (D-94) | The doctor left no note at this visit. | Lần khám này bác sĩ không để lại ghi chú. |
| BOT data lookup (D-94) | Ultrasound: {items}. | Siêu âm: {items}. |
| BOT data lookup (D-94) | the last {n} days | {n} ngày qua |
| BOT data lookup (D-94) | the whole pregnancy | cả thai kỳ |
| BOT data lookup (D-94) | No {metric} value in {span}. | Không có giá trị {metric} nào trong {span}. |
| BOT data lookup (D-94) | {metric} in {span}: {n} readings, the latest {value} ({date}). | {metric} trong {span}: {n} lần đo, gần nhất {value} ({date}). |
| BOT data lookup (D-94) | Average {avg}, lowest {low}, highest {high} {unit}. | Trung bình {avg}, thấp nhất {low}, cao nhất {high} {unit}. |
| BOT data lookup (D-94) | Change from the first to the latest reading: {change}. | Chênh lệch từ lần đo đầu đến lần gần nhất: {change}. |
| BOT data lookup (D-94) | You have no diary entry yet. | Mẹ chưa viết nhật ký nào. |
| BOT data lookup (D-94) | You have written {n} diary entries; the latest on {date}. | Mẹ đã viết {n} trang nhật ký; trang gần nhất ngày {date}. |
| BOT data lookup (D-94) | No diary entry on {date}. | Ngày {date} mẹ không viết nhật ký. |
| BOT data lookup (D-94) | No diary entry in the last 7 days. | 7 ngày qua mẹ chưa viết nhật ký. |
| BOT data lookup (D-94) | {date} ({mood}): “{entry}” | {date} ({mood}): “{entry}” |
| BOT data lookup (D-94) | There is no message to the baby yet. | Chưa có lời nhắn nào gửi bé. |
| BOT data lookup (D-94) | Message from {author} (week {week}): “{message}” | Lời nhắn của {author} (tuần {week}): “{message}” |
| BOT data lookup (D-94) | No nurse or doctor has replied to you yet. | Chưa có y tá hay bác sĩ nào phản hồi mẹ. |
| BOT data lookup (D-94) | Latest reply from {role} {name} ({date}): | Phản hồi gần nhất của {role} {name} ({date}): |
| BOT data lookup (D-94) | To do: {items}. | Việc cần làm: {items}. |
| BOT data lookup (D-94) | Follow-up visit: {when}. | Hẹn khám: {when}. |
| BOT data lookup (D-94) | You have sent {n} reports; {k} are being handled now. | Mẹ đã gửi {n} báo cáo; {k} báo cáo đang được xử lý. |
| BOT chat (D-95) | Your latest {metric} readings: {items}. | Các lần đo {metric} gần nhất của mẹ: {items}. |
| BOT chat (D-95) | Hello, Mom! I can answer general questions about pregnancy and read your data in this app. What would you like to ask? | Chào mẹ! Mình trả lời được các câu hỏi chung về thai kỳ và đọc dữ liệu của mẹ trong app. Mẹ muốn hỏi gì ạ? |
| BOT chat (D-95) | You're welcome, Mom! Ask me anytime. | Không có gì ạ! Mẹ cần gì cứ hỏi mình nhé. |
| BOT chat (D-95) | I am the pregnancy assistant of Mother & Baby 360. I answer general questions about pregnancy and read your data in this app; I do not diagnose and do not replace your doctor. | Mình là trợ lý thai sản của Mẹ & Bé 360. Mình trả lời câu hỏi chung về thai kỳ và đọc dữ liệu của mẹ trong app; mình không chẩn đoán và không thay thế bác sĩ. |
| BOT chat (D-95) | Goodbye, Mom! Take care of yourself and the baby. | Tạm biệt mẹ! Mẹ giữ gìn sức khỏe cho mình và bé nhé. |
| BOT chat (D-95) | Could you ask the whole question again, Mom? For example: “What was my last blood pressure?” | Mẹ hỏi lại đầy đủ giúp mình nhé? Ví dụ: “Huyết áp lần trước của em là bao nhiêu?” |
| BOT chat (D-95) | For prices, packages, insurance, addresses and opening hours of Thu Cuc Hospital, please see the TCI app or call {hotline}. | Giá khám, gói dịch vụ, bảo hiểm, địa chỉ và giờ làm việc của Bệnh viện Thu Cúc: mẹ xem trong app TCI hoặc gọi {hotline} nhé. |
| BOT help guide (D-111, proposed) | I can help in 3 ways: 1) answer general questions about pregnancy, nutrition, exercise, sleep and postpartum care; 2) read your data in this app: readings, visits, appointments, gestational week, diary and messages from your care team; 3) send a question about your own health to a nurse. I do not diagnose, prescribe or book appointments. | Mình giúp được mẹ 3 việc: 1) trả lời câu hỏi chung về thai kỳ, dinh dưỡng, vận động, giấc ngủ và chăm sóc sau sinh; 2) đọc dữ liệu của mẹ trong app: chỉ số, lần khám, lịch hẹn, tuần thai, nhật ký và tin nhắn của bác sĩ, y tá; 3) gửi câu hỏi về sức khỏe của chính mẹ cho y tá. Mình không chẩn đoán, không kê thuốc và không đặt lịch khám. |
| BOT help guide (D-111, proposed) | Here is what I can help with, Mom: | Mẹ có thể hỏi mình những việc sau: |
| BOT help guide (D-111, proposed) | Pregnancy questions | Hỏi đáp về thai kỳ |
| BOT help guide (D-111, proposed) | General knowledge on pregnancy, nutrition, exercise, sleep, breastfeeding and postpartum care. | Kiến thức chung về thai kỳ, dinh dưỡng, vận động, giấc ngủ, cho con bú và chăm sóc sau sinh. |
| BOT help guide (D-111, proposed) | How much water should I drink each day during pregnancy? | Mẹ bầu nên uống bao nhiêu nước mỗi ngày? |
| BOT help guide (D-111, proposed) | Your data in this app | Dữ liệu của mẹ trong app |
| BOT help guide (D-111, proposed) | I repeat what the app holds and do not assess it: readings, visits, appointments, gestational week, diary and messages from your doctor and nurse. | Mình nhắc lại đúng dữ liệu đang có trong app và không đánh giá: chỉ số, lần khám, lịch hẹn, tuần thai, nhật ký và tin nhắn của bác sĩ, y tá. |
| BOT help guide (D-111, proposed) | What was my last blood pressure? | Huyết áp lần gần nhất của tôi là bao nhiêu? |
| BOT help guide (D-111, proposed) | How has my weight changed this week? | Cân nặng của tôi tuần này thay đổi thế nào? |
| BOT help guide (D-111, proposed) | When is my next appointment? | Lịch khám tới của tôi là khi nào? |
| BOT help guide (D-111, proposed) | What is my due date? | Ngày dự sinh của tôi là khi nào? |
| BOT help guide (D-111, proposed) | What were the results of my last visit? | Kết quả lần khám gần nhất của tôi thế nào? |
| BOT help guide (D-111, proposed) | What instructions did my doctor give me? | Bác sĩ dặn tôi theo dõi gì? |
| BOT help guide (D-111, proposed) | Ask a nurse | Hỏi y tá |
| BOT help guide (D-111, proposed) | What can the chatbot do? | Chatbot giúp được gì? |
| BOT help guide (D-111, proposed) | When you ask about your own health or a symptom, I do not answer it myself: I offer to send your question to a nurse. | Khi mẹ hỏi về sức khỏe của chính mình hoặc một triệu chứng, mình không tự trả lời mà đề nghị gửi câu hỏi cho y tá. |
| BOT help guide (D-111, proposed) | I do not diagnose, prescribe medicine or book appointments; to book, use the TCI app. | Mình không chẩn đoán, không kê thuốc và không đặt lịch khám; mẹ đặt lịch trong app TCI nhé. |
| BOT help guide (D-111, proposed) | Tap a question to ask it, or type /help to see this guide again. | Chạm vào một câu hỏi để hỏi ngay, hoặc gõ /help để xem lại hướng dẫn này. |
| BOT help guide (D-111, proposed) | Type /help or ask “What can you do?” to see what you can ask. | Gõ /help hoặc hỏi “Bạn giúp được gì?” để xem mẹ có thể hỏi những gì. |
| CLI screens (D-79) | Nurse: {name} | Y tá: {name} |
| CLI screens (D-79) | change | đổi |
| CLI screens (D-79) | Sign in | Đăng nhập |
| CLI screens (D-79) | Staff member | Nhân viên y tế |
| CLI screens (D-79) | Staff come from the sample data; there is no staff sign-in yet. | Nhân viên lấy từ dữ liệu mẫu; chưa có đăng nhập cho nhân viên. |
| CLI screens (D-79) | Sort: Newest | Sắp xếp: Mới nhất |
| CLI screens (D-79) | Gestational age | Tuổi thai |
| CLI screens (D-79) | Case source | Nguồn ca |
| CLI screens (D-79) | Content | Nội dung |
| CLI screens (D-79) | Value | Giá trị |
| CLI screens (D-79) | Submitted at | Thời điểm gửi |
| CLI screens (D-79) | Status | Trạng thái |
| CLI screens (D-79) | Last visit | Lần khám gần nhất |
| CLI screens (D-79) | Medical history | Tiền sử |
| CLI screens (D-79) | Obstetric history (PARA) | Tiền sử sản khoa (PARA) |
| CLI screens (D-79) | Blood type | Nhóm máu |
| CLI screens (D-79) | Allergies | Dị ứng |
| CLI screens (D-79) | None | Không có |
| CLI screens (D-79) | Assigned {date} · Dr. {name} | Chỉ định {date} · BS. {name} |
| CLI screens (D-79) | No instructions. | Chưa có chỉ dẫn. |
| CLI screens (D-79) | Add / edit instruction | Thêm / sửa chỉ dẫn |
| CLI screens (D-79) | Doctor only | Chỉ bác sĩ |
| CLI screens (D-79) | Metric to monitor | Chỉ số cần theo dõi |
| CLI screens (D-79) | Note for the mother (how to measure, frequency) | Ghi chú cho mẹ (cách đo, tần suất) |
| CLI screens (D-79) | Enter a note… | Nhập ghi chú… |
| CLI screens (D-79) | Above-threshold guidance (shown on S-028 when a report is above threshold) | Hướng dẫn khi vượt ngưỡng (hiện trên S-028 khi báo cáo vượt ngưỡng) |
| CLI screens (D-79) | Choose a guidance template | Chọn mẫu hướng dẫn |
| CLI screens (D-79) | Add custom text for this mother (optional)… | Thêm nội dung riêng cho mẹ này (không bắt buộc)… |
| CLI screens (D-79) | You can choose only a template, only custom text, or both. If there is nothing, S-028 uses the hospital's default template. | Có thể chọn chỉ mẫu, chỉ nội dung riêng, hoặc cả hai. Nếu không có gì, S-028 dùng mẫu mặc định của bệnh viện. |
| CLI screens (D-79) | Report {code} | Báo cáo {code} |
| CLI screens (D-79) | Source | Nguồn |
| CLI screens (D-79) | Chatbot question | Câu hỏi chatbot |
| CLI screens (D-79) | Source: Chatbot · whole conversation | Nguồn: Chatbot · toàn bộ hội thoại |
| CLI screens (D-79) | Responses sent | Phản hồi đã gửi |
| CLI screens (D-79) | Send guidance to the mother | Gửi hướng dẫn cho mẹ |
| CLI screens (D-79) | Or write / edit the text… | Hoặc viết / sửa nội dung… |
| CLI screens (08/12/2026) | The mother will see this guidance when she opens the report in “My reports” in her app. After sending, the case keeps its current status. | Mẹ sẽ xem hướng dẫn này khi mở báo cáo trong mục “Báo cáo của tôi” trên app. Gửi xong, ca vẫn giữ trạng thái hiện tại. |
| CLI screens (08/12/2026) | The mother reads and follows exactly what you write, so check it carefully before sending. | Mẹ sẽ đọc và làm theo đúng những gì bạn viết, nên hãy kiểm tra kỹ trước khi gửi. |
| CLI screens (08/12/2026) | Each line starting with “- ” shows as a task for the mother. A line “Follow-up visit: dd/mm/yyyy · HH:mm” shows as her follow-up visit. | Mỗi dòng bắt đầu bằng “- ” sẽ hiện thành một việc mẹ cần làm. Dòng “Hẹn khám: dd/mm/yyyy · HH:mm” sẽ hiện thành lịch tái khám của mẹ. |
| CLI screens (D-79) | Metric history — {metric} | Lịch sử chỉ số — {metric} |
| CLI screens (D-79) | Latest visit | Lần khám gần nhất |
| CLI screens (D-79) | Visit history | Lịch sử khám |
| CLI screens (D-79) | Conclusion: | Kết luận: |
| CLI screens (D-79) | No visit yet. | Chưa có lần khám. |
| Visit type (seed, D-79) | Routine antenatal check-up | Khám thai định kỳ |
| Visit type (seed, D-79) | Anomaly scan | Siêu âm hình thái |
| UI package (D-80) | App name | Mẹ & Bé 360 |
| UI package (D-80) | With you through pregnancy | Đồng hành suốt thai kỳ |
| UI package (D-80) | Timeline | Thai kỳ |
| UI package (D-80) | From doctor | Thông báo |
| UI package (D-80) | Notices from your doctor | Thông báo |
| UI package (D-80) | See the status of each report | Xem trạng thái từng báo cáo |
| UI package (D-80) | days to go | ngày nữa |
| UI package (D-80) | Week {n} + {d} days | Tuần {n} + {d} ngày |
| UI package (D-80) | Report metric / symptom | Báo cáo chỉ số / triệu chứng |
| S-008 first-visit hint | You can submit a metric or report a symptom here. | Mẹ có thể gửi chỉ số hoặc báo triệu chứng tại đây |
| S-008 first-visit hint | Got it | Đã hiểu |
| UI package (D-80) | You have {n} new notices | Mẹ có {n} thông báo mới |
| UI package (D-80) | My metrics | Chỉ số của mẹ |
| UI package (D-80) | Note a feeling or a photo of your bump | Ghi lại cảm xúc hay một tấm ảnh bụng bầu |
| UI package (D-80) | Write | Viết |
| UI package (D-80) | Fill in what you have, not all 4 are needed. These metrics are not checked against a threshold. | Nhập chỉ số nào có thì điền, không cần đủ cả 4. Các chỉ số này không xét ngưỡng. |
| UI package (D-80) | The metrics your doctor asked you to measure at home. | Các chỉ số bác sĩ dặn mẹ đo tại nhà. |
| UI package (D-80) | Systolic | Tâm thu |
| UI package (D-80) | Diastolic | Tâm trương |
| UI package (D-80) | Accompanying symptoms | Triệu chứng kèm theo |
| UI package (D-80) | (select multiple) | (chọn nhiều) |
| UI package (D-80) | (optional) | (không bắt buộc) |
| UI package (D-80) | What else should clinical staff know? | Mẹ muốn nhân viên y tế biết thêm điều gì? |
| UI package (D-80) | Clinical staff view and respond under | Nhân viên y tế xem và phản hồi ở mục |
| UI package (D-80) | Your visits and diary, week by week. | Ngày khám và nhật ký của mẹ, theo từng tuần. |
| UI package (D-80) | Visit day | Ngày khám |
| UI package (D-80) | Has diary | Có nhật ký |
| UI package (D-80) | Today | Hôm nay |
| UI package (D-80) | No diary yet | Chưa có nhật ký |
| UI package (D-80) | This week | Trong tuần này |
| UI package (D-80) | {n} indicators | {n} chỉ số |
| UI package (D-80) | Indicators | Chỉ số |
| UI package (D-80) | Your diary | Nhật ký của mẹ |
| UI package (D-80) | No diary entry this day. | Ngày này chưa có nhật ký. |
| UI package (D-80) | Mon | T2 |
| UI package (D-80) | Tue | T3 |
| UI package (D-80) | Wed | T4 |
| UI package (D-80) | Thu | T5 |
| UI package (D-80) | Fri | T6 |
| UI package (D-80) | Sat | T7 |
| UI package (D-80) | Sun | CN |
| UI package (D-80) | Monday | Thứ Hai |
| UI package (D-80) | Tuesday | Thứ Ba |
| UI package (D-80) | Wednesday | Thứ Tư |
| UI package (D-80) | Thursday | Thứ Năm |
| UI package (D-80) | Friday | Thứ Sáu |
| UI package (D-80) | Saturday | Thứ Bảy |
| UI package (D-80) | Sunday | Chủ Nhật |
| UI package (D-80) | How do you feel today? | Hôm nay mẹ cảm thấy thế nào? |
| UI package (D-80) | When the baby kicked, something tasty, or a note for your baby… | Con đạp lúc nào, mẹ ăn gì ngon, hay một lời nhắn gửi con… |
| UI package (D-80) | Photos | Ảnh |
| UI package (D-80) | JPG or PNG, up to 5 photos, 10 MB each. | JPG hoặc PNG, tối đa 5 ảnh, mỗi ảnh 10 MB. |
| UI package (D-80) | Full name, phone number | Họ tên, số điện thoại |
| UI package (D-80) | Date of birth, sex | Ngày sinh, giới tính |
| UI package (D-80) | Height | Chiều cao |
| UI package (D-80) | Your TCI account could not be verified. Go back to the TCI app and open Mother & Baby 360 again from its home screen. | Không xác thực được tài khoản TCI. Mẹ hãy quay lại app TCI và mở lại Mẹ & Bé 360 từ màn chủ. |
| UI package (D-80) | Shown when the TCI identity cannot be verified (demo link). | Hiện khi không xác thực được danh tính TCI (link demo). |
| UI package (D-80) | Offers | Ưu đãi |
| UI package (D-80) | Book | Đặt lịch |
| TCI host app tab bar, not the sub-app (D-80; the sub-app tab is "Hồ sơ") | Personal tab | Cá nhân |
| UI package (D-80) | [TCI app banner] | [Banner của app TCI] |
| UI package (D-80) | Medical records | Hồ sơ khám |
| UI package (D-80) | Voucher | Voucher |
| UI package (D-80) | Services | Dịch vụ |
| UI package (D-80) | New | Mới |
| UI package (D-80) | Open | Mở |
| UI package (D-80) | Symptom | Triệu chứng |
| ACC screens (specs/009, D-80) | Pregnancy | THAI KỲ |
| ACC screens (specs/009, D-80) | Last menstrual period | Kỳ kinh cuối |
| ACC screens (specs/009, D-80) | Gestational age now | Tuổi thai hiện tại |
| ACC screens (specs/009, D-80) | {w} weeks {d} days | {w} tuần {d} ngày |
| ACC screens (specs/009, D-80) | Monitor at home, as your doctor asked | Bác sĩ dặn theo dõi tại nhà |
| ACC screens (specs/009, D-80) | See the instructions | Xem chỉ dẫn |
| ACC screens (specs/009, D-80) | None yet | Chưa có |
| ACC screens (specs/009, D-80) | Data & privacy | Dữ liệu & quyền riêng tư |
| ACC screens (specs/009, D-80) | Data sharing consent | Đồng ý chia sẻ dữ liệu |
| ACC screens (specs/009, D-80) | Agreed | Đã đồng ý |
| ACC screens (specs/009, D-80) | Not agreed | Chưa đồng ý |
| ACC screens (specs/009, D-80) | On | Bật |
| ACC screens (specs/009, D-80) | Off | Tắt |
| ACC screens (specs/009, D-80) | Hospital record link | Liên kết hồ sơ bệnh viện |
| ACC screens (specs/009, D-80) | Linked on | Liên kết ngày |
| ACC screens (specs/009, D-80) | Requested on | Yêu cầu ngày |
| ACC screens (specs/009, D-80) | Facility | Cơ sở |
| ACC screens (specs/009, D-80) | Link request awaiting hospital confirmation | Yêu cầu liên kết đang chờ bệnh viện xác nhận |
| ACC screens (specs/009, D-80) | Data used in Mother & Baby 360: results of prenatal visits, due date set by the hospital. | Dữ liệu dùng trong Mẹ & Bé 360: kết quả các lần khám thai, ngày dự sinh do bệnh viện xác định. |
| ACC screens (specs/009, D-80) | Support — TCI app ↗ | Hỗ trợ — App TCI ↗ |
| ACC screens (specs/009, D-80) | Edit › | Sửa › |
| ACC screens (specs/009, D-80) | Record no. {code} • TCI account | Tài khoản TCI · Mã hồ sơ {code} |
| ACC screens (specs/009, D-80) | From your TCI account – edit in the TCI app | Lấy từ tài khoản TCI, không sửa được ở đây |
| ACC screens (specs/009, D-80) | Locked because the hospital record is linked | Đã khoá vì hồ sơ bệnh viện đã liên kết |
| ACC screens (specs/009, D-80) | Hospital record | Hồ sơ bệnh viện |
| ACC screens (specs/009, D-80) | When clinical staff view or respond to your report | Luôn bật để mẹ không bỏ lỡ phản hồi của nhân viên y tế |
| ACC screens (specs/009, D-80) | When results from a new visit are available | Khi bệnh viện cập nhật kết quả lần khám |
| ACC screens (specs/009, D-80) | Reminders to report the metrics your doctor assigned | Nhắc đo và báo cáo chỉ số bác sĩ dặn |
| ACC screens (specs/009, D-80) | Notifications are sent via the TCI app. | Thông báo được gửi qua app TCI. |
| ACC screens (specs/009, D-80) | This setting cannot be changed. | Không đổi được cài đặt này. |
| ACC screens (specs/009, D-80) | {n} unread notifications | {n} thông báo chưa đọc |
| ACC screens (specs/009, D-80) | Read | Đã đọc |
| ACC screens (specs/009, D-80) | New notice | Mới |
| ACC screens (specs/009, D-80) | Unread | Chưa đọc |
| ACC screens (specs/009, D-80) | You can read notifications here. To send an update to your care team, select | Mẹ xem thông báo ở đây nhé. Để gửi thông tin cho nhân viên y tế, mẹ chọn |
| ACC screens (specs/009, D-80) | New visit results available | Có kết quả khám mới |
| ACC screens (specs/009, D-80) | Appointment reminder | Nhắc lịch hẹn |
| ACC screens (specs/009, D-80) | Reminder: measure and report {metric} | Nhắc đo và báo cáo {metric} |
| ACC screens (specs/009, D-80) | Your question has been sent to a nurse | Câu hỏi của mẹ đã được chuyển cho y tá |
| ACC screens (specs/009, D-80) | Your {what} has been sent to clinical staff | {what} của mẹ đã được gửi tới nhân viên y tế |
| ACC screens (specs/009, D-80) | {actor} responded to your {what} | {actor} đã phản hồi {what} của mẹ |
| ACC screens (specs/009, D-80) | Your {what} is {status} | {what} của mẹ: {status} |
| ACC screens (specs/009, D-80) | {metric} report | Báo cáo {metric} |
| ACC screens (specs/009, D-80) | question | câu hỏi |
| ACC screens (specs/009, D-80) | Report {code} resolved | Báo cáo {code} đã xử lý |
| ACC screens (specs/009, D-80) | Report {code} escalated to a doctor | Báo cáo {code} đã chuyển bác sĩ |
| ACC screens (specs/009, D-80) | Your report has been received | Đã nhận báo cáo của mẹ |
| ACC screens (specs/009, D-80) | Your report has been viewed | Báo cáo của mẹ đã được xem |
| ACC screens (specs/009, D-80) | Routine antenatal check-up {date} | Khám thai định kỳ {date} |
| HLT screens (specs/010, D-80) | Metric | Chỉ số |
| HLT screens (specs/010, D-80) | From date | Từ ngày |
| HLT screens (specs/010, D-80) | To date | Đến ngày |
| HLT screens (specs/010, D-80) | Average | Trung bình |
| HLT screens (specs/010, D-80) | Lowest | Thấp nhất |
| HLT screens (review of PR #18, Ánh) | Lowest and highest are taken for systolic and diastolic separately, so they can come from two different readings. | Thấp nhất và cao nhất tính riêng cho tâm thu và tâm trương, nên có thể lấy từ hai lần đo khác nhau. |
| HLT screens (specs/010, D-80) | Highest | Cao nhất |
| HLT screens (specs/010, D-80) | Threshold {value} | Ngưỡng {value} |
| HLT screens (specs/010, D-80) | Reference range {value} | Tham chiếu {value} |
| HLT screens (specs/010, D-80) | No data for this period. | Không có dữ liệu trong khoảng này. |
| HLT screens (specs/010, D-80) | The start date must not be after the end date. | Từ ngày không được sau Đến ngày. |
| HLT screens (specs/010, D-80) | Latest | Lần gần nhất |
| HLT screens (specs/010, D-80) | Assigned {date} | chỉ định {date} |
| TML screens (specs/011, D-80) | Weeks {a} – {b} | Tuần {a} – tuần {b} |
| TML screens (specs/011, D-80) | weeks {a} – {b} | tuần {a} – {b} |
| TML screens (specs/011, D-80) | You are in week {n} | mẹ đang ở tuần {n} |
| TML screens (specs/011, D-80) | visits | lần khám |
| TML screens (specs/011, D-80) | diary entries | nhật ký |
| TML screens (specs/011, D-80) | photos | ảnh |
| TML screens (specs/011, D-80) | {n} visits | {n} lần khám |
| TML screens (specs/011, D-80) | Not reached yet | Chưa đến giai đoạn này |
| TML screens (specs/011, D-80) | Nothing to show for this stage yet. | Giai đoạn này chưa có gì để hiển thị. |
| TML screens (specs/011, D-80) | Nothing to export yet. | Chưa có gì để xuất. |
| TML screens (specs/011, D-80) | Past | Đã qua |
| TML screens (specs/011, D-80) | Current | Hiện tại |
| TML screens (specs/011, D-80) | To come | Sắp tới |
| TML screens (specs/011, D-80) | The print sheet opens: choose Save as PDF. Nothing is stored. | Trang in sẽ mở ra: mẹ chọn Lưu thành PDF. Hệ thống không lưu gì. |
| TML screens (specs/011, D-80) | Export keepsake album (PDF) | Xuất album kỷ niệm (PDF) |
| Mother app v1.0.0 (D-81) | + Enter metrics | + Nhập chỉ số |
| Mother app v1.0.0 (D-81) | Antenatal check-up process | Quy trình khám thai |
| Mother app v1.0.0 (D-81) | Call the emergency hotline | Gọi hotline bệnh viện |
| Mother app v1.0.0 (D-81) | Call the hospital | Gọi bệnh viện |
| Mother app v1.0.0 (D-81) | Clinical staff will view your report. If your symptoms get worse, go to the nearest hospital. | Nhân viên y tế sẽ xem báo cáo của mẹ. Nếu triệu chứng nặng hơn, mẹ đến bệnh viện gần nhất nhé. |
| Mother app v1.0.0 (D-81) | Clinical web (doctor, nurse) | Web nhân viên y tế (bác sĩ, y tá) |
| Mother app v1.0.0 (D-81) | Complete antenatal care at Thu Cuc | Khám thai trọn gói tại Thu Cúc |
| Mother app v1.0.0 (D-81) | Customer guide | Hướng dẫn khách hàng |
| Mother app v1.0.0 (D-81) | DOCTOR'S COMMENT | BÁC SĨ NHẬN XÉT |
| Mother app v1.0.0 (D-81) | NURSE'S COMMENT | Y TÁ NHẬN XÉT |
| Mother app v1.0.0 (D-81) | Date of first antenatal check-up | Ngày khám thai đầu tiên |
| Mother app v1.0.0 (D-81) | Getting ready for birth | Chuẩn bị đi sinh |
| Mother app v1.0.0 (D-81) | Highlights | Kỷ niệm nổi bật |
| Mother app v1.0.0 (D-81) | Week by week | Xem theo từng tuần |
| Mother app v1.0.0 (D-81) | Mother & Baby 360 will use the following information from the TCI app, with no need to sign in again: | Mẹ & Bé 360 dùng các thông tin sau từ app TCI, mẹ không cần đăng nhập lại. |
| Mother app v1.0.0 (D-81) | Next appointment | Lịch khám kế tiếp |
| Proposed S-106 | Appointment schedule | Lịch khám |
| Proposed Home empty state | No upcoming appointment | Chưa có lịch khám sắp tới |
| Proposed Home empty state | Latest visit | Lần khám gần nhất |
| Proposed Home empty state | No visits appointment context | Mẹ chưa có lần khám nào. Lịch và lịch sử khám sẽ hiện ở đây. |
| Proposed Home empty state | Book appointment in TCI | Đặt lịch khám, mở ứng dụng TCI |
| Mother app v1.0.0 (D-81) | Sample data: everyone here is invented, and the medical wording is waiting for hospital review. | Dữ liệu mẫu: mọi tên người đều là giả, nội dung y khoa đang chờ bệnh viện duyệt. |
| Mother app v1.0.0 (D-81) | See the timeline | Xem dòng thời gian |
| Mother app v1.0.0 (D-81) | Take / choose photo | Chụp / chọn ảnh |
| Mother app v1.0.0 (D-81) | Tell Mother & Baby 360 your pregnancy date so it can work out your week. | Cho Mẹ & Bé 360 biết mốc thai kỳ để tính tuần thai cho mẹ. |
| Responsive web view (29/11/2026) | The mother's app, embedded in the TCI app. The page fits any screen: full screen on a phone, one column on a computer. | App dành cho mẹ, nhúng trong app TCI. Trang tự vừa mọi màn hình: toàn màn hình trên điện thoại, một cột trên máy tính. |
| Responsive web view (29/11/2026) | Hide this panel | Ẩn bảng này |
| Responsive web view (29/11/2026) | Show the demo panel | Hiện bảng demo |
| Mother app v1.0.0 (D-81) | The nurse will view your question and respond under From doctor. If it gets worse, call the emergency hotline, do not wait. | Y tá sẽ xem câu hỏi và phản hồi ở mục Thông báo. Nếu nặng hơn, mẹ gọi cấp cứu ngay, đừng chờ. |
| Mother app v1.0.0 (D-81) | This needs a medical assessment. Please do not wait. | Dấu hiệu này cần nhân viên y tế đánh giá. Mẹ đừng chờ đợi. |
| Mother app v1.0.0 (D-81) | Ultrasound image sent by the hospital · tap to enlarge | Ảnh siêu âm do bệnh viện gửi · chạm để phóng to |
| Mother app v1.0.0 (D-81) | Ultrasound images are attached to the visit day by the hospital. | Ảnh siêu âm do bệnh viện tự gắn vào ngày khám. |
| Mother app v1.0.0 (D-81) | Understood | Mẹ đã hiểu |
| Mother app v1.0.0 (D-81) | WHAT YOU NEED TO DO | MẸ CẦN LÀM |
| Mother app v1.0.0 (D-81) | WHAT YOU REPORTED | MẸ ĐÃ BÁO |
| Mother app v1.0.0 (D-81) | With: | Kèm: |
| Mother app v1.0.0 (D-81) | You chose: {choice} | Mẹ đã chọn: {choice} |
| Mother app v1.0.0 (D-81) | You need to be checked right away | Mẹ cần được kiểm tra ngay |
| Mother app v1.0.0 (D-81) | You will return to the TCI app. Your data stays saved, and you do not need to sign in next time. | Mẹ sẽ quay lại app TCI. Dữ liệu đã lưu vẫn được giữ, lần sau mở lại không cần đăng nhập. |
| Mother app v1.0.0 (D-81) | Your doctor sent {n} notice | Bác sĩ vừa gửi {n} thông báo |
| Mother app v1.0.0 (D-81) | Your doctor booked an earlier visit | Bác sĩ hẹn khám sớm |
| Mother app v1.0.0 (D-81) | Your report will be sent to clinical staff. | Báo cáo sẽ được gửi tới nhân viên y tế. |
| Mother app v1.0.0 (D-81) | has diary | có nhật ký |
| Mother app v1.0.0 (D-81) | today | hôm nay |
| Mother app v1.0.0 (D-81) | with this chat | kèm đoạn chat |
| Mother app v1.0.0 (D-81) | {n} days left | Còn {n} ngày |
| Mother app v1.0.0 (D-81) | Appointment reminders | Nhắc lịch hẹn |
| Mother app v1.0.0 (D-81) | One day before your visit | Trước buổi khám 1 ngày |
| Mother app v1.0.0 (D-81) | Follow your pregnancy with Thu Cuc doctors | Theo dõi thai kỳ cùng bác sĩ Thu Cúc |
| Mother app v1.0.0 (D-81) | Visit results update on their own. Report a metric or symptom and clinical staff will view and respond. | Kết quả mỗi lần khám tự cập nhật về app. Mẹ báo chỉ số hoặc triệu chứng, nhân viên y tế sẽ xem và phản hồi. |
| Mother app v1.0.0 (D-81) | Keep every moment of your pregnancy | Lưu lại từng khoảnh khắc thai kỳ |
| Mother app v1.0.0 (D-81) | Your visits, ultrasound images and diary, week by week, ready to keep as an album. | Lần khám, ảnh siêu âm và nhật ký theo từng tuần, sẵn sàng giữ lại thành album. |
| Mother app v1.0.0 (D-81) | Answers whenever you need them | Có câu trả lời khi mẹ cần |
| Mother app v1.0.0 (D-81) | Ask the chatbot general questions about pregnancy. For anything about your own health, it passes you to a nurse. | Mẹ hỏi chatbot những điều chung về thai kỳ. Điều gì liên quan đến sức khỏe của riêng mẹ, chatbot sẽ chuyển cho y tá. |
| Mother app v1.0.0 (D-81) | Trouble sleeping during pregnancy | Mất ngủ khi mang thai |
| Mother app v1.0.0 (D-81) | Should I exercise? | Có nên tập thể dục? |
| Mother app v1.0.0 (D-81) | Leg cramps | Chuột rút chân |
| Mother app v1.0.0 (D-81) | Visits this week | Lần khám trong tuần |
| Review fixes 06/11/2026 (D-81) | Enter a number greater than 0. | Hãy nhập một số lớn hơn 0. |
| Review fixes 06/11/2026 (D-81) | e.g. {value} | VD: {value} |
| Review fixes 06/11/2026 (D-81) | Doctor asked to monitor | Bác sĩ dặn theo dõi |
| Review fixes 06/11/2026 (D-81) | {h} h {m} min | {h} giờ {m} phút |
| Review fixes 06/11/2026 (D-81) | {h} h | {h} giờ |
| Review fixes 06/11/2026 (D-81) | Appointments | Lịch hẹn |
| Review fixes 06/11/2026 (D-81) | Chatbot: {engine} | Chatbot: {engine} |
| Clinical dashboard (D-85) | Overview | Tổng quan |
| Clinical dashboard (D-85) | Case board | Bảng xử lý |
| Clinical dashboard (D-85) | Case list | Danh sách ca |
| Clinical dashboard (D-85) | All sources | Mọi nguồn |
| Clinical dashboard (D-85) | Received from | Nhận từ ngày |
| Clinical dashboard (D-85) | to | đến |
| Clinical dashboard (D-85) | Apply | Áp dụng |
| Clinical dashboard (D-85) | Reset | Đặt lại |
| Clinical dashboard (D-85) | Cases sent by mothers and how far each one has been handled. | Các ca mẹ gửi và tiến độ xử lý từng ca. |
| Clinical dashboard (D-85) | Updated {time} | Cập nhật {time} |
| Clinical dashboard (D-85) | Refresh | Làm mới |
| Clinical dashboard (D-85) | {n} cases in this view | {n} ca trong phạm vi đang xem |
| Clinical dashboard (D-85) | Open cases | Ca đang mở |
| Clinical dashboard (D-85) | From sent to resolved | Từ lúc gửi đến khi xử lý xong |
| Clinical dashboard (D-85) | Waiting longest: {d}d {h}h | Chờ lâu nhất: {d} ngày {h} giờ |
| Clinical dashboard (D-85) | Waiting longest: {h}h {m}m | Chờ lâu nhất: {h} giờ {m} phút |
| Clinical dashboard (D-85) | Nothing waiting | Không có ca nào đang chờ |
| Clinical dashboard (D-85) | Above threshold, open | Vượt ngưỡng, đang mở |
| Clinical dashboard (D-85) | Thresholds from THRESHOLD_RULE | Ngưỡng theo bảng THRESHOLD_RULE |
| Clinical dashboard (D-85) | {n} assigned to me | {n} ca giao cho tôi |
| Clinical dashboard (D-85) | Waiting for a doctor's decision | Đang chờ bác sĩ quyết định |
| Clinical dashboard (D-85) | Where cases stand | Tình trạng xử lý |
| Clinical dashboard (D-85) | Current status · same columns as the case board | Trạng thái hiện tại · cùng các cột của Bảng xử lý |
| Clinical dashboard (D-85) | Needs attention | Cần chú ý |
| Clinical dashboard (D-85) | Open the board | Mở bảng xử lý |
| Clinical dashboard (D-85) | {n} open cases flagged · a case can be in more than one group | {n} ca đang mở cần chú ý · một ca có thể thuộc nhiều nhóm |
| Clinical dashboard (D-85) | Above threshold, not viewed | Vượt ngưỡng, chưa xem |
| Clinical dashboard (D-85) | Alarm symptoms | Có triệu chứng báo động |
| Clinical dashboard (D-85) | No response sent yet | Chưa gửi phản hồi |
| Clinical dashboard (D-85) | Escalated, waiting for the doctor | Đã chuyển, chờ bác sĩ trả lời |
| Clinical dashboard (D-85) | From the chatbot | Từ chatbot |
| Clinical dashboard (D-85) | Handle next | Cần xử lý tiếp |
| Clinical dashboard (D-85) | See all cases | Xem tất cả ca |
| Clinical dashboard (D-85) | Not viewed first, above threshold first, then the oldest | Ưu tiên chưa xem, vượt ngưỡng, rồi ca chờ lâu nhất |
| Clinical dashboard (D-85) | No open cases. | Không có ca đang mở. |
| Clinical dashboard (D-85) | By source | Theo nguồn |
| Clinical dashboard (D-85) | Open cases: oldest on top. Tap a card to open the case. | Ca đang mở: ca chờ lâu nhất ở trên cùng. Bấm vào thẻ để mở ca. |
| Clinical dashboard (D-85) | CASE STATUS | TRẠNG THÁI CA |
| Clinical dashboard (D-85) | A nurse checks the report first | Y tá xem báo cáo trước |
| Clinical dashboard (D-85) | A nurse is handling it | Y tá đang xử lý |
| Clinical dashboard (D-85) | Waiting for the doctor | Chờ bác sĩ |
| Clinical dashboard (D-85) | Closed by a nurse or a doctor | Y tá hoặc bác sĩ đã đóng ca |
| Clinical dashboard (D-85) | No cases. | Không có ca nào. |
| Clinical dashboard (D-85) | {n} more | Còn {n} ca |
| Clinical dashboard (D-85) | Nurse handling | Y tá xử lý |
| Clinical dashboard (D-85) | waiting {d}d {h}h | chờ {d} ngày {h} giờ |
| Clinical dashboard (D-85) | waiting {h}h {m}m | chờ {h} giờ {m} phút |
| Clinical dashboard (D-85) | Showing: {group} | Đang lọc: {group} |
| Clinical dashboard (D-85) | Show all | Bỏ lọc |
| Notification wording (review 10/11/2026; stored demo title) | Về báo cáo thai máy giảm | Về báo cáo cử động thai giảm |
| Notification filter dropdown (10/11/2026) | Notification type | Loại thông báo |
| Notification filter dropdown (10/11/2026) | Filter | Lọc |
| Notification dropdown review (11/11/2026) | All notifications | Tất cả thông báo |
| Notifications as a list (D-217) | All types | Mọi loại |
| Instruction card below report responses (18/11/2026) | Current monitoring instructions | Chỉ dẫn theo dõi đang áp dụng |
| Clinical notifications (D-109) | Cases waiting for a first look. | Ca đang chờ xem lần đầu. |
| Clinical notifications (D-109) | Cases a nurse escalated to you. | Ca y tá đã chuyển cho bạn. |
| Clinical notifications (D-109) | {n} waiting | {n} ca đang chờ |
| Clinical notifications (D-109) | Shown while the case is open · nothing is marked as read | Hiện khi ca còn mở · không có trạng thái đã đọc |
| Clinical notifications (D-109) | Escalated by Nurse {name} · {time} | Y tá {name} chuyển · {time} |
| Clinical notifications (D-109) | Escalated {time} | Đã chuyển {time} |
| Clinical notifications (D-109) | Sent {time} | Mẹ gửi {time} |
| Clinical notifications (D-109) | No notifications. | Không có thông báo nào. |
| Nurse permissions (D-98, D-99) | Only a doctor can close this case: the value is above threshold. Escalate it to the doctor. | Chỉ bác sĩ mới được đóng ca này: chỉ số vượt ngưỡng. Hãy chuyển ca cho bác sĩ. |
| Nurse permissions (D-98, D-99) | Only a doctor can close this case: the chatbot marked this question as a danger sign. Escalate it to the doctor. | Chỉ bác sĩ mới được đóng ca này: chatbot đã đánh dấu câu hỏi là dấu hiệu nguy hiểm. Hãy chuyển ca cho bác sĩ. |
| Case routing (D-96, D-97) | Will be sent to: Dr. {name} | Sẽ gửi tới: BS. {name} |
| Case routing (D-96, D-97) | Will be sent to the doctor on duty · Responsible doctor: Dr. {name} (Away) | Sẽ gửi tới bác sĩ đang trực · Bác sĩ phụ trách: BS. {name} (Vắng) |
| Case routing (D-96, D-97) | Will be sent to: Dr. {name} · Doctor availability unknown | Sẽ gửi tới: BS. {name} · Chưa rõ bác sĩ có mặt hay không |
| Case routing (D-96, D-97) | No doctor available: the case is visible to all doctors | Không có bác sĩ nào nhận: ca này hiện với tất cả bác sĩ |
| Case routing (D-96, D-97) | This mother is not in your care (spec-CLI BR-010) | Mẹ này không thuộc danh sách bạn phụ trách |
| Nurse / doctor screens (D-103 – D-105) | Sort | Sắp xếp |
| Nurse / doctor screens (D-103 – D-105) | Sort: Priority | Sắp xếp: Ưu tiên |
| Nurse / doctor screens (D-103 – D-105) | Waiting | Chờ bao lâu |
| Nurse / doctor screens (D-103 – D-105) | {m} min | {m} phút |
| Nurse / doctor screens (D-103 – D-105) | Responsible doctor | Bác sĩ phụ trách |
| Nurse / doctor screens (D-103 – D-105) | No responsible doctor | Chưa có bác sĩ phụ trách |
| Nurse / doctor screens (D-103 – D-105) | Available | Có mặt |
| Nurse / doctor screens (D-103 – D-105) | Away | Vắng |
| Nurse / doctor screens (D-103 – D-105) | Covering | Trực thay |
| Nurse / doctor screens (D-103 – D-105) | This case was routed to you as the doctor on duty — the responsible doctor, Dr. {name}, is Away. | Ca này được chuyển cho bạn vì bạn là bác sĩ đang trực — bác sĩ phụ trách, BS. {name}, đang vắng. |
| Nurse / doctor screens (D-103 – D-105) | This case must be escalated to a doctor | Ca này phải chuyển cho bác sĩ |
| Nurse / doctor screens (D-103 – D-105) | Do not advise on medicines, vitamins or herbal products that no doctor prescribed. Use the safe template and escalate to the doctor. | Không tư vấn về thuốc, vitamin hay thảo dược mà bác sĩ chưa kê. Hãy dùng mẫu an toàn và chuyển ca cho bác sĩ. |
| Nurse / doctor screens (D-103 – D-105) | Other open cases of this mother: {n} | Mẹ này còn {n} ca đang mở khác |
| Nurse / doctor screens (D-103 – D-105) | Open case | Mở ca |
| Nurse / doctor screens (D-103 – D-105) | Red: above threshold, alarm symptoms | Đỏ: vượt ngưỡng, có triệu chứng báo động |
| Nurse / doctor screens (D-103 – D-105) | Amber: waiting for the nurse | Vàng: đang chờ y tá xử lý |
| Nurse / doctor screens (D-103 – D-105) | Blue: waiting for the doctor | Xanh dương: chờ bác sĩ |
| Nurse / doctor screens (D-103 – D-105) | Green: done | Xanh lá: đã xong |
| Language settings (proposed D-110) | Language | Ngôn ngữ |
| Language settings (proposed D-110) | Display language | Ngôn ngữ hiển thị |
| Language settings (proposed D-110) | English | Tiếng Anh |
| Language settings (proposed D-110) | Vietnamese | Tiếng Việt |
| Language settings (proposed D-110) | Switch language to {language} | Chuyển ngôn ngữ sang {language} |
| Measures (proposed D-113) | Measures | Chỉ số |
| Measures (proposed D-113) | How well the app works for mothers and the care team. Counts, shares and times only; no mother is named. | Ứng dụng đang giúp mẹ và đội chăm sóc tốt đến đâu. Chỉ có số đếm, tỷ lệ và thời gian; không nêu tên mẹ nào. |
| Measures (proposed D-113) | Period | Khoảng thời gian |
| Measures (proposed D-113) | Last 7 days | 7 ngày qua |
| Measures (proposed D-113) | Last 30 days | 30 ngày qua |
| Measures (proposed D-113) | All data | Toàn bộ dữ liệu |
| Measures (proposed D-113) | Answered within {m} min | Được phản hồi trong {m} phút |
| Measures (proposed D-113) | Above-threshold cases with a staff response within {m} min (ALR SC-001) · {a} of {b} | Ca vượt ngưỡng có nhân viên phản hồi trong {m} phút (ALR SC-001) · {a}/{b} |
| Measures (proposed D-113) | Late, still without a response | Quá hạn, chưa có phản hồi |
| Measures (proposed D-113) | Above-threshold cases waiting more than {m} min | Ca vượt ngưỡng đã chờ quá {m} phút |
| Measures (proposed D-113) | Nurse offer accepted | Mẹ đồng ý chuyển y tá |
| Measures (proposed D-113) | {a} of {b} | {a}/{b} |
| Measures (proposed D-113) | Set up after agreeing | Thiết lập xong sau khi đồng ý |
| Measures (proposed D-113) | Care team | Đội chăm sóc |
| Measures (proposed D-113) | Cases opened | Ca đã mở |
| Measures (proposed D-113) | Time to answer | Thời gian phản hồi |
| Measures (proposed D-113) | Typical (p50) | Thông thường (p50) |
| Measures (proposed D-113) | Slowest 1 in 20 (p95) | Chậm nhất 1/20 ca (p95) |
| Measures (proposed D-113) | Above-threshold cases: first response | Ca vượt ngưỡng: phản hồi đầu tiên |
| Measures (proposed D-113) | All cases: first response | Mọi ca: phản hồi đầu tiên |
| Measures (proposed D-113) | All cases: first opened by staff | Mọi ca: nhân viên mở lần đầu |
| Measures (proposed D-113) | Questions | Câu hỏi |
| Measures (proposed D-113) | General answer | Trả lời kiến thức chung |
| Measures (proposed D-113) | Data in the app | Dữ liệu trong app |
| Measures (proposed D-113) | Nurse offer | Đề nghị chuyển y tá |
| Measures (proposed D-113) | Out of scope | Ngoài phạm vi |
| Measures (proposed D-113) | Greetings and help | Chào hỏi, trợ giúp |
| Measures (proposed D-113) | Hospital information | Thông tin bệnh viện |
| Measures (proposed D-113) | Answered by the chatbot | Chatbot tự trả lời |
| Measures (proposed D-113) | Declined as out of scope | Từ chối vì ngoài phạm vi |
| Measures (proposed D-113) | Got the nurse offer | Được đề nghị chuyển y tá |
| Measures (proposed D-113) | Answers held by the output check (all time) | Câu trả lời bị bộ kiểm tra giữ lại (toàn bộ) |
| Measures (proposed D-113) | Answers from the offline sample, no LLM key (all time) | Câu trả lời mẫu khi không có khoá LLM (toàn bộ) |
| Measures (proposed D-113) | Mothers | Mẹ |
| Measures (proposed D-113) | Mothers who agreed to the terms | Mẹ đã đồng ý điều khoản |
| Measures (proposed D-113) | Mothers who set up the pregnancy profile | Mẹ đã thiết lập hồ sơ thai kỳ |
| Measures (proposed D-113) | Reports sent | Báo cáo đã gửi |
| Measures (proposed D-113) | Mothers who sent a report | Mẹ đã gửi báo cáo |
| Measures (proposed D-113) | Mothers who asked the chatbot | Mẹ đã hỏi chatbot |
| Measures (proposed D-113) | Mothers who wrote in the diary | Mẹ đã viết nhật ký |
| Measures (proposed D-113) | Reported what the doctor asked to watch | Đã báo cáo chỉ số bác sĩ dặn theo dõi |
| Measures (proposed D-113) | Metric reports above threshold | Báo cáo chỉ số vượt ngưỡng |
| Measures (proposed D-113) | How each figure is computed: docs/build/measurement-plan.md. The same figures are on /metrics for the monitoring system. | Cách tính từng con số: docs/build/measurement-plan.md. Các số này cũng có ở /metrics cho hệ thống giám sát. |
| Notifications per case (proposed D-115) | Your question is Viewed | Y tá đã xem câu hỏi của mẹ |
| Notifications per case (proposed D-115) | Your question is Escalated to doctor | Câu hỏi của mẹ đã được chuyển cho bác sĩ |
| Notifications per case (proposed D-115) | Your question is Resolved | Câu hỏi của mẹ đã được xử lý xong |
| Notifications per case (proposed D-115) | Doctor {name} responded to your {what} | BS. {name} đã phản hồi {what} của mẹ |
| Notifications per case (proposed D-115) | Nurse {name} responded to your {what} | Y tá {name} đã phản hồi {what} của mẹ |
| Notifications per case (proposed D-115) | Dr. {name} answered | BS. {name} đã trả lời |
| Notifications per case (proposed D-115) | Nurse {name} answered | Y tá {name} đã trả lời |
| Notifications per case (proposed D-115) | View the answer | Xem câu trả lời |
| Notifications per case (proposed D-115) | This needs a proper consultation. It will be sent to a nurse if you agree | Vấn đề này cần được tư vấn kỹ. Nếu mẹ đồng ý, câu hỏi sẽ được chuyển cho y tá |
| Chatbot knowledge base (proposed D-119) | Based on: {org} – {title} | Tham khảo: {org} – {title} |
| QA report fixes (proposed D-121) | The hospital has not provided the written guidance for this reading yet. A nurse will review your report; call the hotline if you feel unwell. | Bệnh viện chưa cung cấp hướng dẫn chi tiết cho chỉ số này. Y tá sẽ xem báo cáo của mẹ; nếu mẹ thấy trong người không ổn, hãy gọi tổng đài. |
| QA report group B (proposed D-122) | Will be sent to the doctor on duty · No responsible doctor | Sẽ gửi tới bác sĩ trực · Mẹ chưa có bác sĩ phụ trách |
| QA report group B (proposed D-122) | No response after {n} min | Chưa phản hồi sau {n} phút |
| QA report group B (proposed D-122) | "Not viewed" means clinical staff have not opened your report yet. You will get a notification when they do. | "Chưa xem" nghĩa là nhân viên y tế chưa mở báo cáo của mẹ. Mẹ sẽ nhận thông báo khi báo cáo được xem. |
| QA report group B (proposed D-122) | The first day of the last period cannot be in the future. | Ngày đầu kỳ kinh cuối không được ở tương lai. |
| QA report group B (proposed D-122) | The due date cannot be more than 40 weeks from today. | Ngày dự sinh không được cách hôm nay quá 40 tuần. |
| QA report group B (proposed D-122) | This date means more than 42 weeks of pregnancy. Check the date, or contact the hospital. | Ngày này cho thấy thai đã quá 42 tuần. Mẹ kiểm tra lại ngày, hoặc liên hệ bệnh viện. |
| QA report group B (proposed D-122) | {n} days past the due date | Đã qua ngày dự sinh {n} ngày |
| QA report group B (proposed D-122) | You are past your due date. Please contact the hospital for advice. | Mẹ đã qua ngày dự sinh. Mẹ hãy liên hệ bệnh viện để được hướng dẫn. |
| QA report group B (proposed D-122) | Book this visit | Đặt lịch này |
| QA report group C (proposed D-123) | Fewer fetal movements than usual | Thai máy ít hơn bình thường |
| QA report group C (proposed D-123) | Contractions before 37 weeks | Bụng gò hoặc co thắt từng cơn trước 37 tuần |
| QA report group C (proposed D-123) | Fever of 38 °C or higher | Sốt từ 38 °C trở lên |
| QA report group C (proposed D-123) | Fits or fainting | Co giật hoặc ngất |
| QA report group C (proposed D-123) | Difficulty breathing or chest pain | Khó thở hoặc đau ngực |
| QA report group C (proposed D-123) | Sudden swelling of the face or hands | Phù mặt hoặc tay đột ngột |
| QA report group C (proposed D-123) | Pain in the upper abdomen or under the ribs | Đau vùng trên rốn hoặc dưới sườn |
| QA report group C (proposed D-123) | Below threshold | Dưới ngưỡng |
| QA report group C (proposed D-123) | Severe range | Mức nặng |
| QA report group C (proposed D-123) | Check the value: it is outside {low}–{high} {unit}. | Mẹ kiểm tra lại số đo: giá trị nằm ngoài khoảng {low}–{high} {unit}. |
| QA report group C (proposed D-123) | The diastolic value must be lower than the systolic value. | Số dưới (tâm trương) phải nhỏ hơn số trên (tâm thu). |
| QA report group C (proposed D-123) | The measured time cannot be before this pregnancy began. | Thời điểm đo không được trước khi bắt đầu thai kỳ này. |
| QA report group C (proposed D-123) | Only a doctor can close this case: the value is below threshold. Escalate it to the doctor. | Chỉ bác sĩ mới được đóng ca này: chỉ số dưới ngưỡng. Hãy chuyển ca cho bác sĩ. |
| QA report group C (proposed D-123) | Only a doctor can close this case: the mother reported a danger sign. Escalate it to the doctor. | Chỉ bác sĩ mới được đóng ca này: mẹ báo dấu hiệu nguy hiểm. Hãy chuyển ca cho bác sĩ. |
| QA report group C (proposed D-123) | Send guidance to the mother before closing the case. | Hãy gửi hướng dẫn cho mẹ trước khi đóng ca. |
| QA report group C (proposed D-123) | This case is below threshold: only a doctor can close it | Ca này dưới ngưỡng: chỉ bác sĩ mới được đóng |
| QA report group C (proposed D-123) | The mother reported a danger sign: only a doctor can close it | Mẹ báo dấu hiệu nguy hiểm: chỉ bác sĩ mới được đóng |
| QA report group C (proposed D-123) | Send guidance to the mother before closing the case | Hãy gửi hướng dẫn cho mẹ trước khi đóng ca |
| QA report group C (proposed D-123) | A temperature of {limit} {unit} or higher is a fever in pregnancy. | Thân nhiệt từ {limit} {unit} trở lên là sốt khi mang thai. |
| QA report group C (proposed D-123) | This value is outside the usual range at rest. | Chỉ số này nằm ngoài khoảng thường gặp khi nghỉ ngơi. |
| QA report group C (proposed D-123) | Rest and measure again. If it stays the same, report a symptom or call the hospital. | Mẹ nghỉ ngơi rồi đo lại. Nếu vẫn như vậy, mẹ hãy báo triệu chứng hoặc gọi bệnh viện. |
| QA report group C (proposed D-123) | Report a symptom | Báo triệu chứng |
| QA report group D (proposed D-124) | Demo data was reset at {time} when the server started; reports sent before that are gone. | Dữ liệu demo được đặt lại lúc {time}, khi máy chủ khởi động; các báo cáo gửi trước thời điểm này không còn. |
| Chatbot knowledge base (proposed D-119) | General answers follow a short knowledge base written from named medical sources, shown under each answer; the hospital's doctors have not reviewed it yet. | Câu trả lời chung dựa trên một kho tài liệu ngắn được viết từ các nguồn y khoa có ghi tên, hiện dưới mỗi câu trả lời; bác sĩ của bệnh viện chưa duyệt kho tài liệu này. |
| Chatbot next steps (proposed D-116) | I'd love to chat, Mom, but I can only help with your pregnancy, prenatal care, nutrition, postpartum wellness and how you are feeling. Is there something on your mind about that? | Mình rất muốn trò chuyện với mẹ, nhưng mình chỉ hỗ trợ về thai kỳ, chăm sóc trước sinh, dinh dưỡng, sức khỏe sau sinh và cảm xúc của mẹ thôi. Mẹ có điều gì muốn hỏi hay muốn kể về những chuyện đó không? |
| Chatbot next steps (proposed D-116) | Report a reading | Báo cáo chỉ số |
| Chatbot next steps (proposed D-116) | Book a check-up | Đặt lịch khám |
| Chatbot companion (proposed D-117) | I am an AI assistant, not a doctor. If it feels like too much, a nurse can listen. | Mình là trợ lý AI, không phải bác sĩ. Nếu mẹ thấy quá sức, y tá luôn sẵn sàng lắng nghe. |
| Chatbot companion (proposed D-117) | I'm listening, Mom. Tell me more if you like. If it feels like too much, a nurse can listen too. | Mình đang nghe đây, mẹ cứ kể tiếp nếu muốn nhé. Nếu thấy quá sức, mẹ có thể nói chuyện với y tá. |
| Chatbot companion (proposed D-117) | Thank you for sharing with me, Mom. Talking with your husband, family or a friend can help too. | Cảm ơn mẹ đã chia sẻ với mình. Mẹ cũng thử tâm sự với chồng, người thân hoặc bạn bè nhé, điều đó cũng giúp ích nhiều. |
| Chatbot companion (proposed D-117) | It's late, Mom. Rest is good for you and the baby; we can talk again tomorrow. | Khuya rồi mẹ ơi. Mẹ nghỉ ngơi cho mẹ và bé nhé, mai mình nói chuyện tiếp. |
| Chatbot companion (proposed D-117) | I want to talk to a nurse | Mình muốn nói chuyện với y tá |
| Chatbot companion (proposed D-117) | I can't guess the baby's sex, Mom. In Vietnam the baby's sex is not told before birth, to prevent sex selection. Boy or girl, a healthy pregnancy is what matters most, and I'm here for both of you. | Mình không đoán giới tính em bé được mẹ ạ. Ở Việt Nam, giới tính thai nhi không được thông báo trước khi sinh để tránh lựa chọn giới tính. Dù là trai hay gái, một thai kỳ khỏe mạnh mới là điều quan trọng nhất, và mình luôn ở đây cùng mẹ và bé. |
| Chatbot companion (proposed D-117) | Together with what you told me earlier, these signs need a medical check right away. | Cùng với những gì mẹ kể trước đó, các dấu hiệu này cần được khám ngay. |
| Chatbot companion (proposed D-117) | You don't have to carry this alone. | Mẹ không phải một mình đối mặt với chuyện này. |
| Chatbot companion (proposed D-117) | A nurse can listen and help you. If you agree, your message will be sent to a nurse. | Y tá có thể lắng nghe và hỗ trợ mẹ. Nếu mẹ đồng ý, tin nhắn sẽ được chuyển cho y tá. |
| Chatbot companion (proposed D-117) | You have felt low on several days lately. A nurse can listen and help you. If you agree, your message will be sent to a nurse. | Mấy hôm nay mẹ đã buồn nhiều lần. Y tá có thể lắng nghe và hỗ trợ mẹ. Nếu mẹ đồng ý, tin nhắn sẽ được chuyển cho y tá. |
| Chatbot companion (proposed D-117) | Send only this message, not the rest of our chat | Chỉ gửi tin nhắn này, không gửi cả đoạn trò chuyện |
| Chatbot companion (proposed D-117) | with this message only | chỉ kèm tin nhắn này |
| Chatbot check-in (proposed D-118) | Continue conversation | Tiếp tục trò chuyện |
| Chatbot check-in (proposed D-118) | How are you feeling this week, Mom? | Tuần này mẹ thấy thế nào? |
| Chatbot check-in (proposed D-118) | Happy and well | Vui vẻ, khỏe |
| Chatbot check-in (proposed D-118) | Okay | Bình thường |
| Chatbot check-in (proposed D-118) | Sad or worried | Buồn hoặc lo lắng |
| Chatbot check-in (proposed D-118) | This week I feel: happy and well | Tuần này mình thấy: vui vẻ, khỏe |
| Chatbot check-in (proposed D-118) | This week I feel: okay | Tuần này mình thấy: bình thường |
| Chatbot check-in (proposed D-118) | This week I feel: tired | Tuần này mình thấy: mệt mỏi |
| Chatbot check-in (proposed D-118) | This week I feel: sad or worried | Tuần này mình thấy: buồn hoặc lo lắng |
| Chatbot check-in (proposed D-118) | That's lovely to hear, Mom! Keep the little routines that help you. Is there anything you'd like to ask or share this week? | Thật vui khi nghe mẹ nói vậy! Mẹ cứ giữ những thói quen nhỏ giúp mẹ thấy dễ chịu nhé. Tuần này mẹ có điều gì muốn hỏi hay muốn kể không? |
| Chatbot check-in (proposed D-118) | Thank you for telling me, Mom. If anything is on your mind this week, I'm here to listen or answer a pregnancy question. | Cảm ơn mẹ đã cho mình biết. Tuần này nếu có điều gì bận lòng, mình luôn ở đây để lắng nghe hoặc trả lời câu hỏi về thai kỳ. |
| Chatbot check-in (proposed D-118) | Feeling tired is common in pregnancy, Mom. Try to rest when you can, eat regular meals and drink enough water. If the tiredness comes with dizziness, headache, swelling or shortness of breath, tell a nurse. | Mệt mỏi khi mang thai là điều thường gặp mẹ ạ. Mẹ cố gắng nghỉ ngơi khi có thể, ăn đúng bữa và uống đủ nước. Nếu mệt kèm chóng mặt, đau đầu, phù hoặc khó thở, mẹ báo cho y tá nhé. |
| Chatbot check-in (proposed D-118) | I'm sorry you're feeling this way, Mom. You don't have to carry it alone: would you like to tell me what's on your mind? Talking with your husband, family or a nurse can help too. | Mình rất tiếc khi mẹ đang thấy như vậy. Mẹ không phải chịu một mình đâu: mẹ có muốn kể cho mình nghe điều gì đang làm mẹ bận lòng không? Tâm sự với chồng, người thân hoặc y tá cũng sẽ giúp mẹ nhẹ lòng hơn. |

| Lecturer review 09/12 (proposed D-125) | Take case | Nhận ca |
| Lecturer review 09/12 (proposed D-125) | Taken by: {name} | Người nhận ca: {name} |
| Lecturer review 09/12 (proposed D-125) | Nobody has taken this case yet | Chưa có y tá nhận ca này |
| Lecturer review 09/12 (proposed D-125) | You are not on shift: you can only view this case. | Bạn không trong ca trực: chỉ được xem ca này. |
| Lecturer review 09/12 (proposed D-125) | Another nurse answers for this case: you can only view it. | Ca này đã có y tá khác nhận và chịu trách nhiệm: bạn chỉ được xem. |
| Lecturer review 09/12 (proposed D-125) | Assign to | Giao cho |
| Lecturer review 09/12 (proposed D-125) | Assign | Phân công |
| Lecturer review 09/12 (proposed D-125) | My cases and free cases | Ca của tôi và ca chưa ai nhận |
| Lecturer review 09/12 (proposed D-125) | Whole ward | Toàn khoa |
| Lecturer review 09/12 (proposed D-125) | Level | Mức độ |
| Lecturer review 09/12 (proposed D-125) | Taken by | Người nhận |
| Lecturer review 09/12 (proposed D-125) | Me | Tôi |
| Lecturer review 09/12 (proposed D-125) | Free | Chưa ai nhận |
| Lecturer review 09/12 (proposed D-125) | Urgent | Khẩn |
| Lecturer review 09/12 (proposed D-125) | High | Cao |
| Lecturer review 09/12 (proposed D-125) | Routine | Thường |
| Lecturer review 09/12 (proposed D-125) | Head nurse: {name} | Điều dưỡng trưởng: {name} |
| Lecturer review 09/12 (proposed D-125) | On shift | Đang trực |
| Lecturer review 09/12 (proposed D-125) | Off shift | Ngoài ca trực |
| Lecturer review 09/12 (proposed D-125) | {n} urgent cases are waiting for you | {n} ca khẩn đang chờ bác sĩ xử lý |
| Lecturer review 09/12 (proposed D-125) | {n} urgent cases nobody has taken | {n} ca khẩn chưa ai nhận |
| Lecturer review 09/12 (proposed D-125) | {n} high-level cases nobody has taken | {n} ca mức cao chưa ai nhận |
| Lecturer review 09/12 (proposed D-125) | {n} cases not taken within {m} min: assign them | {n} ca quá {m} phút chưa ai nhận: hãy phân công |
| Lecturer review 09/12 (proposed D-125) | Open now | Xem ngay |
| Lecturer review 09/12 (proposed D-125) | You are not on shift: you can only view cases | Bạn không trong ca trực: chỉ được xem ca |
| Lecturer review 09/12 (proposed D-125) | Another nurse has taken this case | Ca này đã có y tá khác nhận |
| Lecturer review 09/12 (proposed D-125) | Only the head nurse can assign a case | Chỉ điều dưỡng trưởng được phân công ca |
| Lecturer review 09/12 (proposed D-125) | Choose a nurse who is on shift | Hãy chọn một y tá đang trực |
| Lecturer review 09/12 (proposed D-127) | Your own entries let you and your doctor follow how you are between visits. The app does not judge them against a threshold and does not send them to a nurse. | Chỉ số mẹ tự nhập giúp mẹ và bác sĩ theo dõi sức khỏe giữa các lần khám. App không xét ngưỡng cho các chỉ số này và không gửi cho y tá. |
| Lecturer review 09/12 (proposed D-127) | What next? | Mẹ có thể làm tiếp: |
| Lecturer review 09/12 (proposed D-127) | I feel unwell: report a symptom | Mẹ thấy không khỏe: báo triệu chứng |
| Lecturer review 09/12 (proposed D-127) | Ask the assistant | Hỏi trợ lý AI |
| Lecturer review 09/12 (proposed D-127) | Book a visit | Đặt lịch khám |
| Lecturer review 09/12 (proposed D-127) | Green: within the threshold | Xanh: trong ngưỡng |
| Lecturer review 09/12 (proposed D-127) | Red: outside the threshold, your doctor needs to know | Đỏ: ngoài ngưỡng, bác sĩ cần biết |
| Lecturer review 09/12 (proposed D-127) | Grey: not assessed | Xám: chưa đánh giá |
| Lecturer review 09/12 (proposed D-127) | {delta} kg since your previous entry ({date}) | {delta} kg so với lần mẹ nhập trước ({date}) |
| Lecturer review 09/12 (proposed D-127) | {delta} kg since your visit ({date}) | {delta} kg so với lần khám ({date}) |
| Lecturer review 09/12 (proposed D-127) | Your own entries are for following your trend: no threshold is applied. If your weight changes quickly or your face or hands swell suddenly, report a symptom. | Chỉ số tự nhập dùng để mẹ theo dõi xu hướng, không xét ngưỡng. Nếu cân nặng thay đổi nhanh hoặc mặt, tay bỗng sưng phù, mẹ hãy báo triệu chứng. |
| Lecturer review 09/12 (proposed D-129) | Routine pregnancy check-up | Mốc khám thai định kỳ |
| Lecturer review 09/12 (proposed D-129) | Week {n} check-up | Khám thai tuần {n} |
| Lecturer review 09/12 (proposed D-129) | WHO 2016 antenatal care model | khuyến nghị khám thai của WHO (2016) |
| Home emergency description | Collapse | Thu gọn |
| Home emergency description | Expand | Mở rộng |
| Daily mood and journey | Today I feel happy | Hôm nay mình thấy vui |
| Daily mood and journey | Today I feel calm | Hôm nay mình thấy bình yên |
| Daily mood and journey | Today I feel nervous | Hôm nay mình thấy hồi hộp |
| Daily mood and journey | Today I feel tired | Hôm nay mình thấy mệt |
| Daily mood and journey | Today I feel worried | Hôm nay mình thấy lo lắng |
| Daily mood and journey | I'm glad to hear that, Mom! What made you smile today? | Mình vui lây với mẹ! Hôm nay điều gì khiến mẹ mỉm cười vậy? |
| Daily mood and journey | What helped you feel calm today, Mom? | Hôm nay điều gì khiến mẹ thấy bình yên vậy? |
| Daily mood and journey | I'm listening, Mom. Would you like to tell me what's on your mind? | Mình đang lắng nghe đây. Mẹ có muốn kể điều gì khiến mẹ hồi hộp không? |
| Daily mood and journey | Look back at my journey | Nhìn lại hành trình |
| Daily mood and journey | Our little milestones | Những dấu mốc của mẹ và bé |
| Daily mood and journey | From the first notes to today's memories, take a moment to look back. | Mẹ cùng nhìn lại những điều mình đã lưu cho con nhé. |
| Daily mood and journey | Current pregnancy week | Tuần thai hiện tại |
| Daily mood and journey | Another week together, another part of your story. | Mỗi tuần bên nhau là một chương mới trong câu chuyện của hai mẹ con. |
| Daily mood and journey | A little time set aside for both of you. | Một khoảng thời gian dành riêng cho hai mẹ con. |
| Daily mood and journey | A few words today can bring a whole day back. | Đôi khi chỉ vài dòng cũng đủ để mẹ nhớ lại cả một ngày. |
| Daily mood and journey | Diary photos | Ảnh trong nhật ký |
| Daily mood and journey | Tiny moments worth keeping close. | Có những khoảnh khắc nhỏ mà mẹ muốn giữ thật lâu. |
| Daily mood and journey | Words for your little one to read someday. | Những lời yêu thương dành cho con đọc một ngày nào đó. |
| Daily mood and journey | Weeks with memories | Tuần có kỷ niệm |
| Daily mood and journey | Your story continues, one day at a time. | Mẹ và bé còn nhiều ngày để viết tiếp câu chuyện của mình. |
| Photo ring on S-105 (D-211) | Photo memories | Ảnh kỷ niệm |
| Photo ring on S-105 (D-211) | {n} photos in your diary | {n} ảnh nhật ký |
| Photo ring on S-105 (D-211) | Tap the photo to see it in full | Chạm vào ảnh để xem to |
| Photo ring on S-105 (D-211) | Go to another photo | Tới ảnh khác |
| Photo ring on S-105 (D-211) | Read this diary entry | Đọc trang nhật ký này |
| Daily mood and journey | Next card | Thẻ tiếp theo |
| Daily mood and journey | Back to full journey | Về cả hành trình |
| Daily mood and journey | Visits | Lần khám |
| Daily mood and journey | Diary entries | Trang nhật ký |
| Daily mood and journey | Close | Đóng |
| Home mood | How are you feeling today? | Hôm nay mẹ thấy thế nào? |
| Diary mood | Clear mood | Bỏ chọn cảm xúc |
| Lecturer review 09/12 (proposed D-129) | You have not entered your weight this week. | Tuần này mẹ chưa nhập cân nặng. |
| Lecturer review 09/12 (proposed D-129) | Enter my weight | Nhập cân nặng |
| Lecturer review 09/12 (proposed D-129) | Something feels wrong: report a symptom | Có điều bất thường: báo cáo triệu chứng |
| CLI work flow 19/12 (proposed D-130 – D-132) | Free: {name} has ended her shift | Chưa ai nhận: {name} đã hết ca |
| CLI work flow 19/12 (proposed D-130 – D-132) | Answering for it until someone takes it: head nurse {name} | Chịu trách nhiệm đến khi có người nhận: điều dưỡng trưởng {name} |
| CLI work flow 19/12 (proposed D-130 – D-132) | Answering for it until someone takes it: Dr. {name} (on duty) | Chịu trách nhiệm đến khi có người nhận: BS. {name} (trực) |
| CLI work flow 19/12 (proposed D-130 – D-132) | Her nurse today: {name} | Y tá đang theo mẹ hôm nay: {name} |
| CLI work flow 19/12 (proposed D-130 – D-132) | {n} open | {n} ca đang giữ |
| CLI work flow 19/12 (proposed D-130 – D-132) | {n} urgent | {n} khẩn |
| CLI work flow 19/12 (proposed D-130 – D-132) | follows this mother | đang theo mẹ này |
| CLI work flow 19/12 (proposed D-130 – D-132) | Take over this case | Bác sĩ trực nhận ca này |
| CLI work flow 19/12 (proposed D-130 – D-132) | Hand back | Trả ca |
| CLI work flow 19/12 (proposed D-130 – D-132) | {n} urgent cases no nurse has taken: you can take them over | {n} ca khẩn chưa y tá nào nhận: bác sĩ có thể nhận |
| CLI work flow 19/12 (proposed D-130 – D-132) | {n} cases not taken in time: assign them | {n} ca quá hạn chưa ai nhận: hãy phân công |
| CLI work flow 19/12 (proposed D-130 – D-132) | {n} taken cases with no action in time | {n} ca đã nhận nhưng quá hạn chưa xử lý |
| CLI work flow 19/12 (proposed D-130 – D-132) | Turn on sound for urgent cases | Bật âm báo cho ca khẩn |
| CLI work flow 19/12 (proposed D-130 – D-132) | All cases: taken by a nurse | Mọi ca: thời gian đến khi y tá nhận |
| CLI work flow 19/12 (proposed D-130 – D-132) | {level}: taken within {m} min | {level}: nhận trong {m} phút |
| CLI work flow 19/12 (proposed D-130 – D-132) | Free (shift ended) | Chưa ai nhận (hết ca) |
| Case flow UI 19/12 (proposed D-133) | {d} days {h} h | {d} ngày {h} giờ |
| Case flow UI 19/12 (proposed D-133) | {n} cases | {n} ca |
| Case flow UI 19/12 (proposed D-133) | waiting {t} | chờ {t} |
| Case flow UI 19/12 (proposed D-133) | no action in time | chưa xử lý đúng hạn |
| Case flow UI 19/12 (proposed D-133) | late | quá hạn nhận |
| Case flow UI 19/12 (proposed D-133) | {t} left to take it | còn {t} để nhận |
| Case flow UI 19/12 (proposed D-133) | and {n} more | và {n} mẹ khác |
| Case flow UI 19/12 (proposed D-133) | Your case | Ca của bạn |
| Case flow UI 19/12 (proposed D-133) | Undo | Hoàn tác |
| Case flow UI 19/12 (proposed D-133) | Case taken. | Đã nhận ca. |
| Case flow UI 19/12 (proposed D-133) | Case handed back: other nurses can take it now. | Đã trả ca: y tá khác có thể nhận ca này. |
| Case flow UI 19/12 (proposed D-133) | You took over this case. | Bạn đã nhận ca này. |
| Case flow UI 19/12 (proposed D-133) | Case escalated to the doctor. | Đã chuyển ca cho bác sĩ. |
| Case flow UI 19/12 (proposed D-133) | Case closed. | Đã đóng ca. |
| Case flow UI 19/12 (proposed D-133) | Case assigned. | Đã phân công ca. |
| Case flow UI 19/12 (proposed D-133) | Guidance sent to the mother. | Đã gửi hướng dẫn cho mẹ. |
| Case flow UI part 2 19/12 (proposed D-134) | Mine and free | Của tôi và chưa ai nhận |
| Case flow UI part 2 19/12 (proposed D-134) | Only mine | Chỉ ca của tôi |
| Case flow UI part 2 19/12 (proposed D-134) | Nobody has taken | Chưa ai nhận |
| Case flow UI part 2 19/12 (proposed D-134) | My cases | Ca của tôi |
| Case flow UI part 2 19/12 (proposed D-134) | Urgent, no nurse took it | Ca khẩn chưa y tá nào nhận |
| Case flow UI part 2 19/12 (proposed D-134) | Take it | Nhận |
| Case flow UI part 2 19/12 (proposed D-134) | Take over | Nhận thay |
| Case flow UI part 2 19/12 (proposed D-134) | Take over this case? It moves to you as escalated to doctor, and no nurse needs to take it. | Bác sĩ nhận ca này? Ca sẽ chuyển cho bạn ở trạng thái đã chuyển bác sĩ, y tá không cần nhận nữa. |
| Case flow UI part 2 19/12 (proposed D-134) | Sound for urgent cases: on | Âm báo ca khẩn: Bật |
| Case flow UI part 2 19/12 (proposed D-134) | Sound for urgent cases: off | Âm báo ca khẩn: Tắt |
| Case flow UI part 2 19/12 (proposed D-134) | On shift until {time} | Đang trực đến {time} |
| Case flow UI part 2 19/12 (proposed D-134) | Your shift ends at {time} and you still hold {n} cases: hand them back or ask the head nurse to reassign them. | Ca trực của bạn kết thúc lúc {time} và bạn còn giữ {n} ca: hãy trả ca hoặc nhờ điều dưỡng trưởng giao lại. |
| Case flow UI part 2 19/12 (proposed D-134) | See my cases | Xem ca của tôi |
| Case flow UI part 2 19/12 (proposed D-134) | Assign cases | Phân công ca |
| Case flow UI part 2 19/12 (proposed D-134) | Cases that need a nurse, late ones first. Each nurse on shift is shown with the cases she holds now. | Các ca cần y tá, ca trễ hạn lên trước. Mỗi y tá đang trực kèm các ca chị đang giữ. |
| Case flow UI part 2 19/12 (proposed D-134) | Needs a nurse | Cần y tá nhận |
| Case flow UI part 2 19/12 (proposed D-134) | No nurse is on shift. | Không có y tá nào đang trực. |
| Case flow UI part 2 19/12 (proposed D-134) | Every case has a nurse. | Mọi ca đều đã có y tá nhận. |
| Case flow UI part 2 19/12 (proposed D-134) | Nurses on shift | Y tá đang trực |
| Case flow UI part 2 19/12 (proposed D-134) | Head nurse | Điều dưỡng trưởng |
| Case flow UI part 2 19/12 (proposed D-134) | Case history | Diễn biến ca |
| Case flow UI part 2 19/12 (proposed D-134) | Case opened | Ca được tạo |
| Case flow UI part 2 19/12 (proposed D-134) | Taken by a nurse | Y tá đã nhận |
| Case flow UI part 2 19/12 (proposed D-134) | Guidance sent | Đã gửi hướng dẫn |
| Case flow UI part 2 19/12 (proposed D-134) | Nurse {name} is looking after your report. | Y tá {name} đang theo dõi báo cáo của bạn. |
| Case flow UI part 2 19/12 (proposed D-134) | Nurse {name} is looking after your question. | Y tá {name} đang theo dõi câu hỏi của bạn. |
| Case flow UI part 2 19/12 (proposed D-134) | Your report is waiting for a nurse. You will get a notification when a nurse replies. | Báo cáo của bạn đang chờ y tá nhận. Bạn sẽ nhận được thông báo khi y tá trả lời. |
| Case flow UI part 2 19/12 (proposed D-134) | Your question is waiting for a nurse. You will get a notification when a nurse replies. | Câu hỏi của bạn đang chờ y tá nhận. Bạn sẽ nhận được thông báo khi y tá trả lời. |
| Case flow UI part 2 19/12 (proposed D-134) | If you feel worse while you wait, do not wait for a reply. | Nếu bạn thấy mệt hơn trong lúc chờ, đừng đợi trả lời. |
| Case flow UI part 2 19/12 (proposed D-134) | Case closed | Đã đóng ca |
| Automatic assignment 19/12 (proposed D-167) | Acknowledge | Đã nhận ca |
| Automatic assignment 19/12 (proposed D-167) | Assigned to you | Giao cho bạn |
| Automatic assignment 19/12 (proposed D-167) | Assigned to: {name} | Đang giao cho: {name} |
| Automatic assignment 19/12 (proposed D-167) | New urgent case assigned to you | Ca khẩn mới giao cho bạn |
| Automatic assignment 19/12 (proposed D-167) | {t} left before it moves to a backup | còn {t} trước khi chuyển người dự phòng |
| Automatic assignment 19/12 (proposed D-167) | Step away | Tạm vắng |
| Automatic assignment 19/12 (proposed D-167) | I'm back | Tôi đã quay lại |
| Automatic assignment 19/12 (proposed D-167) | End shift | Kết thúc ca |
| Automatic assignment 19/12 (proposed D-167) | Write a handover note for each open case before you end your shift | Ghi chú bàn giao cho từng ca còn mở trước khi kết thúc ca |
| Automatic assignment 19/12 (proposed D-167) | Handover note | Ghi chú bàn giao |
| Automatic assignment 19/12 (proposed D-167) | Current status | Tình trạng hiện tại |
| Automatic assignment 19/12 (proposed D-167) | What was done | Đã làm gì |
| Automatic assignment 19/12 (proposed D-167) | What is next | Cần làm tiếp |
| Automatic assignment 19/12 (proposed D-167) | no handover note | không có ghi chú bàn giao |
| Automatic assignment 19/12 (proposed D-167) | Nobody assigned | Chưa có người nhận |
| Automatic assignment 19/12 (proposed D-167) | Assignment history | Lịch sử giao ca |
| Automatic assignment 19/12 (proposed D-167) | New case | Ca mới |
| Automatic assignment 19/12 (proposed D-167) | Late | Quá hạn |
| Automatic assignment 19/12 (proposed D-167) | Handed back | Đã trả ca |
| Automatic assignment 19/12 (proposed D-167) | Shift end | Hết ca |
| Automatic assignment 19/12 (proposed D-167) | By the head nurse | Y tá trưởng giao |
| Automatic assignment 19/12 (proposed D-167) | Taken | Tự nhận |
| Automatic assignment 19/12 (proposed D-167) | over the cap | vượt số ca tối đa |
| Roster and check-in 20/12 (proposed D-168) | Roster | Lịch trực |
| Roster and check-in 20/12 (proposed D-168) | Who works which shift this week, and who is working now. Read only. | Ai trực ca nào trong tuần này và ai đang trong ca lúc này. Chỉ để xem. |
| Roster and check-in 20/12 (proposed D-168) | Week {from} – {to} | Tuần {from} – {to} |
| Roster and check-in 20/12 (proposed D-168) | No nurse on this shift | Không có y tá trong ca này |
| Roster and check-in 20/12 (proposed D-168) | Working now | Đang trong ca |
| Roster and check-in 20/12 (proposed D-168) | Present | Đã vào ca |
| Roster and check-in 20/12 (proposed D-168) | Away since {time} | Tạm vắng từ {time} |
| Roster and check-in 20/12 (proposed D-168) | Not started | Chưa bắt đầu ca |
| Roster and check-in 20/12 (proposed D-168) | Not started, {n} min late | Chưa bắt đầu ca, trễ {n} phút |
| Roster and check-in 20/12 (proposed D-168) | Ended the shift | Đã kết thúc ca |
| Roster and check-in 20/12 (proposed D-168) | {n}/{max} open cases | {n}/{max} ca đang mở |
| Roster and check-in 20/12 (proposed D-168) | Doctor on duty: Dr. {name} | Bác sĩ trực: BS. {name} |
| Roster and check-in 20/12 (proposed D-168) | No doctor on duty | Không có bác sĩ trực |
| Roster and check-in 20/12 (proposed D-168) | Start shift | Bắt đầu ca |
| Roster and check-in 20/12 (proposed D-168) | Your shift began at {time}. Start your shift to receive cases. | Ca trực của bạn bắt đầu lúc {time}. Bấm "Bắt đầu ca" để bắt đầu nhận ca. |
| Roster and check-in 20/12 (proposed D-168) | {name} has not started the shift ({n} min late) | {name} chưa bắt đầu ca (trễ {n} phút) |
| Roster and check-in 20/12 (proposed D-168) | Absent | Vắng mặt |
| Roster and check-in 20/12 (proposed D-168) | You have already started your shift | Bạn đã bắt đầu ca rồi |
| Roster and check-in 20/12 (proposed D-168) | You have already ended this shift | Bạn đã kết thúc ca này |
| Roster and check-in 20/12 (proposed D-168) | Start your shift first | Hãy bấm "Bắt đầu ca" trước |
| Assignment rules 20/12 (proposed D-169) | Reassigned | Hệ thống chia lại |
| Assignment rules 20/12 (proposed D-169) | Doctor on duty | Bác sĩ trực |
| Assignment rules 20/12 (proposed D-169) | All doctors | Tất cả bác sĩ |
| Assignment rules 20/12 (proposed D-169) | Pass to another doctor | Chuyển bác sĩ khác |
| Assignment rules 20/12 (proposed D-169) | Passed to another doctor | Đã chuyển bác sĩ khác |
| Assignment rules 20/12 (proposed D-169) | Urgent case given to you: no nurse is present | Ca khẩn giao cho bạn: không có y tá trong ca |
| Assignment rules 20/12 (proposed D-169) | {n}/{max} points | {n}/{max} điểm |
| Assignment rules 20/12 (proposed D-169) | Present, {n} min late | Đã vào ca, trễ {n} phút |
| Assignment rules 20/12 (proposed D-169) | {t} left before the system reassigns it | còn {t} trước khi hệ thống chia lại |
| Assignment rules 20/12 (proposed D-169) | Nobody can take over your cases now. Tell the head nurse. | Hiện chưa có ai nhận lại các ca của bạn. Hãy báo điều dưỡng trưởng. |
| Doctor overdue 21/12 (proposed D-170) | Doctor did not answer in time | Bác sĩ chưa xử lý kịp |
| Doctor overdue 21/12 (proposed D-170) | Backup doctor on duty | Bác sĩ trực phụ |
| Doctor overdue 21/12 (proposed D-170) | Give to another doctor | Giao cho bác sĩ khác |
| Doctor overdue 21/12 (proposed D-170) | Given to another doctor | Đã giao cho bác sĩ khác |
| Doctor overdue 21/12 (proposed D-170) | A doctor did not answer this case in time: give it to another doctor | Bác sĩ chưa xử lý kịp ca này: hãy giao cho bác sĩ khác |
| Doctor overdue 21/12 (proposed D-170) | {t} left before the system gives it to another doctor | còn {t} trước khi hệ thống tự giao cho bác sĩ khác |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Saved | Đã lưu |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Today's metrics | Chỉ số hôm nay |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Fill in what you measured today. Blood pressure and blood glucose go through "Report metric" so a nurse sees them. | Mẹ điền những chỉ số đã đo hôm nay. Huyết áp và đường huyết mẹ gửi qua "Báo cáo chỉ số" để y tá xem. |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Usual range | Trong khoảng thường gặp |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Keep an eye on this | Mẹ cần để ý |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Back to my diary | Về nhật ký |
| Demo review 21/12 (proposed D-145) | Remove photo | Xóa ảnh |
| Lecturer review 09/12, mother (proposed D-139 – D-140) | You told the chatbot about signs that need a medical check. A nurse has your message. | Mẹ đã kể với chatbot về dấu hiệu cần được khám. Y tá đã nhận tin nhắn của mẹ. |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Metrics your doctor asked you to watch | Chỉ số bác sĩ dặn theo dõi |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Not sent yet | Mẹ chưa gửi lần nào |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Outside the threshold: your report goes to a nurse. Measure again if your doctor told you to. | Ngoài ngưỡng: báo cáo của mẹ được chuyển đến y tá. Mẹ đo lại nếu bác sĩ đã dặn. |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Send a new value | Gửi chỉ số mới |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Weight, temperature, heart rate and sleep | Cân nặng, nhiệt độ, nhịp tim và giấc ngủ |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | You now note these with your diary, day by day. | Giờ mẹ ghi các chỉ số này cùng nhật ký, theo từng ngày. |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Write today's diary | Viết nhật ký hôm nay |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Call emergency 115 | Gọi cấp cứu 115 |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | You reported {what}. Clinical staff have your report. | Mẹ đã báo {what}. Nhân viên y tế đã nhận báo cáo của mẹ. |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Sent to clinical staff | Đã gửi nhân viên y tế |
| Lecturer review 09/12, mother (proposed D-135 – D-138) | Outside the threshold. You will get a notification when a nurse responds. | Chỉ số ngoài ngưỡng. Mẹ sẽ nhận thông báo khi y tá phản hồi. |
| Home and report labels (proposed D-163) | {n} days until you meet your baby | Còn {n} ngày nữa mẹ được ôm con rồi! |
| Visits and booking 23/12 (proposed D-189) | Not booked yet | Chưa đặt |
| Home and report labels (proposed D-163) | Needs a check now | Cần đi khám ngay |
| Home and report labels (proposed D-163) | If it feels serious, call 115 or go to the nearest hospital; do not wait for a reply. | Nếu thấy nặng, mẹ gọi 115 hoặc tới cơ sở y tế gần nhất, đừng chờ phản hồi. |
| Home and report labels (proposed D-163) | Recorded at {time} | Ghi lúc {time} |
| Home and report labels (proposed D-163) | Edit | Sửa |
| Timeline size comparison (D-02 rejected) | Your baby is about the size of | Tuần này bé to cỡ |
| Timeline size comparison (proposed D-202) | Poppy seed | hạt anh túc |
| Timeline size comparison (proposed D-202) | Sesame seed | hạt vừng |
| Timeline size comparison (proposed D-202) | Lentil | hạt đậu lăng |
| Timeline size comparison (proposed D-202) | Blueberry | quả việt quất |
| Timeline size comparison (proposed D-202) | Raspberry | quả mâm xôi |
| Timeline size comparison (proposed D-202) | Sweet pea | hạt đậu Hà Lan |
| Timeline size comparison (proposed D-202) | Cherry | quả anh đào |
| Timeline size comparison (proposed D-202) | Kidney bean | hạt đậu tây |
| Timeline size comparison (proposed D-202) | Grape | quả nho |
| Timeline size comparison (proposed D-202) | Strawberry | quả dâu tây |
| Timeline size comparison (proposed D-202) | Fig | quả sung |
| Timeline size comparison (proposed D-202) | Lime | quả chanh xanh |
| Timeline size comparison (proposed D-202) | Peach | quả đào |
| Timeline size comparison (proposed D-202) | Lemon | quả chanh vàng |
| Timeline size comparison (proposed D-202) | Apple | quả táo |
| Timeline size comparison (proposed D-202) | Pomegranate | quả lựu |
| Timeline size comparison (proposed D-202) | Avocado | quả bơ |
| Timeline size comparison (proposed D-202) | Bell pepper | quả ớt chuông |
| Timeline size comparison (proposed D-202) | Mango | quả xoài |
| Timeline size comparison (proposed D-202) | Banana | quả chuối |
| Timeline size comparison (proposed D-202) | Carrot | củ cà rốt |
| Timeline size comparison (proposed D-202) | Papaya | quả đu đủ |
| Timeline size comparison (proposed D-202) | Grapefruit | quả bưởi chùm |
| Timeline size comparison (proposed D-202) | Corn | bắp ngô |
| Timeline size comparison (proposed D-202) | Cauliflower | cây súp lơ |
| Timeline size comparison (proposed D-202) | Eggplant | quả cà tím |
| Timeline size comparison (proposed D-202) | Rutabaga | củ cải Thụy Điển |
| Timeline size comparison (proposed D-202) | Lettuce | cây xà lách |
| Timeline size comparison (proposed D-202) | Butternut squash | quả bí hồ lô |
| Timeline size comparison (proposed D-202) | Cantaloupe | quả dưa lưới |
| Timeline size comparison (proposed D-202) | Pineapple | quả dứa |
| Timeline size comparison (proposed D-202) | Honeydew | quả dưa lê |
| Timeline size comparison (proposed D-202) | Acorn squash | quả bí đấu |
| Timeline size comparison (proposed D-202) | Coconut | quả dừa |
| Timeline size comparison (proposed D-202) | Spaghetti squash | quả bí sợi mì |
| Timeline size comparison (proposed D-202) | Romaine lettuce | cây xà lách romaine |
| Timeline size comparison (proposed D-202) | Swiss chard | bó cải cầu vồng |
| Timeline size comparison (proposed D-202) | Leek | cây tỏi tây |
| Timeline size comparison (proposed D-202) | Watermelon | quả dưa hấu |
| Timeline size comparison (proposed D-202) | Pumpkin | quả bí ngô |
| Reference review UI 19/12 (proposed D-141) | Assigned to you · not taken yet | Được giao cho bạn · chưa nhận |
| Reference review UI 19/12 (proposed D-141) | Assigned to {name} · not taken yet | Đã giao cho {name} · chưa nhận |
| Reference review UI 19/12 (proposed D-141) | Assigned to a nurse | Đã giao cho y tá |
| Reference review UI 19/12 (proposed D-141) | Go to actions | Đến phần xử lý |
| UI/UX redesign 19/12 (proposed D-144) | Show as | Xem dạng |
| UI/UX redesign 19/12 (proposed D-144) | List | Danh sách |
| UI/UX redesign 19/12 (proposed D-144) | Columns | Cột |
| UI/UX redesign 19/12 (proposed D-144) | Open cases in this tab | Ca đang mở trong tab này |
| UI/UX redesign 19/12 (proposed D-144) | Past the limit | Quá hạn |
| UI/UX redesign 19/12 (proposed D-144) | Your queue | Hàng đợi của bạn |
| UI/UX redesign 19/12 (proposed D-144) | Suggested: {name} | Gợi ý: {name} |
| UI/UX redesign 19/12 (proposed D-144) | Assign to {name} | Phân công cho {name} |
| UI/UX redesign 19/12 (proposed D-144) | Last readings | Các lần đo gần nhất |
| UI/UX redesign 19/12 (proposed D-144) | No template | Không dùng mẫu |
| UI/UX redesign 19/12 (proposed D-144) | Pick a template | Chọn mẫu hướng dẫn |
| UI/UX redesign 19/12 (proposed D-144) | {n} open cases in this tab have another status. | Mục này còn {n} ca đang mở ở trạng thái khác. |
| UI/UX redesign 19/12 (proposed D-144) | Show all statuses | Xem mọi trạng thái |
| UI/UX redesign 19/12 (proposed D-144) | Default above-threshold guidance | Hướng dẫn mặc định khi vượt ngưỡng |
| UI/UX redesign 19/12 (proposed D-144) | Blood pressure guidance | Hướng dẫn về huyết áp |
| UI/UX redesign 19/12 (proposed D-144) | Blood glucose guidance | Hướng dẫn về đường huyết |
| UI/UX redesign 19/12 (proposed D-144) | Urine protein guidance | Hướng dẫn về đạm niệu |
| UI/UX redesign 19/12 (proposed D-144) | Rest and measure again | Nghỉ ngơi và đo lại |
| UI/UX redesign 19/12 (proposed D-144) | Follow-up visit | Hẹn tái khám |
| UI/UX redesign 19/12 (proposed D-144) | Contact the hospital | Liên hệ bệnh viện |
| One language per page: stored demo and seed text (proposed D-144) | None known | Chưa ghi nhận |
| One language per page: stored demo and seed text (proposed D-144) | Measure twice a day, morning and evening | Đo 2 lần mỗi ngày, sáng và tối |
| One language per page: stored demo and seed text (proposed D-144) | Measure fasting every morning | Đo lúc đói mỗi sáng |
| One language per page: stored demo and seed text (proposed D-144) | I have had a little bleeding since this morning, is that normal? | Em bị ra một ít máu từ sáng nay, như vậy có bình thường không ạ? |
| One language per page: stored demo and seed text (proposed D-144) | Routine antenatal visit | Khám thai định kỳ |
| One language per page: stored demo and seed text (proposed D-144) | Antenatal visit · OGTT | Khám thai · OGTT |
| One language per page: stored demo and seed text (proposed D-144) | Routine antenatal visit, week 24 | Khám thai định kỳ tuần 24 |
| One language per page: stored demo and seed text (proposed D-144) | Routine antenatal visit, week 16 | Khám thai định kỳ tuần 16 |
| One language per page: stored demo and seed text (proposed D-144) | Anomaly scan, week 20 | Siêu âm hình thái tuần 20 |
| One language per page: stored demo and seed text (proposed D-144) | First-trimester screening, week 12 | Sàng lọc quý 1 tuần 12 |
| One language per page: stored demo and seed text (proposed D-144) | First antenatal visit, week 8 | Khám thai lần đầu tuần 8 |
| One language per page: stored demo and seed text (proposed D-144) | The baby's growth matches the gestational age | Thai phát triển phù hợp tuổi thai |
| One language per page: stored demo and seed text (proposed D-144) | Fetal anatomy within normal limits | Hình thái thai trong giới hạn bình thường |
| One language per page: stored demo and seed text (proposed D-144) | The baby is growing well | Thai phát triển tốt |
| One language per page: stored demo and seed text (proposed D-144) | Low-risk screening result | Kết quả sàng lọc nguy cơ thấp |
| One language per page: stored demo and seed text (proposed D-144) | Pregnancy in the uterus, fetal heartbeat seen | Thai trong tử cung, có tim thai |
| One language per page: stored demo and seed text (proposed D-144) | The baby's growth matches the gestational age. Keep measuring your blood pressure morning and evening at home. | Thai phát triển phù hợp tuổi thai. Mẹ tiếp tục đo huyết áp sáng – tối tại nhà. |
| One language per page: stored demo and seed text (proposed D-144) | The anomaly scan shows nothing abnormal. Next visit in 4 weeks. | Siêu âm hình thái chưa thấy bất thường. Hẹn khám lại sau 4 tuần. |
| One language per page: stored demo and seed text (proposed D-144) | Eating better, less morning sickness. Keep taking the prescribed iron tablets. | Mẹ ăn uống tốt hơn, bớt nghén. Tiếp tục viên sắt theo đơn. |
| One language per page: stored demo and seed text (proposed D-144) | Nuchal translucency within limits. Low-risk screening result. | Độ mờ da gáy trong giới hạn. Kết quả sàng lọc nguy cơ thấp. |
| One language per page: stored demo and seed text (proposed D-144) | Fetal heartbeat seen. The doctor asked her to take folic acid as prescribed. | Đã thấy tim thai. Bác sĩ dặn mẹ bổ sung axit folic theo đơn. |
| One language per page: stored demo and seed text (proposed D-144) | Measure in the morning (07:00) and evening (20:00), after sitting at rest for 5 minutes. | Đo sáng (07:00) và tối (20:00), ngồi nghỉ 5 phút trước khi đo. |
| One language per page: stored demo and seed text (proposed D-144) | Measure fasting and 2 hours after a meal, 3 days a week. | Đo lúc đói và sau ăn 2 giờ, 3 ngày mỗi tuần. |
| One language per page: stored demo and seed text (proposed D-144) | Dipstick test of the morning urine, twice a week. | Thử que nước tiểu buổi sáng, 2 lần mỗi tuần. |
| One language per page: stored demo and seed text (proposed D-144) | High blood pressure: lie on your left side for 15 minutes, then measure again | Huyết áp cao: nghỉ nghiêng trái 15 phút rồi đo lại |
| One language per page: stored demo and seed text (proposed D-144) | Lie on your left side for 15 minutes, then measure again. | Nằm nghỉ nghiêng trái 15 phút rồi đo lại. |
| One language per page: stored demo and seed text (proposed D-144) | Headache that does not ease, blurred vision or pain above the navel: come to the hospital now. | Đau đầu không giảm, mờ mắt hoặc đau vùng trên rốn: đến viện ngay. |
| One language per page: stored demo and seed text (proposed D-144) | The reading is above the monitoring threshold. You have no danger signs yet, but watch closely over the next 3 days and come for a visit earlier than planned. | Chỉ số vượt ngưỡng theo dõi. Mẹ chưa có dấu hiệu nguy hiểm, nhưng cần theo dõi sát 3 ngày tới và khám lại sớm hơn lịch. |
| One language per page: stored demo and seed text (proposed D-144) | Lie on your left side for 15 minutes, then measure again and report the result on Home. | Nằm nghỉ nghiêng trái 15 phút rồi đo lại, báo kết quả ở Trang chủ. |
| One language per page: stored demo and seed text (proposed D-144) | Measure morning and evening every day until the visit. | Đo sáng và tối mỗi ngày đến buổi khám. |
| One language per page: stored demo and seed text (proposed D-144) | Come to the hospital now if you have a severe headache, blurred vision or upper abdominal pain. | Đến viện ngay nếu đau đầu dữ dội, mờ mắt hoặc đau vùng thượng vị. |
| One language per page: stored demo and seed text (proposed D-144) | Follow-up visit: {when} | Hẹn khám: {when} |
| One language per page: stored demo and seed text (proposed D-144) | Called her: the baby is moving normally again. Keep counting the movements every evening. | Đã gọi tư vấn, bé cử động bình thường trở lại. Mẹ tiếp tục đếm cử động mỗi tối. |
| One language per page: stored demo and seed text (proposed D-144) | Nurse Lan called her. Rest, keep watching and report again if the pain gets worse. | Y tá Lan đã gọi tư vấn. Mẹ nghỉ ngơi, theo dõi thêm và báo lại nếu đau tăng. |
| One language per page: stored demo and seed text (proposed D-144) | I have lower belly pain when I walk. Is that a problem? | Em thấy đau bụng dưới khi đi lại có sao không? |
| One language per page: stored demo and seed text (proposed D-144) | What should I eat more of at week 24? | Tuần 24 mẹ nên ăn thêm gì? |
| One language per page: stored demo and seed text (proposed D-144) | Add iron, calcium and protein: lean red meat, eggs, milk, low-mercury fish and dark green vegetables. Take the iron and calcium tablets your doctor prescribed. | Mẹ nên bổ sung sắt, canxi và đạm: thịt đỏ nạc, trứng, sữa, cá ít thuỷ ngân và rau xanh đậm. Viên sắt, canxi mẹ uống theo đơn bác sĩ đã kê nhé. |
| One language per page: stored demo and seed text (proposed D-144) | I am bleeding and want to ask a nurse. | Em thấy ra máu và muốn hỏi y tá. |
| One language per page: stored demo and seed text (proposed D-144) | built-in answers (GROQ_API_KEY or GEMINI_API_KEY not set) | câu trả lời có sẵn (chưa đặt GROQ_API_KEY hay GEMINI_API_KEY) |
| One language per page: stored demo and seed text (proposed D-144) | sample answers | câu trả lời mẫu |
| One language per page: stored demo and seed text (proposed D-144) | Measured a second time, still high | Đo lại lần hai vẫn cao |
| One language per page: stored demo and seed text (proposed D-144) | Back ache worse in the afternoon | Đau lưng nhiều hơn vào buổi chiều |
| One language per page: stored demo and seed text (proposed D-144) | Mom loves you so much. | Mẹ yêu con nhiều lắm. |
| One language per page: stored demo and seed text (proposed D-144) | Dad is counting the days until you arrive. | Bố đang đếm từng ngày chờ con chào đời. |
| Visit results, mother and baby apart (proposed D-146) | Baby's measurements | Chỉ số của con |
| Visit results, mother and baby apart (proposed D-146) | Your measurements | Chỉ số của mẹ |
| Visit results, mother and baby apart (proposed D-146) | {delta} g since {date} | {delta} g so với phiếu ngày {date} |
| Visit results, mother and baby apart (proposed D-146) | See the baby's measurements and the ultrasound image | Xem chỉ số của con và ảnh siêu âm |
| Chatbot companion phases 2 – 3 (proposed D-151, D-152) | This week · week {week}: {topic} | Tuần này · tuần {week}: {topic} |
| Chatbot companion phases 2 – 3 (proposed D-151, D-152) | Write in my diary | Ghi nhật ký |
| Chatbot companion phases 2 – 3 (proposed D-151, D-152) | Her mood, last {n} days | Tâm trạng của mẹ {n} ngày qua |
| Chatbot companion phases 2 – 3 (proposed D-151, D-152) | {low} of {n} days Worried · {chosen} days chosen | {low}/{n} ngày Lo lắng · {chosen} ngày có chọn |
| Chatbot companion phases 2 – 3 (proposed D-151, D-152) | not chosen | chưa chọn |
| Chatbot companion phases 2 – 3 (proposed D-151, D-152) | She has not chosen a mood in these days. | Mẹ chưa chọn tâm trạng ngày nào trong khoảng này. |
| Chatbot companion phases 2 – 3 (proposed D-151, D-152) | Chosen by the mother on Home, in her diary or in the chatbot. Not a screening result. | Mẹ tự chọn ở Trang chủ, trong nhật ký hoặc trong chatbot. Đây không phải kết quả sàng lọc. |
| Mood sharing consent (proposed D-153) | She has not chosen to share her mood with the care team. | Mẹ chưa chọn chia sẻ tâm trạng với nhân viên y tế. |
| Mood sharing consent (proposed D-153) | Share my mood with my nurse and doctor | Chia sẻ tâm trạng với y tá và bác sĩ |
| Mood sharing consent (proposed D-153) | They see only the mood you choose each day, for the last 14 days, never your diary. You can turn it off at any time. | Y tá và bác sĩ chỉ thấy tâm trạng mẹ chọn mỗi ngày trong 14 ngày gần nhất, không thấy nhật ký. Mẹ có thể tắt bất cứ lúc nào. |
| Mood sharing consent (proposed D-153) | Your nurse and doctor can see the mood you choose. Change this in Profile. | Y tá và bác sĩ của mẹ xem được tâm trạng mẹ chọn. Mẹ đổi trong Hồ sơ. |
| Mood sharing consent (proposed D-153) | Only you see the mood you choose, unless you share it in Profile. | Chỉ mẹ thấy tâm trạng mẹ chọn, trừ khi mẹ bật chia sẻ trong Hồ sơ. |
| Mood sharing consent (proposed D-153) | Only the nurse who takes this case, the head nurse and her doctor see her mood. | Chỉ y tá nhận ca này, y tá trưởng và bác sĩ phụ trách của mẹ xem được tâm trạng. |
| Home tour (proposed D-158) | Step {n} of {total} | Bước {n}/{total} |
| Home tour (proposed D-158) | Show the app tour again | Xem lại hướng dẫn sử dụng |
| Clinical web look (proposed D-159) | Work | Làm việc |
| Clinical web look (proposed D-159) | System | Hệ thống |
| Clinical web look (proposed D-159) | Hide menu | Ẩn menu |
| Clinical web look (proposed D-159) | Show menu | Hiện menu |
| Clinical web look (proposed D-159) | Next step | Bước tiếp theo |
| Clinical web look (proposed D-159) | Readings | Chỉ số |
| Clinical web look (proposed D-159) | Pregnancy details | Thai kỳ |
| Clinical web per design 22/12 (proposed D-171) | Coordinate | Điều phối |
| Clinical web per design 22/12 (proposed D-171) | Follow-up | Theo dõi |
| Clinical web per design 22/12 (proposed D-171) | To handle | Cần xử lý |
| Clinical web per design 22/12 (proposed D-171) | Sort: Due soonest | Sắp xếp: Sắp quá hạn |
| Clinical web per design 22/12 (proposed D-171) | Handle each case within its limit: Urgent {u} min, High {h} min, Routine {r} min. Past it, the case goes to the head nurse. | Mỗi ca cần được xử lý trong hạn: Khẩn {u} phút, Cao {h} phút, Thường {r} phút. Quá hạn, ca chuyển lên điều dưỡng trưởng. |
| Clinical web per design 22/12 (proposed D-171) | {t} left | còn {t} |
| Clinical web per design 22/12 (proposed D-171) | reminded {n} times | đã nhắc {n} lần |
| Clinical web per design 22/12 (proposed D-171) | Doctor: {name} | Bác sĩ: {name} |
| Clinical web per design 22/12 (proposed D-171) | Waiting for the head nurse | Chờ điều dưỡng trưởng giao |
| Clinical web per design 22/12 (proposed D-171) | This case is now with another doctor | Ca này đã giao cho bác sĩ khác |
| Clinical web per design 22/12 (proposed D-171) | You no longer need to answer it. It stays visible to the doctor who has it now. | Bác sĩ không cần xử lý ca này nữa. Ca hiện do bác sĩ ở trên phụ trách. |
| Clinical web per design 22/12 (proposed D-171) | Urgent case you hold is not handled yet | Ca khẩn bạn đã nhận chưa được xử lý |
| Clinical web per design 22/12 (proposed D-171) | Reminder: a case you hold is not handled yet | Nhắc: ca bạn đã nhận chưa được xử lý |
| Clinical web per design 22/12 (proposed D-171) | Reminder {k} | Nhắc lần {k} |
| Clinical web per design 22/12 (proposed D-171) | {t} left before it goes to the head nurse | còn {t} trước khi chuyển điều dưỡng trưởng |
| Clinical web per design 22/12 (proposed D-171) | Open case now | Mở ca ngay |
| Clinical web per design 22/12 (proposed D-171) | Seen | Đã thấy |
| Clinical web per design 22/12 (proposed D-171) | “Seen” only closes this reminder. If the case is still not handled, it shows again in {n} min. | Bấm “Đã thấy” chỉ đóng thông báo này. Nếu ca vẫn chưa xử lý, thông báo sẽ hiện lại sau {n} phút. |
| Clinical web per design 22/12 (proposed D-171) | {n} cases need you to assign them | {n} ca cần bạn giao |
| Clinical web per design 22/12 (proposed D-171) | Tap “Assign to …” to give a case to the nurse with the least work. Urgent cases are at the top. | Bấm nút “Giao cho …” để giao cho người đang ít việc nhất. Ca khẩn ở trên cùng. |
| Clinical web per design 22/12 (proposed D-171) | Someone else | Người khác |
| Clinical web per design 22/12 (proposed D-171) | Handle it myself | Tự xử lý |
| Clinical web per design 22/12 (proposed D-171) | Assigning to {name} | Đang giao cho {name} |
| Clinical web per design 22/12 (proposed D-171) | Who is free | Ai đang rảnh |
| Clinical web per design 22/12 (proposed D-171) | Cannot be given now | Không giao được lúc này |
| Clinical web per design 22/12 (proposed D-171) | you | bạn |
| Clinical web per design 22/12 (proposed D-171) | Nobody has taken it | Chưa ai nhận |
| Clinical web per design 22/12 (proposed D-171) | Dr. {name} did not answer in time | BS. {name} chưa xử lý kịp |
| Clinical web per design 22/12 (proposed D-171) | {name} did not handle it in time | {name} chưa xử lý kịp |
| Clinical web per design 22/12 (proposed D-171) | No action in time: back to you | Chưa xử lý kịp: ca về lại bạn |
| Clinical web per design 22/12 (proposed D-171) | {name} has not acknowledged it | {name} chưa nhận ca |
| Clinical web per design 22/12 (proposed D-171) | {name} took it, no action in time | {name} đã nhận, chưa xử lý kịp |
| Clinical web per design 22/12 (proposed D-171) | Cases given to you. | Các ca được giao cho bạn. |
| Clinical web per design 22/12 (proposed D-171) | {n} new | {n} mới |
| Clinical web per design 22/12 (proposed D-171) | Given by {name} | Giao bởi {name} |
| Clinical web per design 22/12 (proposed D-171) | Given by the system | Hệ thống tự giao |
| Clinical web per design 22/12 (proposed D-171) | Given to someone else | Đã giao cho người khác |
| Clinical web per design 22/12 (proposed D-171) | Sound for urgent cases is off | Âm báo ca khẩn đang tắt |
| Clinical web per design 22/12 (proposed D-171) | Turn on | Bật ngay |
| Clinical web per design 22/12 (proposed D-171) | Later | Để sau |
| Clinical web per design 22/12 (proposed D-171) | Turn it on so you hear a new urgent case even when this tab is in the background. | Bật để nghe thấy ca khẩn mới ngay cả khi bạn đang mở tab khác. |
| Audit fixes 22/12 (proposed D-172 – D-174) | Many questions were sent in a short time. Wait a minute, then send this one again. | Vừa có nhiều câu hỏi được gửi trong thời gian ngắn. Mẹ đợi một phút rồi gửi lại câu này nhé. |
| Audit fixes 22/12 (proposed D-172 – D-174) | What you type to the AI assistant may be sent, with your pregnancy week, to an outside AI service (Groq or Google) to write the reply. Your name and medical record are not sent; please do not type them. | Nội dung mẹ nhắn cho trợ lý AI có thể được gửi, kèm tuần thai, tới dịch vụ AI bên ngoài (Groq hoặc Google) để soạn câu trả lời. Tên và hồ sơ khám của mẹ không được gửi; mẹ đừng nhập các thông tin này nhé. |
| Instructions per visit 22/12 (D-175) | Mothers after a visit | Các mẹ sau khám |
| Instructions per visit 22/12 (D-175) | Instructions to review | Chỉ dẫn cần xem lại |
| Instructions per visit 22/12 (D-175) | View › | Xem › |
| Instructions per visit 22/12 (D-175) | Continue | Tiếp tục |
| Instructions per visit 22/12 (D-175) | Stop | Ngừng |
| Instructions per visit 22/12 (D-175) | Other metrics | Chỉ số khác |
| Instructions per visit 22/12 (D-175) | Your doctor changed the metrics to watch | Bác sĩ đã thay đổi chỉ số cần theo dõi |
| Instructions per visit 22/12 (D-175) | Continue, edit or stop | Tiếp tục, sửa hoặc ngừng |
| Instructions per visit 22/12 (D-175) | Add another metric | Thêm chỉ số khác |
| Instructions per visit 22/12 (D-175) | Instructions saved. | Đã lưu chỉ dẫn. |
| Instructions per visit 22/12 (D-175) | At most 1000 characters (D-46) | Tối đa 1000 ký tự (D-46) |
| Instructions per visit 22/12 (D-175) | Unknown guidance template | Không tìm thấy mẫu hướng dẫn |
| Instructions per visit 22/12 (D-175) | Choose a group-2 metric | Hãy chọn huyết áp, đường huyết hoặc protein niệu |
| Instructions per visit 22/12 (D-175) | Choose Continue, Edit or Stop | Hãy chọn Tiếp tục, Sửa hoặc Ngừng |
| Instructions per visit 22/12 (D-175) | No mother in your care has had a visit yet. | Chưa có mẹ nào bạn phụ trách đã đi khám. |
| Instructions per visit 22/12 (D-175) | After each visit, continue, edit or stop what the mother watches at home. Without a choice, the earlier instructions stay. | Sau mỗi lần khám, hãy tiếp tục, sửa hoặc ngừng chỉ số mẹ theo dõi tại nhà. Nếu chưa chọn, chỉ dẫn cũ giữ nguyên. |
| Instructions per visit 22/12 (D-175) | Without a choice, the earlier instruction stays. The mother gets one notice when you add, edit or stop a metric. | Nếu chưa chọn, chỉ dẫn cũ giữ nguyên. Mẹ nhận một thông báo khi bạn thêm, sửa hoặc ngừng chỉ số. |
| Instructions per visit 22/12 (D-175) | The newest value is outside the threshold. I still want to stop this metric. | Giá trị mới nhất nằm ngoài ngưỡng. Tôi vẫn muốn ngừng chỉ số này. |
| Instructions per visit 22/12 (D-175) | The newest value is outside the threshold: confirm that you want to stop this metric. | Giá trị mới nhất nằm ngoài ngưỡng: hãy xác nhận bạn muốn ngừng chỉ số này. |
| Instructions per visit 22/12 (D-175) | These instructions were changed on another screen. Nothing was saved: check them and choose again. | Chỉ dẫn đã được thay đổi ở màn hình khác. Chưa lưu gì: hãy kiểm tra và chọn lại. |
| Instructions per visit 22/12 (D-175) | Only a doctor can add or edit Doctor's instructions | Chỉ bác sĩ mới được thêm hoặc sửa chỉ dẫn của bác sĩ |
| Instructions per visit 22/12 (D-175) | Past the week {n} check-up, no new visit | Đã qua mốc khám tuần {n}, chưa có lần khám mới |
| Instructions per visit 22/12 (D-175) | You are always told when your doctor changes the metrics to watch. | Mẹ luôn được báo khi bác sĩ thay đổi chỉ số cần theo dõi. |
| Fever hint 22/12 (proposed D-176) | Send to a nurse | Gửi cho y tá |
| Fever hint 22/12 (proposed D-176) | Send it to a nurse: the form is already filled in, you only check it and send. | Mẹ gửi cho y tá nhé: phiếu đã điền sẵn, mẹ chỉ cần xem lại rồi gửi. |
| Fever hint 22/12 (proposed D-176) | Temperature {value}, measured at {time} | Nhiệt độ {value}, đo lúc {time} |
| Fever hint 22/12 (proposed D-179) | You already sent this reading to a nurse. | Mẹ đã gửi lần đo này cho y tá rồi. |
| Onboarding 22/12 (proposed D-180) | Your report | Báo cáo của mẹ |
| Onboarding 22/12 (proposed D-180) | Emergency: call 115 | Khẩn cấp: gọi 115 |
| Onboarding 22/12 (proposed D-180) | Enter your due date | Nhập ngày dự sinh |
| Onboarding 22/12 (proposed D-180) | so that you do not register again | để mẹ không phải đăng ký lại |
| Onboarding 22/12 (proposed D-180) | so that your profile is right | để hồ sơ của mẹ đúng thông tin |
| Onboarding 22/12 (proposed D-180) | to find your own record | để tìm đúng hồ sơ của mẹ |
| Onboarding 22/12 (proposed D-180) | to show your blood pressure, fetal heart rate and ultrasound images | để hiện huyết áp, tim thai và ảnh siêu âm |
| Onboarding 22/12 (proposed D-180, D-187) | From your record at Thu Cuc. Check that it is right. | Theo hồ sơ khám ở Thu Cúc, mẹ xem lại nhé. |
| Onboarding 22/12 (proposed D-180) | Add height and weight | Thêm chiều cao, cân nặng |
| Onboarding guide 23/12 (proposed D-186) | Grow with your baby, week by week | Cùng con lớn từng tuần |
| Onboarding guide 23/12 (proposed D-186) | See your week and ultrasound images, and write a diary for your baby. | Xem tuần thai, ảnh siêu âm và viết nhật ký cho con. |
| Onboarding guide 23/12 (proposed D-186) | Visit results come to the app | Kết quả khám tự về app |
| Onboarding guide 23/12 (proposed D-186) | Blood pressure, fetal heart rate, ultrasound images and check-up reminders come from Thu Cuc. You do not type them again. | Huyết áp, tim thai, siêu âm và nhắc lịch khám từ Thu Cúc. Mẹ không phải nhập lại. |
| Onboarding guide 23/12 (proposed D-186) | Something feels wrong? Tell a nurse | Thấy không ổn, báo y tá |
| Onboarding guide 23/12 (proposed D-186) | Send a symptom or a value you measured. A nurse at Thu Cuc sees it and answers you. | Gửi triệu chứng hoặc chỉ số mẹ đo được. Y tá Thu Cúc sẽ xem và trả lời. |
| Onboarding guide 23/12 (proposed D-186) | Any question? Ask the chatbot | Thắc mắc gì, hỏi chatbot |
| Onboarding guide 23/12 (proposed D-186) | Ask about pregnancy at any time. The chatbot does not replace your doctor's advice. | Hỏi về thai kỳ bất cứ lúc nào. Chatbot không thay lời khuyên của bác sĩ. |
| Onboarding guide 23/12 (proposed D-186) | A pregnant mother and her baby | Mẹ bầu và em bé |
| Onboarding guide 23/12 (proposed D-186) | Hi, Mom! | Chào mẹ! |
| Consent and setup 23/12 (proposed D-187) | Last period | Kỳ kinh cuối |
| Consent and setup 23/12 (proposed D-187) | The first day of bleeding of your most recent period. | Ngày đầu tiên ra kinh của lần gần nhất. |
| Consent and setup 23/12 (proposed D-187) | Choose the date and your week shows here. | Mẹ chọn ngày, tuần thai sẽ hiện ở đây. |
| App tour 23/12 (proposed D-188) | Every day | Mỗi ngày |
| App tour 23/12 (proposed D-188) | Write a diary for your baby | Viết nhật ký cho con |
| App tour 23/12 (proposed D-188) | Tap a face, then write a few lines. You can add a photo of your bump and your weight. | Chạm một gương mặt, rồi viết vài dòng. Mẹ thêm được ảnh bụng bầu và cân nặng. |
| App tour 23/12 (proposed D-188) | When you need a check-up | Khi cần đi khám |
| App tour 23/12 (proposed D-188) | See and book your visits | Xem và đặt lịch khám |
| App tour 23/12 (proposed D-188) | Your next visit and the ones your doctor asks for are here. You book in the app. | Lịch sắp tới và lịch bác sĩ hẹn đều nằm ở đây. Mẹ đặt lịch ngay trong app. |
| App tour 23/12 (proposed D-188) | When something feels wrong | Khi thấy không ổn |
| App tour 23/12 (proposed D-188) | Tell a nurse | Báo cho y tá |
| App tour 23/12 (proposed D-188) | Choose a symptom or enter the value you measured, then send it. A nurse at Thu Cuc reads it and answers. | Chọn triệu chứng hoặc nhập số vừa đo, rồi bấm gửi. Y tá Thu Cúc sẽ xem và trả lời. |
| App tour 23/12 (proposed D-188) | In an emergency, call 115 first. | Khẩn cấp thì gọi 115 trước. |
| App tour 23/12 (proposed D-188) | After each visit | Sau mỗi lần khám |
| App tour 23/12 (proposed D-188) | See your baby's values and yours | Xem chỉ số của con và mẹ |
| App tour 23/12 (proposed D-188) | Thu Cuc sends the results here, you do not type them again. Tap a box to see earlier visits. | Thu Cúc gửi kết quả về đây, mẹ không cần nhập lại. Chạm một ô để xem các lần trước. |
| App tour 23/12 (proposed D-188) | Every week | Mỗi tuần |
| App tour 23/12 (proposed D-188) | See how your baby grows | Xem con lớn đến đâu |
| App tour 23/12 (proposed D-188) | Open it to see how big your baby is this week. Past diary entries and ultrasound images are here too. | Mở ra là biết tuần này bé to cỡ nào. Nhật ký và ảnh siêu âm cũ cũng ở đây. |
| App tour 23/12 (proposed D-188) | When you have a question | Khi thắc mắc |
| App tour 23/12 (proposed D-188) | Ask the chatbot | Hỏi chatbot |
| App tour 23/12 (proposed D-188) | Food, sleep, daily activities: just ask. When it is about your own health, the chatbot offers to send it to a nurse. | Ăn gì, ngủ sao, đi lại thế nào, mẹ cứ hỏi. Câu nào về sức khỏe của riêng mẹ, chatbot sẽ đề nghị chuyển cho y tá. |
| App tour 23/12 (proposed D-188) | When you see a red number | Khi có số đỏ |
| App tour 23/12 (proposed D-188) | Read what your doctor and nurse sent | Đọc tin của bác sĩ, y tá |
| App tour 23/12 (proposed D-188) | Answers, visit results and visit reminders all come to Notifications. The red number counts what you have not read. | Câu trả lời, kết quả khám và nhắc lịch đều về mục Thông báo. Số đỏ là số tin mẹ chưa đọc. |
| App tour 23/12 (proposed D-188) | When you forget how | Khi quên cách dùng |
| App tour 23/12 (proposed D-188) | Open Profile | Mở Hồ sơ |
| App tour 23/12 (proposed D-188) | See this guide again here. You can also save your diary as a PDF album. | Mẹ xem lại hướng dẫn này ở đây. Nhật ký của mẹ cũng lưu được thành album PDF. |
| App tour 23/12 (proposed D-188) | Just remember 4 things | Mẹ chỉ cần nhớ 4 điều |
| App tour 23/12 (proposed D-188) | Write your diary | Viết nhật ký |
| App tour 23/12 (proposed D-188) | Something feels wrong | Thấy không ổn |
| App tour 23/12 (proposed D-188) | You have a question | Thắc mắc |
| App tour 23/12 (proposed D-188) | Emergency | Khẩn cấp |
| App tour 23/12 (proposed D-188) | Call 115 | Gọi 115 |
| App tour 23/12 (proposed D-188) | Start using the app | Bắt đầu dùng |
| App tour 23/12 (proposed D-188) | Forgot something? Open Profile and tap “Show the app tour again”. | Quên thì mở Hồ sơ, bấm “Xem lại hướng dẫn sử dụng”. |
| Understood 22/12 (proposed D-181) | You told the care team you understood · {time} | Mẹ đã báo đã hiểu · {time} |
| Understood 22/12 (proposed D-181) | Back to notifications | Về Thông báo |
| Understood 22/12 (proposed D-181) | Mother understood · {time} | Mẹ đã hiểu · {time} |
| Home visit card 23/12 (proposed D-181) | Booked visit | Lịch mẹ đã đặt |
| Visits and booking 23/12 (proposed D-189) | Your doctor asks for an earlier visit | Bác sĩ hẹn khám sớm |
| Visits and booking 23/12 (proposed D-189) | The hospital asks for an earlier visit | Bệnh viện hẹn khám sớm |
| Visits and booking 23/12 (proposed D-189) | See visit details | Xem chi tiết |
| Visits and booking 23/12 (proposed D-189) | All visits | Tất cả lịch khám |
| Visits and booking 23/12 (proposed D-189) | Per the {source} | Theo {source} |
| Visits and booking 23/12 (proposed D-189) | In {n} weeks | Còn {n} tuần |
| Visits and booking 23/12 (proposed D-189) | Appointment details | Chi tiết lịch khám |
| Visits and booking 23/12 (proposed D-189) | Change or cancel in the TCI app ↗ | Đổi hoặc hủy trong app TCI ↗ |
| Home visit card 23/12 (proposed D-190) | Do not book | Không đặt |
| Home visit card 23/12 (proposed D-190) | Not booking this visit? | Mẹ không đặt lịch này? |
| Home visit card 23/12 (proposed D-190) | The card leaves Home. You can still book it in All visits until {day}. | Thẻ sẽ ẩn khỏi Trang chủ. Đến hết {day}, mẹ vẫn đặt được trong mục Lịch khám. |
| Home visit card 23/12 (proposed D-190) | If you feel unwell, call the hospital. | Nếu thấy không khỏe, mẹ gọi bệnh viện nhé. |
| Baby picture 23/12 (proposed D-192) | Touch the baby | Chạm vào em bé |
| Baby picture 23/12 (proposed D-192) | Touch me, Mum! | Mẹ chạm vào con đi! |
| Baby picture 23/12 (proposed D-192) | Hello Mum! | Con chào mẹ! |
| Baby picture 23/12 (proposed D-192) | I love you, Mum! | Con yêu mẹ! |
| Baby picture 23/12 (proposed D-192) | I am growing every day! | Con đang lớn từng ngày! |
| Home, warmer (proposed D-193) | Today is your due date, you will meet your baby soon! | Hôm nay là ngày dự sinh, mẹ sắp được gặp con rồi! |
| Home, warmer (proposed D-193) | Time for your first check-up, Mum! | Mẹ đi khám thai lần đầu nhé! |
| Home, warmer (proposed D-193) | Go as early as you can, by week {n} at the latest | Nên đi sớm, muộn nhất là tuần {n} |
| Baby's values on Home (proposed D-195) | History | Lịch sử |
| Baby's values on Home (proposed D-195) | beats/min | nhịp/phút |
| Baby's values on Home (proposed D-195) | Reference range | Khoảng tham khảo |
| Heartbeat on Home (proposed D-218) | Listen to the simulated heartbeat | Nghe nhịp tim mô phỏng của con |
| Heartbeat on Home (proposed D-218) | Listen | Nghe |
| Heartbeat on Home (proposed D-218) | Stop the sound | Dừng |
| Heartbeat on Home (proposed D-218) | Simulated sound, at the rate measured on {date}. This is not your baby's heartbeat right now; do not use it to follow your baby's health. | Âm thanh mô phỏng theo số đo ngày {date}. Đây không phải nhịp tim của con lúc này, mẹ không dùng để theo dõi sức khỏe của con. |
| Baby's values on Home (proposed D-195) | {delta} g from {date} | {delta} g từ {date} |
| Baby's values on Home (proposed D-195) | From the visit on {date} | Theo lần khám {date} |
| Nurse screens per template 22/12 (proposed D-182) | My work | Việc của tôi |
| Nurse screens per template 22/12 (proposed D-182) | My shift | Ca trực của tôi |
| Nurse screens per template 22/12 (proposed D-182) | Sign out | Đăng xuất |
| Nurse screens per template 22/12 (proposed D-182) | Updates by itself · {time} | Tự động cập nhật · {time} |
| Nurse screens per template 22/12 (proposed D-182) | under 1 min | dưới 1 phút |
| Nurse screens per template 22/12 (proposed D-182) | {t} ago | {t} trước |
| Nurse screens per template 22/12 (proposed D-182) | {n} mothers have urgent cases waiting for you to accept | {n} mẹ có ca khẩn chờ bạn nhận |
| Nurse screens per template 22/12 (proposed D-182) | Accept within {n} min. Past it, the case goes to another nurse. | Nhận trong {n} phút. Quá {n} phút, ca chuyển cho y tá khác. |
| Nurse screens per template 22/12 (proposed D-182) | {n} urgent or high-level cases nobody has taken | {n} ca Khẩn hoặc Cao chưa ai nhận |
| Nurse screens per template 22/12 (proposed D-182) | given {t} ago | giao {t} trước |
| Nurse screens per template 22/12 (proposed D-182) | given by the head nurse {t} ago | ĐDT giao {t} trước |
| Nurse screens per template 22/12 (proposed D-182) | {t} left to accept | Còn {t} để nhận |
| Nurse screens per template 22/12 (proposed D-182) | {t} left to handle | Còn {t} để xử lý |
| Nurse screens per template 22/12 (proposed D-182) | Past the time to accept | Quá hạn nhận |
| Nurse screens per template 22/12 (proposed D-182) | Past the time to handle | Quá hạn xử lý |
| Nurse screens per template 22/12 (proposed D-182) | Waiting for you to accept | Chờ bạn nhận |
| Nurse screens per template 22/12 (proposed D-182) | Answered, not closed yet | Đã trả lời mẹ, chưa đóng ca |
| Nurse screens per template 22/12 (proposed D-182) | sent {t} ago | mẹ gửi {t} trước |
| Nurse screens per template 22/12 (proposed D-182) | sent {time} | mẹ gửi {time} |
| Nurse screens per template 22/12 (proposed D-182) | Accept case | Nhận ca |
| Nurse screens per template 22/12 (proposed D-182) | Accept {n} cases | Nhận {n} ca |
| Nurse screens per template 22/12 (proposed D-182) | View case | Xem ca |
| Nurse screens per template 22/12 (proposed D-182) | Do now | Làm ngay |
| Nurse screens per template 22/12 (proposed D-182) | Urgent cases waiting for you to accept | Ca khẩn đang chờ bạn nhận |
| Nurse screens per template 22/12 (proposed D-182) | No urgent case is waiting | Không có ca khẩn chờ nhận |
| Nurse screens per template 22/12 (proposed D-182) | Yours to handle | Cần bạn xử lý |
| Nurse screens per template 22/12 (proposed D-182) | High and Routine cases, not finished | Ca Cao và Thường, chưa xử lý xong |
| Nurse screens per template 22/12 (proposed D-182) | {n} urgent cases accepted | {n} ca khẩn đã nhận |
| Nurse screens per template 22/12 (proposed D-182) | With the doctor | Đang chờ bác sĩ |
| Nurse screens per template 22/12 (proposed D-182) | You passed them on | Bạn đã chuyển |
| Nurse screens per template 22/12 (proposed D-182) | {n} cases overdue | {n} ca quá hạn |
| Nurse screens per template 22/12 (proposed D-182) | Newest case first. | Ca mới nhất ở trên. |
| Nurse screens per template 22/12 (proposed D-182) | Urgent cases first, then the newest. | Ca khẩn ở trên, rồi đến ca mới nhất. |
| Nurse screens per template 22/12 (proposed D-182) | Open the case list | Mở danh sách ca |
| Nurse screens per template 22/12 (proposed D-182) | Nothing left to handle. | Không còn ca nào cần xử lý. |
| Nurse screens per template 22/12 (proposed D-182) | See {n} more cases | Xem thêm {n} ca |
| Nurse screens per template 22/12 (proposed D-182) | You have passed these on. Overdue cases first. | Bạn đã chuyển xong. Ca quá hạn ở trên. |
| Nurse screens per template 22/12 (proposed D-182) | Waiting for Dr. {name} | Chờ BS. {name} |
| Nurse screens per template 22/12 (proposed D-182) | Waiting for any doctor | Chờ bác sĩ nhận |
| Nurse screens per template 22/12 (proposed D-182) | A doctor answered | Bác sĩ đã trả lời |
| Nurse screens per template 22/12 (proposed D-182) | Overdue | Quá hạn |
| Nurse screens per template 22/12 (proposed D-182) | passed on {t} ago | chuyển {t} trước |
| Nurse screens per template 22/12 (proposed D-182) | closed {time} | đóng ca {time} |
| Nurse screens per template 22/12 (proposed D-182) | Done today | Đã xong hôm nay |
| Nurse screens per template 22/12 (proposed D-182) | Latest: {name} | Gần nhất: {name} |
| Nurse screens per template 22/12 (proposed D-182) | closed by the doctor at {time} | bác sĩ đóng ca lúc {time} |
| Nurse screens per template 22/12 (proposed D-182) | closed by you at {time} | bạn đóng ca lúc {time} |
| Nurse screens per template 22/12 (proposed D-182) | closed by a nurse at {time} | y tá đóng ca lúc {time} |
| Nurse screens per template 22/12 (proposed D-182) | See {n} cases | Xem {n} ca |
| Nurse screens per template 22/12 (proposed D-182) | No case closed yet today. | Hôm nay chưa đóng ca nào. |
| Nurse screens per template 22/12 (proposed D-182) | Every case given to you. | Mọi ca được giao cho bạn. |
| Nurse screens per template 22/12 (proposed D-182) | Source: {x} | Nguồn: {x} |
| Nurse screens per template 22/12 (proposed D-182) | Level: {x} | Mức độ: {x} |
| Nurse screens per template 22/12 (proposed D-182) | Day: {x} | Ngày: {x} |
| Nurse screens per template 22/12 (proposed D-182) | Day sent | Ngày gửi |
| Nurse screens per template 22/12 (proposed D-182) | Problem | Vấn đề |
| Nurse screens per template 22/12 (proposed D-182) | Time limit | Hạn xử lý |
| Nurse screens per template 22/12 (proposed D-182) | {n} cases of one mother | {n} ca của 1 mẹ |
| Nurse screens per template 22/12 (proposed D-182) | Urgent {u} min · High {h} min · Routine {r} min. Past it, the case goes to the head nurse. | Khẩn {u} phút · Cao {h} phút · Thường {r} phút. Quá hạn, ca chuyển lên điều dưỡng trưởng. |
| Nurse screens per template 22/12 (proposed D-182) | What is new on your cases, newest first. | Việc mới liên quan đến ca của bạn, mới nhất ở trên. |
| Nurse screens per template 22/12 (proposed D-182) | Show | Hiển thị |
| Nurse screens per template 22/12 (proposed D-182) | Only open cases | Chỉ việc còn mở |
| Nurse screens per template 22/12 (proposed D-182) | Yesterday | Hôm qua |
| Nurse screens per template 22/12 (proposed D-182) | Earlier | Trước đó |
| Nurse screens per template 22/12 (proposed D-182) | Head nurse {name} | Điều dưỡng trưởng {name} |
| Nurse screens per template 22/12 (proposed D-182) | The system | Hệ thống |
| Nurse screens per template 22/12 (proposed D-182) | {who} gave you the case of {mother}: {problem} | {who} giao cho bạn ca của {mother}: {problem} |
| Nurse screens per template 22/12 (proposed D-182) | past its limit | quá hạn phản hồi |
| Nurse screens per template 22/12 (proposed D-182) | in time | kịp hạn |
| Nurse screens per template 22/12 (proposed D-182) | The case of {mother} was {late} and went to the head nurse | Ca của {mother} đã {late} và được báo lên điều dưỡng trưởng |
| Nurse screens per template 22/12 (proposed D-182) | The case of {mother} was {late} and went to {who} | Ca của {mother} đã {late} và được chuyển cho {who} |
| Nurse screens per template 22/12 (proposed D-182) | The case of {mother} was {late} and went to the doctors | Ca của {mother} đã {late} và được chuyển cho các bác sĩ |
| Nurse screens per template 22/12 (proposed D-182) | The doctor did not answer the case of {mother} {late}: it went to the head nurse | Bác sĩ chưa trả lời ca của {mother} {late}, ca được báo lên điều dưỡng trưởng |
| Nurse screens per template 22/12 (proposed D-182) | {who} answered the case of {mother} ({problem}) | {who} đã trả lời ca của {mother} ({problem}) |
| Nurse screens per template 22/12 (proposed D-182) | The case of {mother} was closed by {who} | Ca của {mother} đã được {who} xử lý xong |
| Nurse screens per template 22/12 (proposed D-182) | You took the case of {mother}: {problem} | Bạn đã tự nhận ca của {mother}: {problem} |
| Nurse screens per template 22/12 (proposed D-182) | See the answer | Xem trả lời |
| Nurse screens per template 22/12 (proposed D-182) | Case not handled yet | Ca chưa được xử lý |
| Nurse screens per template 22/12 (proposed D-182) | Just now | Vừa xong |
| Nurse screens per template 22/12 (proposed D-182) | Left: {t} | Còn {t} |
| Nurse screens per template 22/12 (proposed D-182) | Minute {n}: to the head nurse | Phút {n}: chuyển điều dưỡng trưởng |
| Nurse screens per template 22/12 (proposed D-182) | Minute {n}: head nurse | Phút {n}: chuyển ĐDT |
| Nurse screens per template 22/12 (proposed D-182) | {n} urgent cases: {list} | {n} ca khẩn: {list} |
| Nurse screens per template 22/12 (proposed D-182) | See the list | Xem danh sách |
| Nurse screens per template 22/12 (proposed D-182) | Given to you | Giao cho bạn |
| Nurse screens per template 22/12 (proposed D-182) | Mother sent it | Mẹ gửi |
| Nurse screens per template 22/12 (proposed D-182) | The case was given to you at {time}; after {t} no guidance was sent and no doctor has it. | Ca được giao cho bạn lúc {time}, đã {t} chưa gửi hướng dẫn hoặc chuyển bác sĩ. |
| Nurse screens per template 22/12 (proposed D-182) | The mother sent it at {time}; after {t} no guidance was sent and no doctor has it. | Mẹ gửi lúc {time}, đã {t} chưa gửi hướng dẫn hoặc chuyển bác sĩ. |
| Nurse screens per template 22/12 (proposed D-182) | The case was given to you at {time}; after {t} the mother has no answer yet. | Ca được chuyển cho bạn lúc {time}, đã {t} chưa trả lời mẹ. |
| Nurse screens per template 22/12 (proposed D-182) | {n} min after it was given to you | {n} phút sau khi giao cho bạn |
| Nurse screens per template 22/12 (proposed D-182) | {n} min after the mother sent it | {n} phút sau khi mẹ gửi |
| Nurse screens per template 22/12 (proposed D-182) | You just started your shift. Turn the sound on? | Bạn vừa vào ca. Bật âm báo nhé? |
| Nurse screens per template 22/12 (proposed D-182) | It rings when a new urgent case comes, even while you are on another page. | Âm báo kêu khi có ca khẩn mới, kể cả khi bạn đang ở trang khác. |
| Nurse screens per template 22/12 (proposed D-182) | Turn on the sound | Bật âm báo |
| Nurse screens per template 22/12 (proposed D-182) | Previous week | Tuần trước |
| Nurse screens per template 22/12 (proposed D-182) | Next week | Tuần sau |
| Nurse screens per template 22/12 (proposed D-182) | Back to this week | Về tuần này |
| Nurse screens per template 22/12 (proposed D-182) | You are not on shift now | Bạn đang ngoài ca trực |
| Nurse screens per template 22/12 (proposed D-182) | {t} to go | Còn {t} |
| Nurse screens per template 22/12 (proposed D-182) | {t} late | trễ {t} |
| Nurse screens per template 22/12 (proposed D-182) | Day | Ngày |
| Nurse screens per template 22/12 (proposed D-182) | Night | Đêm |
| Nurse screens per template 22/12 (proposed D-182) | Started on time | Vào ca đúng giờ |
| Nurse screens per template 22/12 (proposed D-182) | Started {t} late | Vào ca trễ {t} |
| Nurse screens per template 22/12 (proposed D-182) | backup: Dr. {name} | phụ: BS. {name} |
| Nurse screens per template 22/12 (proposed D-182) | You are on the day shift | Bạn đang trực ca ngày |
| Nurse screens per template 22/12 (proposed D-182) | You are on the night shift | Bạn đang trực ca đêm |
| Nurse screens per template 22/12 (proposed D-182) | Your next shift | Ca tới của bạn |
| Nurse screens per template 22/12 (proposed D-182) | Both shifts | Cả hai ca |
| Nurse screens per template 22/12 (proposed D-182) | Night shift | Ca đêm |
| Nurse screens per template 22/12 (proposed D-182) | Day shift | Ca ngày |
| Nurse screens per template 22/12 (proposed D-182) | Staff | Nhân viên |
| Nurse screens per template 22/12 (proposed D-182) | {n} people | {n} người |
| Nurse screens per template 22/12 (proposed D-182) | Holding {n} cases | Đang giữ {n} ca |
| Nurse screens per template 22/12 (proposed D-182) | Holding | Đang giữ |
| Nurse screens per template 22/12 (proposed D-182) | {n} shifts this week | {n} ca tuần này |
| Nurse screens per template 22/12 (proposed D-182) | {n} shifts in the week | {n} ca trong tuần |
| Nurse screens per template 22/12 (proposed D-182) | In the week | Trong tuần |
| Nurse screens per template 22/12 (proposed D-182) | Days this week | Tuần này |
| Nurse screens per template 22/12 (proposed D-182) | since {time} | vào {time} |
| Nurse screens per template 22/12 (proposed D-182) | from {time} | từ {time} |
| Nurse screens per template 22/12 (proposed D-182) | Stepped away | Tạm vắng |
| Nurse screens per template 22/12 (proposed D-182) | Not on shift yet | Chưa vào ca |
| Nurse screens per template 22/12 (proposed D-182) | {n} min late | trễ {n} phút |
| Nurse screens per template 22/12 (proposed D-182) | Shift over | Đã xong ca |
| Nurse screens per template 22/12 (proposed D-182) | Shift | Ca trực |
| Nurse screens per template 22/12 (proposed D-182) | Nurse | Y tá |
| Nurse screens per template 22/12 (proposed D-182) | {n} urgent cases left for you to accept | Còn {n} ca khẩn chờ bạn nhận |
| Nurse screens per template 22/12 (proposed D-182) | and {n} more mothers | và {n} mẹ khác |
| Head nurse screens per canvas 22/12 (proposed D-183) | Give cases | Giao ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} cases are overdue | {n} ca đang quá hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} cases have no nurse | {n} ca chưa có người nhận |
| Head nurse screens per canvas 22/12 (proposed D-183) | No overdue case | Không có ca quá hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | The system already shares out the cases. Give an overdue one to someone else, or accept it yourself. | Hệ thống đã tự chia ca. Với ca quá hạn, bạn giao người khác hoặc bấm “Đã nhận” để tự xử lý. |
| Head nurse screens per canvas 22/12 (proposed D-183) | The system already shares out the cases. Every case is within its limit. | Hệ thống đã tự chia ca. Mọi ca đang được xử lý trong hạn. |
| Head nurse screens per canvas 22/12 (proposed D-183) | The case of {mother} was given to {name}. | Đã giao ca của {mother} cho {name}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | {mother} is with {name}, not accepted yet: {t}. | {mother} đã giao cho {name}, đang chờ nhận: {t}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | past its time | đã quá giờ nhận |
| Head nurse screens per canvas 22/12 (proposed D-183) | Change nurse | Đổi người |
| Head nurse screens per canvas 22/12 (proposed D-183) | A nurse let it run late | Y tá để quá hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | A doctor is slow to answer | Bác sĩ trả lời chậm |
| Head nurse screens per canvas 22/12 (proposed D-183) | Nobody has taken it yet | Chưa có người nhận |
| Head nurse screens per canvas 22/12 (proposed D-183) | {t} left before the system gives it on | còn {t} trước khi hệ thống tự giao lại |
| Head nurse screens per canvas 22/12 (proposed D-183) | Accepted | Đã nhận |
| Head nurse screens per canvas 22/12 (proposed D-183) | Give to someone else | Giao người khác |
| Head nurse screens per canvas 22/12 (proposed D-183) | Give to a nurse | Giao cho y tá |
| Head nurse screens per canvas 22/12 (proposed D-183) | An overdue case will show here. | Khi có ca quá hạn, ca sẽ hiện ở đây. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Who gets this case? | Giao ca này cho ai? |
| Head nurse screens per canvas 22/12 (proposed D-183) | Best match | Phù hợp nhất |
| Head nurse screens per canvas 22/12 (proposed D-183) | none urgent | không có ca khẩn |
| Head nurse screens per canvas 22/12 (proposed D-183) | has this case now | đang giữ ca này |
| Head nurse screens per canvas 22/12 (proposed D-183) | just let this case run late | vừa để quá hạn ca này |
| Head nurse screens per canvas 22/12 (proposed D-183) | Give to {name} | Giao cho {name} |
| Head nurse screens per canvas 22/12 (proposed D-183) | Ward overview | Tổng quan khoa |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} open cases | {n} ca đang mở |
| Head nurse screens per canvas 22/12 (proposed D-183) | tap to handle | bấm để xử lý |
| Head nurse screens per canvas 22/12 (proposed D-183) | Every case is within its limit | Mọi ca đang trong hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | Due soon | Sắp quá hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | the nearest in {t} | Gần nhất còn {t} |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} answered late | {n} ca bác sĩ trả lời chậm |
| Head nurse screens per canvas 22/12 (proposed D-183) | None late | Không có ca trả lời chậm |
| Head nurse screens per canvas 22/12 (proposed D-183) | {a} of {b} in time | {a} trên {b} ca đúng hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | Who holds how many cases | Ai đang giữ bao nhiêu ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | Whoever has an overdue case is on top. Red is urgent, orange is high, green is routine. | Người có ca quá hạn ở trên cùng. Đỏ là khẩn, cam là cao, xanh là thường. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Person | Người |
| Head nurse screens per canvas 22/12 (proposed D-183) | Urgent cases | Ca khẩn |
| Head nurse screens per canvas 22/12 (proposed D-183) | Longest wait | Ca chờ lâu nhất |
| Head nurse screens per canvas 22/12 (proposed D-183) | You | Bạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} overdue cases | {n} ca quá hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | within the limit | trong hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | View cases | Xem ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | A case not handled when its time is up goes to “Assign cases”. | Hết giờ mà chưa xử lý, ca sẽ chuyển sang màn Giao ca. |
| Head nurse screens per canvas 22/12 (proposed D-183) | No case is close to its limit. | Không có ca nào sắp quá hạn. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Still open | Đang mở |
| Head nurse screens per canvas 22/12 (proposed D-183) | With nurses | Y tá đang giữ |
| Head nurse screens per canvas 22/12 (proposed D-183) | With a nurse | Y tá đang giữ |
| Head nurse screens per canvas 22/12 (proposed D-183) | Every case of the ward. Tap “Change” to give a case to another nurse. | Mọi ca của khoa. Bấm Đổi để giao ca cho y tá khác. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Scope | Phạm vi |
| Head nurse screens per canvas 22/12 (proposed D-183) | Scope: {x} | Phạm vi: {x} |
| Head nurse screens per canvas 22/12 (proposed D-183) | Held by | Người giữ |
| Head nurse screens per canvas 22/12 (proposed D-183) | Held by: {x} | Người giữ: {x} |
| Head nurse screens per canvas 22/12 (proposed D-183) | Holder | Người giữ |
| Head nurse screens per canvas 22/12 (proposed D-183) | Every doctor | Mọi bác sĩ |
| Head nurse screens per canvas 22/12 (proposed D-183) | Change | Đổi |
| Head nurse screens per canvas 22/12 (proposed D-183) | Change who holds the case of {mother} | Đổi người giữ ca của {mother} |
| Head nurse screens per canvas 22/12 (proposed D-183) | Overdue {t} | Quá hạn {t} |
| Head nurse screens per canvas 22/12 (proposed D-183) | the doctor has not answered | bác sĩ chưa trả lời |
| Head nurse screens per canvas 22/12 (proposed D-183) | No limit running | Không tính hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | Handle | Xử lý |
| Head nurse screens per canvas 22/12 (proposed D-183) | Showing {a} of {b} cases. | Đang hiện {a} trên {b} ca. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Show more | Xem thêm |
| Head nurse screens per canvas 22/12 (proposed D-183) | The cases that need you, and what was done. Newest first. | Những ca cần bạn ra tay và việc đã xong. Mới nhất ở trên. |
| Head nurse screens per canvas 22/12 (proposed D-183) | To do | Cần làm |
| Head nurse screens per canvas 22/12 (proposed D-183) | Urgent case: | Ca khẩn: |
| Head nurse screens per canvas 22/12 (proposed D-183) | nobody has taken the case of {mother}. | chưa ai nhận ca của {mother}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Nobody has taken the case of {mother}. | Chưa ai nhận ca của {mother}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | the case of {mother} came back to you. | ca của {mother} đã chuyển về bạn. |
| Head nurse screens per canvas 22/12 (proposed D-183) | The case of {mother} came back to you. | Ca của {mother} đã chuyển về bạn. |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} did not answer the case of {mother} after {t}. | {name} chưa trả lời ca của {mother} sau {t}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} accepted the case of {mother} but did not handle it after {t}. | {name} đã nhận ca của {mother} nhưng chưa xử lý sau {t}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} did not accept the case of {mother} after {t}. | {name} chưa nhận ca của {mother} sau {t}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | The case of {mother} was given to you and waits for you to accept it. | Ca của {mother} được giao cho bạn, đang chờ bạn nhận. |
| Head nurse screens per canvas 22/12 (proposed D-183) | You gave the case of {mother} to {name}. | Bạn đã giao ca của {mother} cho {name}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Accepted. | Đã nhận. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Not accepted yet. | Chưa nhận. |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} answered the case of {mother}. | {name} đã trả lời ca của {mother}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | You closed the case of {mother}. | Bạn đã đóng ca của {mother}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} finished the case of {mother}. | {name} đã xử lý xong ca của {mother}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Numbers only, no mother is named. | Chỉ có số, không có tên mẹ. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Compared with the {n} days before. | So với {n} ngày trước đó. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Above-threshold cases answered within {m} min | Ca vượt ngưỡng phản hồi trong {m} phút |
| Head nurse screens per canvas 22/12 (proposed D-183) | No case yet | Chưa có ca nào |
| Head nurse screens per canvas 22/12 (proposed D-183) | Below the target of {n}% | Chưa đạt, mục tiêu từ {n}% |
| Head nurse screens per canvas 22/12 (proposed D-183) | On target, from {n}% | Đạt mục tiêu từ {n}% |
| Head nurse screens per canvas 22/12 (proposed D-183) | Above-threshold cases overdue, no answer yet | Ca vượt ngưỡng quá hạn, chưa phản hồi |
| Head nurse screens per canvas 22/12 (proposed D-183) | On target, 0 cases | Đạt mục tiêu 0 ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | The target is 0 cases | Mục tiêu là 0 ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} mothers | {n} mẹ |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} mothers have not agreed | {n} mẹ chưa đồng ý |
| Head nurse screens per canvas 22/12 (proposed D-183) | Mothers set up after agreeing | Mẹ thiết lập xong sau khi đồng ý |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} mothers not finished | {n} mẹ chưa xong |
| Head nurse screens per canvas 22/12 (proposed D-183) | Questions the chatbot answered itself | Chatbot tự trả lời được |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} questions got the nurse offer | {n} câu đề nghị gặp y tá |
| Head nurse screens per canvas 22/12 (proposed D-183) | Cases per day | Số ca mỗi ngày |
| Head nurse screens per canvas 22/12 (proposed D-183) | Cases over time | Số ca theo thời gian |
| Head nurse screens per canvas 22/12 (proposed D-183) | Day {d} | Ngày {d} |
| Head nurse screens per canvas 22/12 (proposed D-183) | This period | Kỳ này |
| Head nurse screens per canvas 22/12 (proposed D-183) | This period: {n} cases | Kỳ này: {n} ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | Period before: {n} cases | Kỳ trước: {n} ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | period before | kỳ trước |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} days before | {n} ngày trước đó |
| Head nurse screens per canvas 22/12 (proposed D-183) | First answer | Phản hồi đầu tiên |
| Head nurse screens per canvas 22/12 (proposed D-183) | Typical. The slowest: {t}. | Thường gặp. Nhóm chậm nhất: {t}. |
| Head nurse screens per canvas 22/12 (proposed D-183) | {level}: taken in time | {level}: nhận đúng hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | By level | Theo mức độ |
| Head nurse screens per canvas 22/12 (proposed D-183) | Cases | Số ca |
| Head nurse screens per canvas 22/12 (proposed D-183) | Taken in time | Nhận đúng hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | Against the period before | So với kỳ trước |
| Head nurse screens per canvas 22/12 (proposed D-183) | Typical answer | Phản hồi thường gặp |
| Head nurse screens per canvas 22/12 (proposed D-183) | Answered late | Trả lời trễ |
| Head nurse screens per canvas 22/12 (proposed D-183) | Take within {a} min, handle within {b} min | Nhận trong {a} phút, xử lý trong {b} phút |
| Head nurse screens per canvas 22/12 (proposed D-183) | Where cases are | Ca đang ở đâu |
| Head nurse screens per canvas 22/12 (proposed D-183) | Done | Đã xong |
| Head nurse screens per canvas 22/12 (proposed D-183) | How far mothers get in the app | Mẹ dùng app đến bước nào |
| Head nurse screens per canvas 22/12 (proposed D-183) | Agreed to the terms | Đồng ý điều khoản |
| Head nurse screens per canvas 22/12 (proposed D-183) | Set up the pregnancy profile | Thiết lập hồ sơ thai kỳ |
| Head nurse screens per canvas 22/12 (proposed D-183) | Sent at least 1 report | Gửi ít nhất 1 báo cáo |
| Head nurse screens per canvas 22/12 (proposed D-183) | Asked the chatbot | Hỏi chatbot |
| Head nurse screens per canvas 22/12 (proposed D-183) | Wrote in the diary | Viết nhật ký |
| Head nurse screens per canvas 22/12 (proposed D-183) | Chatbot, {n} questions | Chatbot, {n} câu hỏi |
| Head nurse screens per canvas 22/12 (proposed D-183) | Answered itself | Tự trả lời |
| Head nurse screens per canvas 22/12 (proposed D-183) | Offered a nurse | Đề nghị gặp y tá |
| Head nurse screens per canvas 22/12 (proposed D-183) | Held by the output check (all time) | Bị bộ kiểm tra giữ lại (toàn bộ thời gian) |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} gave no answer after {t} | {name} chưa trả lời sau {t} |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} did not handle it after {t} | {name} chưa xử lý sau {t} |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} did not accept it after {t} | {name} chưa nhận ca sau {t} |
| Head nurse screens per canvas 22/12 (proposed D-183) | {u} urgent, {h} high, {r} routine | {u} khẩn, {h} cao, {r} thường |
| Head nurse screens per canvas 22/12 (proposed D-183) | {n} new cases wait for you to accept | {n} ca mới chờ bạn nhận |
| Head nurse screens per canvas 22/12 (proposed D-183) | An urgent case is overdue | Ca khẩn đã quá hạn |
| Head nurse screens per canvas 22/12 (proposed D-183) | {name} has not started this shift, {n} min late. | {name} chưa vào ca này, trễ {n} phút. |
| Head nurse screens per canvas 22/12 (proposed D-183) | Last {n} days | {n} ngày |
| Doctor screens per canvas 23/12 (proposed D-184) | Add instruction | Thêm chỉ dẫn |
| Doctor screens per canvas 23/12 (proposed D-184) | Answer within {n} min. Past it, the case goes to the head nurse. | Trả lời trong {n} phút. Quá hạn, ca chuyển lên điều dưỡng trưởng. |
| Doctor screens per canvas 23/12 (proposed D-184) | Answered | Đã trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | Answered, waiting to be closed | Đã trả lời, chờ đóng ca |
| Doctor screens per canvas 23/12 (proposed D-184) | Cases passed or given to you, newest first. | Ca được chuyển hoặc giao cho bạn. Mới nhất ở trên. |
| Doctor screens per canvas 23/12 (proposed D-184) | Cases that are not closed always show. | Ca chưa đóng luôn hiện. |
| Doctor screens per canvas 23/12 (proposed D-184) | Day the case was closed | Ngày đóng ca |
| Doctor screens per canvas 23/12 (proposed D-184) | Closing the case takes away the mother's red flag. | Đóng ca sẽ gỡ cờ đỏ của mẹ. |
| Doctor screens per canvas 23/12 (proposed D-184) | Course | Diễn biến |
| Doctor screens per canvas 23/12 (proposed D-184) | Finished | Xong |
| Doctor screens per canvas 23/12 (proposed D-184) | Every case passed or given to you. | Mọi ca chuyển đến bạn. |
| Doctor screens per canvas 23/12 (proposed D-184) | For Dr. {name} | Thay BS. {name} |
| Doctor screens per canvas 23/12 (proposed D-184) | Guidance sent. Close the case when no more follow-up is needed | Đã gửi hướng dẫn. Đóng ca khi không cần theo dõi thêm |
| Doctor screens per canvas 23/12 (proposed D-184) | Head nurse {name} gives the case to another doctor. Until then, you can still answer the mother. | Điều dưỡng trưởng {name} sẽ giao ca cho bác sĩ khác. Trước lúc đó, bạn vẫn trả lời mẹ được. |
| Doctor screens per canvas 23/12 (proposed D-184) | Instructions for the mother to follow | Chỉ dẫn theo dõi cho mẹ |
| Doctor screens per canvas 23/12 (proposed D-184) | Minute {n}: the case goes to the head nurse. | Phút {n}, ca chuyển lên điều dưỡng trưởng. |
| Doctor screens per canvas 23/12 (proposed D-184) | No case in this tab. | Không có ca nào ở mục này. |
| Doctor screens per canvas 23/12 (proposed D-184) | No case is waiting for your answer. | Không có ca nào chờ bạn trả lời. |
| Doctor screens per canvas 23/12 (proposed D-184) | No head nurse is on shift: you answer for the ward | Không có điều dưỡng trưởng trong ca: bạn phụ trách cả khoa |
| Doctor screens per canvas 23/12 (proposed D-184) | Not answered | Chưa trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | Not opened by the mother yet | Mẹ chưa xem |
| Doctor screens per canvas 23/12 (proposed D-184) | Not the doctor on duty | Không phải bác sĩ trực |
| Doctor screens per canvas 23/12 (proposed D-184) | Note for the mother (how to measure, how often) | Ghi chú cho mẹ (cách đo, bao lâu một lần) |
| Doctor screens per canvas 23/12 (proposed D-184) | Nothing to do here | Không cần làm gì ở đây |
| Doctor screens per canvas 23/12 (proposed D-184) | Nurse passed it on | Y tá chuyển |
| Doctor screens per canvas 23/12 (proposed D-184) | On duty for Dr. {name} | Trực thay BS. {name} |
| Doctor screens per canvas 23/12 (proposed D-184) | Open and close | Xem và đóng |
| Doctor screens per canvas 23/12 (proposed D-184) | Optional. The app reminds the mother to report this metric. | Không bắt buộc. Mẹ được nhắc báo chỉ số này trong app. |
| Doctor screens per canvas 23/12 (proposed D-184) | Passed on by | Ai chuyển |
| Doctor screens per canvas 23/12 (proposed D-184) | Past the time to answer | Quá hạn trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | Past visits | Các lần khám |
| Doctor screens per canvas 23/12 (proposed D-184) | Read the report, then accept the case to answer the mother. | Đọc báo cáo, rồi nhận ca để trả lời mẹ. |
| Doctor screens per canvas 23/12 (proposed D-184) | Reminder {k} · This case has waited {gone} | Nhắc lần {k} · Ca này đã chờ {gone} |
| Doctor screens per canvas 23/12 (proposed D-184) | Reply to the mother | Trả lời mẹ |
| Doctor screens per canvas 23/12 (proposed D-184) | Reply to the mother now | Trả lời mẹ ngay |
| Doctor screens per canvas 23/12 (proposed D-184) | Say clearly what she should do and when she must come to the hospital. | Viết rõ mẹ cần làm gì và khi nào phải đến bệnh viện. |
| Doctor screens per canvas 23/12 (proposed D-184) | Send more guidance | Gửi thêm hướng dẫn |
| Doctor screens per canvas 23/12 (proposed D-184) | Sent at {time} · {t} ago. This page updates by itself when she opens it. | Gửi lúc {time} · {t} trước. Trang này tự cập nhật khi mẹ mở. |
| Doctor screens per canvas 23/12 (proposed D-184) | The app will remind the mother to report this metric. | Mẹ sẽ được nhắc báo chỉ số này trong app. |
| Doctor screens per canvas 23/12 (proposed D-184) | The case goes to the head nurse. Until it is given to another doctor, you can still answer the mother. | Ca chuyển lên điều dưỡng trưởng. Trước khi ca được giao cho bác sĩ khác, bạn vẫn trả lời mẹ được. |
| Doctor screens per canvas 23/12 (proposed D-184) | The case of {mother} was given to you: {why}. | Ca của {mother} được giao cho bạn vì {why}. |
| Doctor screens per canvas 23/12 (proposed D-184) | The case was given to you {gone} ago. | Ca được giao cho bạn {gone} trước. |
| Doctor screens per canvas 23/12 (proposed D-184) | The chatbot marked a danger sign, so the case had to go to a doctor. | Chatbot thấy dấu hiệu nguy hiểm nên bắt buộc chuyển bác sĩ. |
| Doctor screens per canvas 23/12 (proposed D-184) | The head nurse gives the case to another doctor. Until then, you can still answer the mother. | Điều dưỡng trưởng sẽ giao ca cho bác sĩ khác. Trước lúc đó, bạn vẫn trả lời mẹ được. |
| Doctor screens per canvas 23/12 (proposed D-184) | The mother has an alarm symptom, so the case had to go to a doctor. | Mẹ có triệu chứng báo động nên bắt buộc chuyển bác sĩ. |
| Doctor screens per canvas 23/12 (proposed D-184) | The mother has not opened the guidance | Mẹ chưa mở hướng dẫn |
| Doctor screens per canvas 23/12 (proposed D-184) | The mother has not opened the guidance: wait until she has seen it before you close. | Mẹ chưa mở hướng dẫn, nên chờ mẹ xem trước khi đóng. |
| Doctor screens per canvas 23/12 (proposed D-184) | The mother is notified at once | Mẹ nhận thông báo ngay |
| Doctor screens per canvas 23/12 (proposed D-184) | The mother opened it | Mẹ đã xem |
| Doctor screens per canvas 23/12 (proposed D-184) | The mother's report | Báo cáo của mẹ |
| Doctor screens per canvas 23/12 (proposed D-184) | The nurse has not written to the mother. | Y tá chưa gửi gì cho mẹ. |
| Doctor screens per canvas 23/12 (proposed D-184) | The nurse passed the case to you at {time}; after {t} no guidance was sent to the mother. | Y tá chuyển ca cho bạn lúc {time}, đã {t} chưa có hướng dẫn gửi mẹ. |
| Doctor screens per canvas 23/12 (proposed D-184) | The nurse passed the case to you {gone} ago. | Y tá chuyển ca cho bạn {gone} trước. |
| Doctor screens per canvas 23/12 (proposed D-184) | The nurse wrote to the mother before the case came to you | Y tá đã nhắn mẹ trước khi ca đến bạn |
| Doctor screens per canvas 23/12 (proposed D-184) | The nurse wrote to the mother: “{words}” | Y tá đã gửi cho mẹ: “{words}” |
| Doctor screens per canvas 23/12 (proposed D-184) | The urgent case of {mother} was given to you: {why}. | Ca khẩn của {mother} được giao cho bạn vì {why}. |
| Doctor screens per canvas 23/12 (proposed D-184) | The value is above the threshold, so the case had to go to a doctor. | Chỉ số vượt ngưỡng nên bắt buộc chuyển bác sĩ. |
| Doctor screens per canvas 23/12 (proposed D-184) | The value is below the threshold, so the case had to go to a doctor. | Chỉ số dưới ngưỡng nên bắt buộc chuyển bác sĩ. |
| Doctor screens per canvas 23/12 (proposed D-184) | This case is closed | Ca đã đóng |
| Doctor screens per canvas 23/12 (proposed D-184) | This case is with other staff now: you can only view it. | Ca đang do người khác phụ trách, bạn chỉ xem được. |
| Doctor screens per canvas 23/12 (proposed D-184) | This case went to the head nurse | Ca đã báo lên điều dưỡng trưởng |
| Doctor screens per canvas 23/12 (proposed D-184) | Guidance already sent | Hướng dẫn đã gửi |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} reminders | nhắc {n} lần |
| Doctor screens per canvas 23/12 (proposed D-184) | Reported by the mother | Mẹ tự báo |
| Doctor screens per canvas 23/12 (proposed D-184) | Doctor in charge | BS phụ trách |
| Doctor screens per canvas 23/12 (proposed D-184) | No reading of this metric yet. | Chưa có số đo nào của chỉ số này. |
| Doctor screens per canvas 23/12 (proposed D-184) | All cases | Tất cả ca |
| Doctor screens per canvas 23/12 (proposed D-184) | High and Routine cases | Ca Cao và Thường |
| Doctor screens per canvas 23/12 (proposed D-184) | You are the doctor on duty | Bạn là bác sĩ trực |
| Doctor screens per canvas 23/12 (proposed D-184) | Threshold | Ngưỡng |
| Doctor screens per canvas 23/12 (proposed D-184) | Answer by | Hạn trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | Urgent case not answered yet | Ca khẩn chưa được trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | Urgent case: {who} passed the case of {mother} to you. | Ca khẩn: {who} chuyển ca của {mother} cho bạn. |
| Doctor screens per canvas 23/12 (proposed D-184) | Waiting for a reply | Chờ trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | Waiting for the mother to open it | Chờ mẹ xem |
| Doctor screens per canvas 23/12 (proposed D-184) | Waiting for you to close it | Chờ bạn đóng ca |
| Doctor screens per canvas 23/12 (proposed D-184) | Waiting to be accepted | Chờ nhận |
| Doctor screens per canvas 23/12 (proposed D-184) | Waiting to be closed | Chờ đóng ca |
| Doctor screens per canvas 23/12 (proposed D-184) | Weeks pregnant | Tuần thai |
| Doctor screens per canvas 23/12 (proposed D-184) | Write the guidance for the mother… | Nhập nội dung hướng dẫn cho mẹ… |
| Doctor screens per canvas 23/12 (proposed D-184) | Write the guidance in the box below. The case can be closed once it is sent. | Viết hướng dẫn ở ô bên dưới. Gửi xong mới đóng được ca. |
| Doctor screens per canvas 23/12 (proposed D-184) | You are on duty for Dr. {name}. | Bạn đang trực thay BS. {name}. |
| Doctor screens per canvas 23/12 (proposed D-184) | You are reminded in {next}. | Nhắc lại sau {next}. |
| Doctor screens per canvas 23/12 (proposed D-184) | You answered and closed the case of {mother}. | Bạn đã trả lời và đóng ca của {mother}. |
| Doctor screens per canvas 23/12 (proposed D-184) | You have answered the mother. The ones the mother has opened come first. | Bạn đã trả lời mẹ. Ca mẹ đã xem ở trên. |
| Doctor screens per canvas 23/12 (proposed D-184) | Yours to answer | Cần bạn trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | Yours to close | Chờ bạn đóng ca |
| Doctor screens per canvas 23/12 (proposed D-184) | every doctor can take it | mọi bác sĩ đều nhận được |
| Doctor screens per canvas 23/12 (proposed D-184) | given to you ({why}) | giao cho bạn ({why}) |
| Doctor screens per canvas 23/12 (proposed D-184) | given | giao |
| Doctor screens per canvas 23/12 (proposed D-184) | No nurse accepted it | Chưa có y tá nhận |
| Doctor screens per canvas 23/12 (proposed D-184) | no nurse accepted it in time | chưa có y tá nhận kịp |
| Doctor screens per canvas 23/12 (proposed D-184) | passed on | chuyển |
| Doctor screens per canvas 23/12 (proposed D-184) | the mother opened it | mẹ đã xem |
| Doctor screens per canvas 23/12 (proposed D-184) | threshold {v} | ngưỡng {v} |
| Doctor screens per canvas 23/12 (proposed D-184) | with the head nurse now | đang ở điều dưỡng trưởng |
| Doctor screens per canvas 23/12 (proposed D-184) | you are the backup doctor on duty | bạn là bác sĩ trực phụ |
| Doctor screens per canvas 23/12 (proposed D-184) | you are the doctor on duty | bạn là bác sĩ trực |
| Doctor screens per canvas 23/12 (proposed D-184) | you are the responsible doctor | bạn là bác sĩ phụ trách |
| Doctor screens per canvas 23/12 (proposed D-184) | you closed it | bạn đóng ca |
| Doctor screens per canvas 23/12 (proposed D-184) | you sent it | bạn gửi |
| Doctor screens per canvas 23/12 (proposed D-184) | Dr. {name} sent it {time} | BS. {name} gửi {time} |
| Doctor screens per canvas 23/12 (proposed D-184) | Dr. {name} closed it | BS. {name} đóng ca |
| Doctor screens per canvas 23/12 (proposed D-184) | {a} urgent cases to accept, {b} to answer | {a} ca khẩn chờ nhận, {b} ca chờ trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | {left} left to answer the mother. What you are typing is kept. | Còn {left} để trả lời mẹ. Nội dung đang gõ được giữ nguyên. |
| Doctor screens per canvas 23/12 (proposed D-184) | {left} left. Past it, the case goes to the head nurse. | Còn {left}. Quá hạn, ca chuyển lên điều dưỡng trưởng. |
| Doctor screens per canvas 23/12 (proposed D-184) | {metric} — {n} weeks | {metric} — {n} tuần |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} of {max} characters | {n} / {max} ký tự |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} away | {n} tạm vắng |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} cases not taken in time | {n} ca không nhận kịp |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} cases with {t} left | {n} ca còn {t} |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} min after the nurse passed it on | {n} phút sau khi y tá chuyển |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} mothers have opened it | {n} mẹ đã xem |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} open cases do not match these filters. | {n} ca đang mở không khớp bộ lọc này. |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} urgent cases wait for you | {n} ca khẩn chờ bạn |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} urgent cases left for you to answer | Còn {n} ca khẩn chờ bạn trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} urgent cases to accept | {n} ca khẩn chờ nhận |
| Doctor screens per canvas 23/12 (proposed D-184) | {n} urgent cases to answer | {n} ca khẩn chờ trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | {t} left to answer | Còn {t} để trả lời |
| Doctor screens per canvas 23/12 (proposed D-184) | {t} without an answer to the mother | {t} chưa trả lời mẹ |
| Doctor screens per canvas 23/12 (proposed D-184) | passed it on | chuyển |
| Doctor screens per canvas 23/12 (proposed D-184) | {who} passed the case of {mother} to you. | {who} chuyển ca của {mother} cho bạn. |
| Doctor screens per canvas 23/12 (proposed D-184) | {who} passed the case to you · {time} | {who} chuyển ca cho bạn · {time} |
| Guidance templates (proposed D-197) | Template: {name} | Mẫu: {name} |
| Guidance templates (proposed D-197) | Replace the text you changed with this template? | Thay nội dung bạn đã sửa bằng mẫu này? |
| Measures drawings (proposed D-199) | Cases per week | Số ca mỗi tuần |
| Measures drawings (proposed D-199) | Cases per month | Số ca mỗi tháng |
| Measures drawings (proposed D-199) | cases in {n} days | ca trong {n} ngày |
| Measures drawings (proposed D-199) | cases, all data | ca, toàn bộ dữ liệu |
| Measures drawings (proposed D-199) | {n} against the period before | {n} so với kỳ trước |
| Measures drawings (proposed D-199) | The current week | Tuần này |
| Measures drawings (proposed D-199) | The week before | Tuần trước |
| Measures drawings (proposed D-199) | {a} of {b} cases | {a} trên {b} ca |
| Measures drawings (proposed D-199) | Slowest | Chậm nhất |
| Measures drawings (proposed D-199) | Overdue now | Đang quá hạn |
| Measures drawings (proposed D-199) | Answer {t} · {n} late | Trả lời {t} · trễ {n} ca |
| Measures drawings (proposed D-199) | When cases come in | Ca thường đến lúc nào |
| Measures drawings (proposed D-199) | Few | Ít |
| Measures drawings (proposed D-199) | Many | Nhiều |
| Measures drawings (proposed D-199) | Chatbot answers | Chatbot trả lời |
| Measures drawings (proposed D-199) | cases | ca |
| Measures drawings (proposed D-199) | questions | câu hỏi |
| Guidance with no text (proposed D-200) | Nothing is written yet. Write the guidance or pick a template above. | Chưa có nội dung. Hãy viết lời hướng dẫn hoặc chọn một mẫu ở trên. |
| Guidance with no text (proposed D-200) | Choose a guidance template or write the text | Hãy chọn một mẫu hướng dẫn hoặc viết nội dung |
| Staff error screen (proposed D-200) | Some of the information sent is not valid. Check it and try again. | Một số thông tin gửi đi chưa hợp lệ. Hãy kiểm tra rồi thử lại. |
| Invitation to a visit (proposed D-201) | Your doctor asks you to come in now | Bác sĩ mời mẹ đến khám ngay |
| Invitation to a visit (proposed D-201) | The hospital asks you to come in now | Bệnh viện mời mẹ đến khám ngay |
| Invitation to a visit (proposed D-201) | Come to Thu Cuc Hospital right away | Đến Bệnh viện Thu Cúc lúc này |
| Invitation to a visit (proposed D-201) | Your doctor knows you are coming. | Đã báo bác sĩ là mẹ sẽ đến. |
| Invitation to a visit (proposed D-201) | See the guidance | Xem hướng dẫn |
| New answer dialog (proposed D-210) | You have a new answer | Mẹ có lời nhắn mới |
| Invitation to a visit (proposed D-201) | I am coming | Mẹ sẽ đến |
| Invitation to a visit (proposed D-201) | Your visit on {day} is still in All visits | Lịch {day} vẫn còn trong mục Lịch khám |
| Invitation to a visit (proposed D-201) | Invite the mother to a visit | Mời mẹ đến khám |
| Invitation to a visit (proposed D-201) | She sees the invitation on her Home at once | Mẹ nhận thẻ mời ngay trên Trang chủ |
| Invitation to a visit (proposed D-201) | Choose day and time | Chọn ngày giờ |
| Invitation to a visit (proposed D-201) | The mother has a visit booked on {when}. This case is urgent, so she still sees the invitation. | Mẹ đã có lịch {when}. Ca khẩn nên thẻ mời vẫn hiện bên mẹ. |
| Invitation to a visit (proposed D-201) | The mother already has a visit on {when}, so she does not see this invitation on her Home. | Mẹ đã có lịch {when}, rất gần rồi nên thẻ mời sẽ không hiện trên Trang chủ của mẹ. |
| Invitation to a visit (proposed D-201) | Invite the mother to come in now | Mời mẹ đến khám ngay |
| Invitation to a visit (proposed D-201) | Come in now | Khám ngay |
| Invitation to a visit (proposed D-201) | Tomorrow | Ngày mai |
| Invitation to a visit (proposed D-201) | In 2 days | Ngày kia |
| Invitation to a visit (proposed D-201) | In 3 days | Sau 3 ngày |
| Invitation to a visit (proposed D-201) | In 1 week | Sau 1 tuần |
| Invitation to a visit (proposed D-201) | Another day | Ngày khác |
| Invitation to a visit (proposed D-201) | visiting hours are over | hết giờ khám |
| Invitation to a visit (proposed D-201) | Time frame | Khung giờ |
| Invitation to a visit (proposed D-201) | The mother comes to the hospital right away, nothing to book. | Mẹ đến viện lúc này, không cần đặt lịch. |
| Invitation to a visit (proposed D-201) | Use this day | Chọn lịch này |
| Invitation to a visit (proposed D-201) | Add the invitation | Thêm lời mời |
| Invitation to a visit (proposed D-201) | Invite the mother on {when} | Mời mẹ khám {when} |
| Invitation to a visit (proposed D-201) | Press Send to the mother to send it | Bấm Gửi cho mẹ để gửi lời mời |
| Invitation to a visit (proposed D-201) | Sent together with the guidance | Gửi kèm hướng dẫn cho mẹ |
| Invitation to a visit (proposed D-201) | Remove | Bỏ |
| Invitation to a visit (proposed D-201) | You asked the mother to come in now | Đã mời mẹ đến khám ngay |
| Invitation to a visit (proposed D-201) | The mother was invited on {when} | Đã mời mẹ khám {when} |
| Invitation to a visit (proposed D-201) | Her visit: {when} | Lịch mẹ đã đặt: {when} |
| Invitation to a visit (proposed D-201) | Visit the mother booked: {when} | Lịch mẹ đã đặt: {when} |
| Invitation to a visit (proposed D-201) | The mother says she is coming | Mẹ báo sẽ đến |
| Invitation to a visit (proposed D-201) | No reply from the mother yet | Mẹ chưa phản hồi |
| Invitation to a visit (proposed D-201) | The mother booked | Mẹ đã đặt |
| Invitation to a visit (proposed D-201) | Her booked visit is early enough | Mẹ đã có lịch gần đó |
| Invitation to a visit (proposed D-201) | Not booked by the mother yet | Mẹ chưa đặt |
| Invitation to a visit (proposed D-201) | Message to the mother | Lời nhắn cho mẹ |
| Invitation to a visit (proposed D-201) | I read your record again and would like to see you sooner. Please book this visit. | Bác sĩ xem lại hồ sơ và muốn khám cho mẹ sớm hơn. Mẹ đặt lịch này giúp bác sĩ nhé. |
| Invitation to a visit (proposed D-201) | Send to the mother | Gửi cho mẹ |
| Invitation to a visit (proposed D-201) | The mother's visits | Lịch khám của mẹ |
| Invitation to a visit (proposed D-201) | The mother has no visit booked. | Mẹ chưa đặt lịch khám nào. |
| Invitation to a visit (proposed D-201) | Invite on another day | Mời ngày khác |
| Invitation to a visit (proposed D-201) | Choose a day and a time frame that are still ahead | Hãy chọn ngày và khung giờ còn ở phía trước |
| Demo panel (proposed D-205) | This empties the demo for everyone who is using it now. Start again? | Thao tác này xóa dữ liệu dùng thử của tất cả mọi người đang dùng. Chạy lại từ đầu? |
| Calls and past visits (proposed D-219, D-220) | Calls | Cuộc gọi |
| Calls and past visits (proposed D-219, D-220) | Calls with mothers | Cuộc gọi với mẹ |
| Calls and past visits (proposed D-219, D-220) | Summarise a call | Tóm tắt cuộc gọi |
| Calls and past visits (proposed D-219, D-220) | After the call, upload the recording or paste what was said. The AI writes a draft, you check it and save it to her record. | Gọi xong, tải ghi âm lên hoặc dán lời thoại. AI viết bản nháp, y tá đọc lại, sửa rồi lưu vào hồ sơ của mẹ. |
| Calls and past visits (proposed D-219, D-220) | The AI is not switched on here: paste the words of the call and write the note yourself. | Bản này chưa bật AI: hãy dán lời thoại và tự viết ghi chú. |
| Calls and past visits (proposed D-219, D-220) | Writing the draft, this can take up to a minute… | Đang viết bản nháp, có thể mất đến một phút… |
| Calls and past visits (proposed D-219, D-220) | Recording of the call | Tệp ghi âm cuộc gọi |
| Calls and past visits (proposed D-219, D-220) | mp3, m4a, wav, ogg, webm or flac, up to 25 MB. The app does not keep the recording. | mp3, m4a, wav, ogg, webm hoặc flac, tối đa 25 MB. App không giữ lại tệp ghi âm. |
| Calls and past visits (proposed D-219, D-220) | Or paste the words of the call | Hoặc dán lời thoại |
| Calls and past visits (proposed D-219, D-220) | The words of the call | Lời thoại |
| Calls and past visits (proposed D-219, D-220) | Use the sample call (invented) | Dùng cuộc gọi mẫu (tự dựng, để dùng thử) |
| Calls and past visits (proposed D-219, D-220) | I told the mother that the call is recorded and summarised with AI, and she agreed. | Tôi đã báo mẹ là cuộc gọi được ghi lại và tóm tắt bằng AI, mẹ đã đồng ý. |
| Calls and past visits (proposed D-219, D-220) | The recording goes to an outside AI service (Groq) as it is, with everything said in it. From the words, the app takes out her name, phone number and record code before they are summarised. | Tệp ghi âm được gửi nguyên vẹn tới dịch vụ AI bên ngoài (Groq), gồm mọi điều nói trong đó. Với phần lời thoại, app che tên, số điện thoại và mã hồ sơ của mẹ trước khi tóm tắt. |
| Calls and past visits (proposed D-219, D-220) | The words go to an outside AI service. The app first takes out her name, phone number and record code. | Lời thoại được gửi tới dịch vụ AI bên ngoài. App che tên, số điện thoại và mã hồ sơ của mẹ trước khi gửi. |
| Calls and past visits (proposed D-219, D-220) | Summarise the call | Tóm tắt cuộc gọi này |
| Calls and past visits (proposed D-219, D-220) | Write the note | Viết ghi chú |
| Calls and past visits (proposed D-219, D-220) | My calls | Cuộc gọi của tôi |
| Calls and past visits (proposed D-219, D-220) | Saved to her record | Đã lưu vào hồ sơ |
| Calls and past visits (proposed D-219, D-220) | Draft, not checked yet | Nháp, chưa đọc lại |
| Calls and past visits (proposed D-219, D-220) | No calls yet. | Chưa có cuộc gọi nào. |
| Calls and past visits (proposed D-219, D-220) | Call noted at {time} · {name} | Ghi lúc {time} · {name} |
| Calls and past visits (proposed D-219, D-220) | Danger signs mentioned in the call | Dấu hiệu nguy hiểm được nhắc tới trong cuộc gọi |
| Calls and past visits (proposed D-219, D-220) | The app found these words by itself, in what the mother or the nurse said. Check with the mother. This note opens no case and tells nobody. | App tự tìm các từ này trong lời của mẹ hoặc của y tá. Hãy hỏi lại mẹ. Ghi chú này không mở ca và không báo cho ai. |
| Calls and past visits (proposed D-219, D-220) | Also named in the call: {signs}. The mother said no, or it was only in advice (“if … then …”). | Cũng được nhắc tới trong cuộc gọi: {signs}. Mẹ nói không có, hoặc chỉ nằm trong lời dặn (“nếu … thì …”). |
| Calls and past visits (proposed D-219, D-220) | the machine may have misheard it | máy có thể đã nghe nhầm |
| Calls and past visits (proposed D-219, D-220) | Words that make no sense | Cụm từ không rõ nghĩa |
| Calls and past visits (proposed D-219, D-220) | The machine may have misheard them. Listen again or ask the mother. | Máy có thể đã nghe nhầm. Hãy nghe lại hoặc hỏi lại mẹ. |
| Calls and past visits (proposed D-219, D-220) | Note of the call | Ghi chú cuộc gọi |
| Calls and past visits (proposed D-219, D-220) | Checked and saved by {name} at {time} | {name} đã đọc lại và lưu lúc {time} |
| Calls and past visits (proposed D-219, D-220) | Draft to check | Bản nháp cần đọc lại |
| Calls and past visits (proposed D-219, D-220) | Written by AI. The recording does not say who speaks, so the AI may mix up the mother and the nurse. Correct it before you save. | AI viết. Lời thoại có thể không ghi rõ ai nói nên AI có thể nhầm lời mẹ với lời y tá. Hãy sửa trước khi lưu. |
| Calls and past visits (proposed D-219, D-220) | This call is too long for the AI. Write the note yourself from the words beside. | Cuộc gọi này quá dài với AI. Hãy tự viết ghi chú theo lời thoại bên cạnh. |
| Calls and past visits (proposed D-219, D-220) | The AI has not summarised this call. Try again, or write the note yourself. | AI chưa tóm tắt được cuộc gọi này. Hãy thử lại hoặc tự viết ghi chú. |
| Calls and past visits (proposed D-219, D-220) | Why she called | Vì sao mẹ gọi |
| Calls and past visits (proposed D-219, D-220) | What she said about her health | Mẹ kể về sức khỏe |
| Calls and past visits (proposed D-219, D-220) | Readings she gave | Chỉ số mẹ đọc |
| Calls and past visits (proposed D-219, D-220) | What the nurse advised | Y tá đã dặn |
| Calls and past visits (proposed D-219, D-220) | What to do next | Việc cần làm tiếp |
| Calls and past visits (proposed D-219, D-220) | Not found in the call: check it | Không thấy trong lời thoại, cần kiểm tra: |
| Calls and past visits (proposed D-219, D-220) | One line for each point. Once saved, the note stands in her record and can no longer be changed. | Mỗi ý một dòng. Sau khi lưu, ghi chú nằm trong hồ sơ của mẹ và không sửa được nữa. |
| Calls and past visits (proposed D-219, D-220) | Checked, save to her record | Đã đọc lại, lưu vào hồ sơ |
| Calls and past visits (proposed D-219, D-220) | Summarise again | Tóm tắt lại |
| Calls and past visits (proposed D-219, D-220) | Delete this draft | Xóa bản nháp |
| Calls and past visits (proposed D-219, D-220) | Written down by a machine from the recording: words and numbers may be wrong, and a danger sign it misheard may be missing above. It was not sure of the lines marked [?]: listen to them again. | Máy chép lời từ tệp ghi âm: từ và số có thể sai, dấu hiệu nguy hiểm máy nghe nhầm có thể bị bỏ sót ở trên. Máy nghe không chắc ở các dòng có [?], hãy nghe lại các đoạn đó. |
| Calls and past visits (proposed D-219, D-220) | Choose the mother | Hãy chọn mẹ |
| Calls and past visits (proposed D-219, D-220) | Tell the mother first, then tick the box | Hãy báo cho mẹ trước rồi đánh dấu vào ô |
| Calls and past visits (proposed D-219, D-220) | Choose a recording or paste the words of the call | Hãy chọn tệp ghi âm hoặc dán lời thoại |
| Calls and past visits (proposed D-219, D-220) | This file is not a recording the app can read (mp3, m4a, wav, ogg, webm, flac) | Tệp này không phải ghi âm mà app đọc được (mp3, m4a, wav, ogg, webm, flac) |
| Calls and past visits (proposed D-219, D-220) | This call is too long for one note | Cuộc gọi này quá dài cho một ghi chú |
| Calls and past visits (proposed D-219, D-220) | The app could not get the words of this recording. Try again, or paste the words of the call. | App chưa lấy được lời thoại từ tệp ghi âm này. Hãy thử lại hoặc dán lời thoại. |
| Calls and past visits (proposed D-219, D-220) | Many requests were sent to the AI in a short time. Wait a minute, then try again. | Có nhiều yêu cầu gửi tới AI trong thời gian ngắn. Hãy đợi một phút rồi thử lại. |
| Calls and past visits (proposed D-219, D-220) | Write at least one line before saving | Hãy viết ít nhất một dòng trước khi lưu |
| Calls and past visits (proposed D-219, D-220) | Only the nurse who took this call can open its draft | Chỉ y tá nhận cuộc gọi này mở được bản nháp |
| Calls and past visits (proposed D-219, D-220) | This note is saved and can no longer be changed | Ghi chú này đã lưu nên không sửa được nữa |
| Calls and past visits (proposed D-219, D-220) | Unknown call | Không tìm thấy cuộc gọi |
| Calls and past visits (proposed D-219, D-220) | Summary of {n} visits | Tóm tắt {n} lần khám |
| Calls and past visits (proposed D-219, D-220) | How it changed over the visits | Diễn biến qua các lần khám |
| Calls and past visits (proposed D-219, D-220) | Put together by the app from the visit records. | App tổng hợp từ hồ sơ các lần khám. |
| Calls and past visits (proposed D-219, D-220) | No visit reading was outside the thresholds. | Không có chỉ số khám nào ngoài ngưỡng. |
| Calls and past visits (proposed D-219, D-220) | What the doctors wrote | Bác sĩ đã ghi |
| Calls and past visits (proposed D-219, D-220) | Your nurse can use such a service to summarise a call with you only if you allow it in Profile and agree again in that call. It is off by default. | Y tá chỉ được dùng dịch vụ này để tóm tắt cuộc gọi với mẹ khi mẹ cho phép trong Hồ sơ và đồng ý lại trong cuộc gọi đó. Mục này mặc định tắt. |
| Calls and past visits (proposed D-219, D-220) | Allow AI to summarise my calls with the nurse | Cho phép AI tóm tắt cuộc gọi của mẹ với y tá |
| Calls and past visits (proposed D-219, D-220) | The recording goes to an outside AI service (Groq) as it is. Your nurse still asks you in each call. You can turn it off at any time; notes already saved stay in your record. | Tệp ghi âm được gửi nguyên vẹn tới dịch vụ AI bên ngoài (Groq). Y tá vẫn hỏi lại mẹ trong mỗi cuộc gọi. Mẹ tắt lúc nào cũng được; ghi chú đã lưu vẫn nằm trong hồ sơ. |
| Calls and past visits (proposed D-219, D-220) | This mother has not allowed AI summaries of her calls. Write the note yourself. | Mẹ này chưa cho phép AI tóm tắt cuộc gọi. Hãy tự viết ghi chú. |
| Calls and past visits (proposed D-219, D-220) | Write the note myself, without AI | Tự viết ghi chú, không dùng AI |
| Calls and past visits (proposed D-219, D-220) | Nothing of the call is then sent or kept, only what you write. | Khi đó app không gửi và không giữ lời thoại, chỉ lưu phần y tá viết. |
| Calls and past visits (proposed D-219, D-220) | You write this note yourself, without AI. | Y tá tự viết ghi chú này, không dùng AI. |
| Calls and past visits (proposed D-219, D-220) | She agreed on the phone, confirmed by {name} at {time} | Mẹ đã đồng ý qua điện thoại, {name} xác nhận lúc {time} |
| How to measure in 3D (proposed D-221) | How to measure blood pressure | Cách đo huyết áp |
| How to measure in 3D (proposed D-221) | Sit back comfortably | Ngồi tựa lưng thoải mái |
| How to measure in 3D (proposed D-221) | Rest for 5 minutes before you measure. Lean back in the chair, both feet flat on the floor. | Mẹ nghỉ 5 phút trước khi đo. Tựa lưng vào ghế, hai bàn chân đặt phẳng trên sàn. |
| How to measure in 3D (proposed D-221) | Leaning forward or crossing your legs can make the reading higher than it is. | Cúi người và bắt chéo chân có thể làm số đo cao hơn thật. |
| How to measure in 3D (proposed D-221) | Back against the chair | Lưng tựa ghế |
| How to measure in 3D (proposed D-221) | Both feet flat | Hai chân phẳng |
| How to measure in 3D (proposed D-221) | Back not supported | Lưng không tựa |
| How to measure in 3D (proposed D-221) | Legs crossed | Bắt chéo chân |
| How to measure in 3D (proposed D-221) | Rest your arm at heart level | Kê tay ngang tim |
| How to measure in 3D (proposed D-221) | Lay your whole arm on the table, palm up and relaxed. Your upper arm is level with your heart. | Đặt cả cánh tay lên bàn, lòng bàn tay ngửa, thả lỏng. Bắp tay ở ngang tim. |
| How to measure in 3D (proposed D-221) | An arm lower than the heart can make the reading higher than it is. | Để tay thấp hơn tim có thể làm số đo cao hơn thật. |
| How to measure in 3D (proposed D-221) | Level with the heart | Ngang tim |
| How to measure in 3D (proposed D-221) | Palm up | Lòng bàn tay ngửa |
| How to measure in 3D (proposed D-221) | Arm lower than the heart | Tay thấp hơn tim |
| How to measure in 3D (proposed D-221) | Wrap the cuff around your upper arm | Quấn vòng bít lên bắp tay |
| How to measure in 3D (proposed D-221) | Wrap it on bare skin, the lower edge 2 – 3 cm above the elbow. Snug, with room for one finger. | Quấn trên da trần, mép dưới cách khuỷu tay 2 – 3 cm. Vừa khít, còn luồn được một ngón tay. |
| How to measure in 3D (proposed D-221) | A cuff over the elbow does not measure correctly. | Vòng bít trùm lên khuỷu tay thì đo không chính xác. |
| How to measure in 3D (proposed D-221) | Bare upper arm | Bắp tay trần |
| How to measure in 3D (proposed D-221) | 2 – 3 cm above the elbow | Cách khuỷu 2 – 3 cm |
| How to measure in 3D (proposed D-221) | Over the elbow | Trùm lên khuỷu tay |
| How to measure in 3D (proposed D-221) | Sit still and press start | Ngồi yên và bấm đo |
| How to measure in 3D (proposed D-221) | Press the button on the device. Breathe evenly and do not talk until the reading shows. | Bấm nút trên máy. Mẹ thở đều, không nói chuyện cho đến khi máy hiện số. |
| How to measure in 3D (proposed D-221) | Talking or moving while it measures can make the reading wrong. | Nói chuyện hoặc cử động khi đang đo có thể làm số đo sai. |
| How to measure in 3D (proposed D-221) | Press this button | Bấm nút này |
| How to measure in 3D (proposed D-221) | No talking | Không nói chuyện |
| How to measure in 3D (proposed D-221) | Talking | Đang nói chuyện |
| How to measure in 3D (proposed D-221) | How to measure blood glucose | Cách đo đường huyết |
| How to measure in 3D (proposed D-221) | Wash and dry your hands | Rửa tay và lau khô |
| How to measure in 3D (proposed D-221) | Wash your hands with soap and dry them well. Put a new test strip in the device. | Rửa tay bằng xà phòng, lau thật khô. Lắp que thử mới vào máy. |
| How to measure in 3D (proposed D-221) | Wet hands, or sugar left on them, can make the reading wrong. | Tay còn ướt hoặc dính đồ ngọt có thể làm số đo sai. |
| How to measure in 3D (proposed D-221) | Clean, dry finger | Ngón tay khô, sạch |
| How to measure in 3D (proposed D-221) | New test strip | Que thử mới |
| How to measure in 3D (proposed D-221) | Hand still wet | Tay còn ướt |
| How to measure in 3D (proposed D-221) | Prick the side of a fingertip | Chích cạnh đầu ngón tay |
| How to measure in 3D (proposed D-221) | Use a new needle and prick the side of the fingertip. Change finger each time. | Dùng kim mới, chích ở cạnh bên đầu ngón tay. Mỗi lần đổi một ngón. |
| How to measure in 3D (proposed D-221) | The middle of the fingertip hurts more. | Chích giữa đầu ngón tay thì đau hơn. |
| How to measure in 3D (proposed D-221) | Side of the fingertip | Cạnh đầu ngón |
| How to measure in 3D (proposed D-221) | Middle of the fingertip | Giữa đầu ngón |
| How to measure in 3D (proposed D-221) | Touch the strip to the drop | Chạm que vào giọt máu |
| How to measure in 3D (proposed D-221) | Touch the tip of the strip to the drop of blood; it draws up what it needs. | Đưa đầu que chạm nhẹ vào giọt máu, que tự hút đủ máu. |
| How to measure in 3D (proposed D-221) | With too small a drop the device shows an error. Take a new strip and measure again. | Giọt máu quá nhỏ thì máy báo lỗi. Mẹ thay que mới và đo lại. |
| How to measure in 3D (proposed D-221) | Strip touches the drop | Que chạm giọt máu |
| How to measure in 3D (proposed D-221) | Drop too small | Giọt máu quá nhỏ |
| How to measure in 3D (proposed D-221) | Device shows an error | Máy báo lỗi |
| How to measure in 3D (proposed D-221) | Read and write down the number | Đọc và ghi lại số |
| How to measure in 3D (proposed D-221) | Write the number with its time: fasting, 1 hour or 2 hours after a meal. | Ghi số cùng thời điểm đo: lúc đói, sau ăn 1 giờ hay sau ăn 2 giờ. |
| How to measure in 3D (proposed D-221) | Reading, mmol/L | Số đo, mmol/L |
| How to measure in 3D (proposed D-221) | How to test urine protein | Cách thử protein niệu |
| How to measure in 3D (proposed D-221) | Collect midstream urine | Lấy nước tiểu giữa dòng |
| How to measure in 3D (proposed D-221) | Let the first part go, then collect the middle part in a clean, dry cup. | Bỏ phần đầu, hứng phần giữa vào cốc sạch và khô. |
| How to measure in 3D (proposed D-221) | Collect the middle part | Hứng phần giữa dòng |
| How to measure in 3D (proposed D-221) | Dip the strip and take it out | Nhúng que rồi lấy ra ngay |
| How to measure in 3D (proposed D-221) | Dip all the colour pads, take the strip out at once and tap it on the edge of the cup. | Nhúng ngập ô màu, lấy ra ngay rồi gạt nhẹ que vào miệng cốc. |
| How to measure in 3D (proposed D-221) | Left too long in the cup, the colours wash out and the result is wrong. | Ngâm que lâu trong cốc làm trôi màu, kết quả không đúng. |
| How to measure in 3D (proposed D-221) | Dip, then take it out | Nhúng rồi lấy ra ngay |
| How to measure in 3D (proposed D-221) | Dipped too long | Ngâm quá lâu |
| How to measure in 3D (proposed D-221) | Lay the strip flat and wait | Đặt que nằm ngang và chờ |
| How to measure in 3D (proposed D-221) | Wait for exactly the time written on the box. | Chờ đúng thời gian ghi trên hộp que thử. |
| How to measure in 3D (proposed D-221) | Held upright, the strip lets the colours run into each other. | Dựng đứng que làm nước chảy, màu các ô lẫn vào nhau. |
| How to measure in 3D (proposed D-221) | Strip lies flat | Que nằm ngang |
| How to measure in 3D (proposed D-221) | Colours run together | Màu lẫn vào nhau |
| How to measure in 3D (proposed D-221) | Compare with the colours on the box | So màu với bảng trên hộp |
| How to measure in 3D (proposed D-221) | Compare in good light, choose the closest colour and write down the result. | So ở chỗ đủ sáng, chọn ô giống màu nhất rồi ghi lại kết quả. |
| How to measure in 3D (proposed D-221) | Which colour is closest? | Giống màu nào nhất? |
| How to measure in 3D (proposed D-221) | How to measure temperature | Cách đo nhiệt độ |
| How to measure in 3D (proposed D-221) | Put the thermometer in your armpit | Đặt nhiệt kế vào nách |
| How to measure in 3D (proposed D-221) | Dry your armpit. Put the metal tip in the middle of it, touching the skin. | Lau khô nách. Đặt đầu kim loại vào đúng giữa hõm nách, chạm vào da. |
| How to measure in 3D (proposed D-221) | Tip in the middle of the armpit | Đầu đo giữa hõm nách |
| How to measure in 3D (proposed D-221) | Close your arm and wait | Khép chặt tay và chờ |
| How to measure in 3D (proposed D-221) | Press your arm against your body and sit still until the thermometer beeps. | Ép cánh tay sát người, ngồi yên cho đến khi nhiệt kế kêu bíp. |
| How to measure in 3D (proposed D-221) | A loose arm makes the reading lower than it is. | Để hở tay làm số đo thấp hơn thật. |
| How to measure in 3D (proposed D-221) | Arm against the body | Ép tay sát người |
| How to measure in 3D (proposed D-221) | Arm is loose | Tay bị hở |
| How to measure in 3D (proposed D-221) | Read the number | Đọc số |
| How to measure in 3D (proposed D-221) | Take the thermometer out, read the number and write it down. Clean the tip after use. | Lấy nhiệt kế ra, đọc số và ghi lại. Lau sạch đầu đo sau khi dùng. |
| How to measure in 3D (proposed D-221) | Read the number here | Đọc số ở đây |
| How to measure in 3D (proposed D-221) | How to count your heart rate | Cách đếm nhịp tim |
| How to measure in 3D (proposed D-221) | Rest for 5 minutes | Nghỉ 5 phút |
| How to measure in 3D (proposed D-221) | Lean back and breathe evenly. Do not count just after walking or climbing stairs. | Ngồi tựa lưng, thở đều. Không đo ngay sau khi đi lại hoặc leo cầu thang. |
| How to measure in 3D (proposed D-221) | Find the pulse at your wrist | Tìm mạch ở cổ tay |
| How to measure in 3D (proposed D-221) | Turn your palm up. Put your index and middle fingers on the wrist, below the thumb. | Ngửa bàn tay. Đặt ngón trỏ và ngón giữa lên cổ tay, phía dưới ngón cái. |
| How to measure in 3D (proposed D-221) | Do not use your thumb: it has a pulse of its own. | Không dùng ngón cái để bắt mạch, vì ngón cái cũng có mạch đập riêng. |
| How to measure in 3D (proposed D-221) | Two fingers on the wrist | Hai ngón trên cổ tay |
| How to measure in 3D (proposed D-221) | Using the thumb | Đang dùng ngón cái |
| How to measure in 3D (proposed D-221) | Count for 60 seconds | Đếm đủ 60 giây |
| How to measure in 3D (proposed D-221) | Count the beats for one full minute, then write the number down. | Đếm số lần mạch đập trong đủ một phút rồi ghi lại. |
| How to measure in 3D (proposed D-221) | It is easy to lose count while talking. | Vừa đếm vừa nói chuyện thì dễ đếm sai. |
| How to measure in 3D (proposed D-221) | How to weigh yourself | Cách cân |
| How to measure in 3D (proposed D-221) | Put the scale on a hard floor | Đặt cân trên sàn cứng |
| How to measure in 3D (proposed D-221) | Keep it on a flat, hard floor and wait until it shows 0. | Để cân ở chỗ phẳng và cứng, chờ cân về số 0. |
| How to measure in 3D (proposed D-221) | On a soft rug the number is not right. | Đặt cân trên thảm mềm thì số hiện không đúng. |
| How to measure in 3D (proposed D-221) | Flat, hard floor | Sàn phẳng, cứng |
| How to measure in 3D (proposed D-221) | Soft rug | Thảm mềm |
| How to measure in 3D (proposed D-221) | Stand still in the middle | Đứng yên giữa cân |
| How to measure in 3D (proposed D-221) | Take off your shoes. Stand straight, weight on both feet, arms relaxed. | Bỏ giày dép. Đứng thẳng, hai chân đều nhau, tay thả lỏng. |
| How to measure in 3D (proposed D-221) | Leaning, or standing on one leg, keeps the number jumping. | Nghiêng người hoặc dồn về một chân làm số nhảy liên tục. |
| How to measure in 3D (proposed D-221) | Weight on both feet | Hai chân đều nhau |
| How to measure in 3D (proposed D-221) | Body leaning | Người bị nghiêng |
| How to measure in 3D (proposed D-221) | Weigh at the same time of day | Cân cùng một giờ |
| How to measure in 3D (proposed D-221) | Best in the morning, after using the toilet and before eating. | Tốt nhất là buổi sáng, sau khi đi vệ sinh và trước khi ăn. |
| How to measure in 3D (proposed D-221) | Write down this number | Ghi lại số này |
| How to measure in 3D (proposed D-221) | How to measure | Cách đo |
| How to measure in 3D (proposed D-221) | 3D guide, {n} steps | Hình 3D, {n} bước |
| How to measure in 3D (proposed D-221) | The device shows 118/76 | Máy hiện 118/76 |
| How to measure in 3D (proposed D-221) | Step | Bước |
| How to measure in 3D (proposed D-221) | Back to the form | Quay lại nhập số |
| How to measure in 3D (proposed D-221) | This phone cannot show the 3D picture. You can still read every step below. | Máy này chưa mở được hình 3D. Mẹ vẫn xem được từng bước ở bên dưới. |
| How to measure in 3D (proposed D-221) | 3D picture of a pregnant woman measuring at home | Hình 3D mẹ bầu tự đo tại nhà |
| How to measure in 3D (proposed D-221) | Loading the 3D picture… | Đang tải hình 3D… |
| How to measure in 3D (proposed D-221) | Drag to turn, pinch to zoom | Kéo để xoay, chụm để phóng to |
| How to measure in 3D (proposed D-221) | Play again | Xem lại |
| How to measure in 3D (proposed D-221) | What do you want to measure? | Mẹ muốn đo gì? |
| How to measure in 3D (proposed D-221) | The right way | Cách đúng |
| How to measure in 3D (proposed D-221) | Usual mistake | Lỗi hay gặp |
| How to measure in 3D (proposed D-221) | Previous | Trước |
| How to measure in 3D (proposed D-221) | The numbers in the picture are examples. If your doctor told you otherwise, follow your doctor. | Số trên hình chỉ là ví dụ. Nếu bác sĩ dặn khác, mẹ làm theo lời bác sĩ. |

## Proposed S-106 labels

**Lịch khám**, **Lịch hiện tại**, **Lịch sử đặt**, **Đặt lịch khám ↗**, **Xem kết quả ›**, **Mẹ chưa có lịch hẹn nào**, **Mẹ chưa có lần khám nào**.
