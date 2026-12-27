# Luồng CLI hiện tại và bàn giao UI web lâm sàng

Viết ngày 19/12/2026 (Sang, với Claude Code), theo code nhánh `sang/lecturer-review` tại `a213e44`. Tài liệu này **mô tả cái đang chạy**, không phải quyết định mới: mọi quy tắc D-125, D-130 – D-134 vẫn là **Proposed**, mọi giá trị RESPONSE_RULE vẫn **Pending SME** (spec-CLI §10 Q29 – Q31). Bản có hình vẽ để xem và chia sẻ: trang artifact đi kèm (link trong pull request).

> **Cập nhật 28/12/2026:** đây là bản ghi của ngày 19/12/2026, giữ nguyên để tra lại. Từ đó luồng đã đổi: ca mới tự giao cho một y tá (D-167, D-169), y tá vào ca và tạm vắng (D-168), bác sĩ trả lời trễ (D-170), nhắc việc (D-171), màn hình theo từng vai trò (D-182 – D-184), ca khẩn báo mọi y tá đang trực (D-203), mời mẹ khám sớm (D-201). Bản đang chạy: `specs/spec-CLI.md` §4, §7.5 – §7.9 và `docs/architecture/usage-flow.md`; ảnh màn hình ở `screens/img/app/`.

Gồm 4 phần: (1) mô tả luồng, (2) sơ đồ, (3) tham khảo UI/UX từ các phần mềm lâm sàng khác, (4) bàn giao cho người làm UI.

---

## 1. Mô tả luồng

### 1.1 Ai làm gì

| Vai trò | Ở đâu | Làm gì |
|---|---|---|
| Mẹ | App (TCI) | Gửi báo cáo chỉ số / triệu chứng (S-025A); bấm "Kết nối y tá" trong chatbot; xem tiến trình và phản hồi (S-026, "Báo cáo của tôi") |
| Y tá (Nurse) | Web lâm sàng | Nhận ca, gửi hướng dẫn, chuyển bác sĩ, đóng ca thường, trả ca. Chỉ làm khi **đang trong ca trực** (STAFF_SHIFT); ngoài ca chỉ xem |
| Điều dưỡng trưởng (Nurse, `is_head_nurse`) | Web lâm sàng | Như y tá, cộng: thấy toàn khoa mặc định, trang "Giao ca" để giao / chuyển ca cho y tá đang trực, banner ca quá hạn |
| Bác sĩ phụ trách (Doctor) | Web lâm sàng | Chỉ thấy các mẹ mình phụ trách (PATIENT_ASSIGNMENT). Xử lý ca "Đã chuyển bác sĩ": gửi hướng dẫn, chỉ dẫn của bác sĩ, đóng ca |
| Bác sĩ trực (Doctor, `on_duty`) | Web lâm sàng | Như bác sĩ, cộng: nhận ca khi bác sĩ phụ trách vắng; nhận ca sau 30 phút bác sĩ chưa trả lời; **nhận thay** ca Khẩn không y tá nào nhận kịp; khi không có điều dưỡng trưởng trực thì thấy cả ca quá hạn |
| Hệ thống | — | Tạo ca, xếp mức độ, đẩy banner, chọn bác sĩ khi chuyển, đếm hạn, ghi lịch sử và thông báo cho mẹ |

### 1.2 Ca (CARE_CASE) sinh ra từ đâu

| Mẹ làm gì | Màn hình mẹ thấy | Ca | Nguồn ca |
|---|---|---|---|
| Báo cáo chỉ số **vượt ngưỡng** (THRESHOLD_RULE) | S-028 (màn hình duy nhất được dùng chữ "Cảnh báo") | Có | Báo cáo chỉ số |
| Báo cáo chỉ số **dưới ngưỡng** | S-026 | Có | Báo cáo chỉ số |
| Báo cáo có **ít nhất 1 triệu chứng** | S-026 | Có, luôn luôn, bất kể ngưỡng | Triệu chứng |
| Chỉ số bình thường, không triệu chứng | S-027 | Không | — |
| Chatbot → mẹ bấm "Kết nối y tá" | Tiến trình ca trong chat / S-026 | Có | Chatbot |

Ca mới luôn ở trạng thái **Chưa xem**, **chưa ai nhận**, lịch sử ghi "Hệ thống"; mẹ nhận thông báo "đã gửi tới nhân viên y tế".

### 1.3 Mức độ và thời hạn

| Mức | Khi nào | Nhận trong | Xử lý trong (sau khi nhận) | Bác sĩ trực được nhận thay sau | Gây chú ý (âm báo, đếm trên tab) |
|---|---|---|---|---|---|
| **Khẩn** | Triệu chứng báo động (12 dấu hiệu PRD M3 + D-123), cờ nguy hiểm của chatbot, hoặc giá trị mức nặng | 5 phút | 10 phút | 15 phút | Có |
| **Cao** | Vượt ngưỡng hoặc dưới ngưỡng | 15 phút | 30 phút | — | Không |
| **Thường** | Còn lại | 30 phút | 120 phút | — | Không |

Các con số đọc từ bảng RESPONSE_RULE (nháp của nhóm, **chờ SME xác nhận**), không viết cứng trong code. "Xử lý" = gửi hướng dẫn, chuyển bác sĩ hoặc đóng ca.

### 1.4 Hai trục của một ca: trạng thái và người giữ

- **Trạng thái** (giống hệt tên bên mẹ): Chưa xem → Đã xem → (Đã chuyển bác sĩ) → Đã xử lý. Chỉ đi tới, không lùi. Bỏ qua "Đã xem" thì hệ thống tự ghi bước đó.
- **Người giữ** (`claimed_by`): chưa ai nhận → y tá X giữ → (trả ca / hết ca) → chưa ai nhận. Đổi người giữ **không** đổi trạng thái.
- **Ai chịu trách nhiệm lúc này** (BR-018), luôn có tên trên trang ca: y tá đang giữ (nếu còn trong ca) → nếu ca tự do: điều dưỡng trưởng đang trực → nếu không có: bác sĩ trực. Ca đã chuyển: bác sĩ được giao.

### 1.5 Luồng của y tá

1. Mọi trang đều có **banner** ở đầu: mỗi mẹ một dòng (ca gấp nhất của mẹ, số ca, đã chờ bao lâu, còn bao nhiêu phút để nhận). Y tá thấy các ca Khẩn và Cao chưa ai nhận.
2. **Danh sách ca** có 4 tab: "Của tôi và chưa ai nhận" (mặc định) · "Chỉ ca của tôi" · "Chưa ai nhận" · "Toàn khoa"; lọc trạng thái (mặc định "Chưa xem"); sắp xếp "Ưu tiên" (mặc định) hoặc "Mới nhất". Trang tự cập nhật khoảng 2 giây sau khi có thay đổi, không nháy (D-206, đề xuất).
3. Mở ca → **Nhận ca**: ca thành "Đã xem", y tá thành người giữ; y tá khác chỉ xem được và ca rời danh sách mặc định của họ. Hành động đầu tiên trên một ca tự do (gửi hướng dẫn, chuyển, đóng) cũng là nhận ca.
4. **Gửi hướng dẫn** (mẫu hoặc tự viết, tối đa 1000 ký tự): không đổi trạng thái; mẹ nhận thông báo.
5. Rẽ nhánh:
   - **Đóng ca** → "Đã xử lý": chỉ với ca **Thường** và chỉ khi đã gửi ít nhất một phản hồi. Ca vượt / dưới ngưỡng, có triệu chứng báo động, hoặc chatbot đánh dấu nguy hiểm thì **bắt buộc chuyển bác sĩ** (nút đóng bị ẩn, có dòng giải thích).
   - **Chuyển bác sĩ** → "Đã chuyển bác sĩ": hệ thống chọn bác sĩ, y tá chỉ thấy "Sẽ gửi tới: BS. …" trước khi xác nhận (xem 1.7).
   - **Trả ca**: ca tự do trở lại, trạng thái giữ nguyên.
6. 15 phút trước khi hết ca, nếu còn giữ ca mở: nhắc trả ca hoặc nhờ điều dưỡng trưởng giao lại. Hết ca: các ca của chị tự thành tự do (vẫn ghi chị là người giữ cuối) và quay lại banner.

### 1.6 Luồng của điều dưỡng trưởng

- Danh sách mặc định "Toàn khoa".
- Banner riêng: **"chưa nhận đúng hạn"** (ca tự do quá hạn nhận) và **"đã nhận nhưng quá hạn chưa xử lý"** (ca giữ mà đứng yên quá hạn xử lý, hoặc được giao mà chưa bấm nhận).
- Trang **"Giao ca"**: cột trái là các ca cần y tá (quá hạn lên trước), mỗi ca có ô chọn y tá đã xếp sẵn: y tá đang theo mẹ này lên đầu, rồi y tá ít ca nhất; cột phải là từng y tá đang trực với số ca đang giữ (bao nhiêu Khẩn) và danh sách ca. Chọn → "Giao ca". Giao không đổi trạng thái; y tá được giao phải bấm **Nhận ca**.

### 1.7 Chuyển bác sĩ và luồng của bác sĩ

Khi y tá chuyển, hệ thống chọn bác sĩ theo thứ tự (BR-011):

1. Bác sĩ phụ trách của mẹ, nếu **Có mặt**.
2. Nếu bác sĩ phụ trách **Vắng** → bác sĩ đang trực.
3. Nếu không xác định được bác sĩ phụ trách có mặt hay không → vẫn gửi bác sĩ phụ trách, y tá được cảnh báo.
4. Mẹ không có bác sĩ phụ trách → bác sĩ trực; không ai trực → **mọi bác sĩ** đều thấy ca (cảnh báo cho y tá).

Sau 30 phút kể từ khi chuyển mà bác sĩ chưa trả lời, bác sĩ trực cũng được báo và được xử lý (ca vẫn thuộc bác sĩ được giao).

Bác sĩ: danh sách mặc định lọc "Đã chuyển bác sĩ", sắp "Mới nhất"; chuông "Thông báo" đếm ca chuyển tới mình; bảng xử lý chỉ có cột "Đã chuyển bác sĩ" và "Đã xử lý". Trên trang ca: gửi hướng dẫn, thêm / sửa **chỉ dẫn của bác sĩ** (cờ theo dõi chỉ số cho mẹ), **đóng ca**. Ca chưa chuyển chỉ xem được.

Bác sĩ trực có thêm tab **"Khẩn, chưa y tá nào nhận"**: ca Khẩn tự do đã chờ quá 15 phút, hoặc mọi ca Khẩn tự do khi không y tá nào trong ca → **Nhận thay**: ca thành "Đã chuyển bác sĩ", giao cho chính bác sĩ, bước "Đã xem" ghi tên bác sĩ. Không có gì tự xảy ra: luôn có một người bấm.

### 1.8 Mẹ thấy gì trong lúc đó

Mỗi bước tạo một thông báo cho mẹ (nếu mẹ bật "Phản hồi báo cáo"): đã gửi → đã xem → đã chuyển bác sĩ → có phản hồi → đã xử lý. S-026 hiện thanh tiến trình, các phản hồi, và **"Y tá X đang theo dõi báo cáo của bạn"** khi có người giữ, hoặc "Đang chờ y tá" khi ca tự do (không hiện việc trả qua trả lại, không hứa thời gian). Ca Khẩn luôn kèm câu dặn: thấy nặng hơn thì đừng chờ, gọi bệnh viện / đến cấp cứu.

### 1.9 Các trang web lâm sàng hiện có

| Trang | Đường dẫn | Ai thấy | Màn hình spec |
|---|---|---|---|
| Đăng nhập (chọn nhân viên mẫu) | `/staff` | Mọi người | — (D-107) |
| Tổng quan | `/staff/{id}/dashboard` | Mọi người | D-85 (không có mockup) |
| Bảng xử lý (cột theo trạng thái) | `/staff/{id}/board` | Mọi người; bác sĩ chỉ 2 cột | D-85, D-114 |
| Danh sách ca | `/staff/{id}/cases` | Mọi người | S-061 (y tá), S-061D (bác sĩ) |
| Trang ca | `/staff/{id}/cases/{case}` | Mọi người (theo quyền xem BR-010) | S-064 (y tá), S-064D (bác sĩ) |
| Giao ca | `/staff/{id}/assign` | Chỉ điều dưỡng trưởng | **chưa có ID / spec** |
| Thông báo | `/staff/{id}/notifications` | Chỉ bác sĩ (y tá bị chuyển về danh sách) | S-059 |
| Chỉ số | `/staff/{id}/metrics` | Mọi người | D-113 |

Thao tác (POST, trên trang ca): `/view` (nhận ca khi chưa xem), `/take`, `/hand-back`, `/take-over`, `/assign`, `/escalate`, `/guidance`, `/instructions`, `/close`. Header có nút "Âm báo ca khẩn: Bật / Tắt" và đổi ngôn ngữ.

---

## 2. Sơ đồ

### 2.1 Từ mẹ tới bác sĩ (tổng thể)

```mermaid
flowchart LR
    subgraph M["Mẹ · app"]
        M1["Gửi báo cáo chỉ số / triệu chứng"]
        M2["Chatbot: bấm Kết nối y tá"]
        M9["S-026: tiến trình, phản hồi, ai đang theo dõi"]
    end
    subgraph S["Hệ thống"]
        S1{"Vượt / dưới ngưỡng<br/>hoặc có triệu chứng?"}
        S0["S-027: không tạo ca"]
        S2["Tạo ca: Chưa xem, chưa ai nhận<br/>xếp mức Khẩn / Cao / Thường"]
        S3["Banner trên mọi trang<br/>+ âm báo nếu Khẩn"]
        S4{"Chọn bác sĩ (BR-011)"}
    end
    subgraph N["Y tá · đang trong ca"]
        N1["Nhận ca → Đã xem"]
        N2["Gửi hướng dẫn"]
        N3{"Ca Thường<br/>và đã phản hồi?"}
        N4["Đóng ca → Đã xử lý"]
        N5["Chuyển bác sĩ"]
        N6["Trả ca / hết ca → tự do"]
    end
    subgraph H["Điều dưỡng trưởng"]
        H1["Giao ca cho y tá đang trực<br/>(ca quá hạn, ca đứng yên)"]
    end
    subgraph D["Bác sĩ"]
        D1["Ca Đã chuyển bác sĩ"]
        D2["Gửi hướng dẫn / chỉ dẫn của bác sĩ"]
        D3["Đóng ca → Đã xử lý"]
        D4["Bác sĩ trực: Nhận thay ca Khẩn<br/>không ai nhận sau 15 phút"]
    end
    M1 --> S1
    S1 -- "không" --> S0
    S1 -- "có" --> S2
    M2 --> S2
    S2 --> S3 --> N1
    S3 -- "quá hạn nhận" --> H1 --> N1
    S3 -- "Khẩn, quá 15 phút" --> D4 --> D1
    N1 --> N2 --> N3
    N3 -- "có" --> N4
    N3 -- "không: bắt buộc" --> N5 --> S4 --> D1
    N1 -.-> N6 -.-> S3
    D1 --> D2 --> D3
    S2 -. "thông báo" .-> M9
    N2 -. "phản hồi" .-> M9
    D2 -. "phản hồi" .-> M9
```

### 2.2 Trạng thái × người giữ

```mermaid
stateDiagram-v2
    direction LR
    state "Chưa xem · tự do" as NV_FREE
    state "Chưa xem · được giao, chờ nhận" as NV_ASSIGNED
    state "Đã xem · y tá giữ" as V_HELD
    state "Đã xem · tự do" as V_FREE
    state "Đã chuyển bác sĩ" as ESC
    state "Đã xử lý" as DONE
    [*] --> NV_FREE: Hệ thống tạo ca
    NV_FREE --> V_HELD: Y tá nhận ca
    NV_FREE --> NV_ASSIGNED: ĐD trưởng giao
    NV_ASSIGNED --> V_HELD: Y tá bấm nhận
    NV_ASSIGNED --> NV_FREE: Trả ca / hết ca
    NV_FREE --> ESC: Y tá chuyển ngay (cũng là nhận ca)
    V_HELD --> V_FREE: Trả ca / hết ca
    V_FREE --> V_HELD: Y tá nhận / ĐD trưởng giao
    V_HELD --> ESC: Chuyển bác sĩ
    NV_FREE --> ESC: Bác sĩ trực nhận thay (Khẩn)
    V_FREE --> ESC: Bác sĩ trực nhận thay (Khẩn)
    V_HELD --> DONE: Đóng ca (chỉ Thường, đã phản hồi)
    ESC --> DONE: Bác sĩ đóng ca
    DONE --> [*]
```

### 2.3 Đồng hồ của một ca Khẩn (theo RESPONSE_RULE nháp)

```mermaid
flowchart LR
    T0["0 phút<br/>ca tạo, banner + âm báo<br/>cho y tá đang trực"] --> T5["5 phút chưa ai nhận<br/>ĐD trưởng: chưa nhận đúng hạn"]
    T5 --> T15["15 phút vẫn tự do<br/>bác sĩ trực được Nhận thay"]
    T0 --> TN["Y tá nhận ca"] --> T10["10 phút sau khi nhận chưa xử lý<br/>ĐD trưởng: đã nhận nhưng quá hạn"]
    TN --> TE["Chuyển bác sĩ"] --> T30["30 phút bác sĩ chưa trả lời<br/>bác sĩ trực cũng nhận"]
```

Ca Cao: nhận 15 / xử lý 30 phút, không có bước bác sĩ trực nhận thay; ca Thường: 30 / 120 phút. Chỉ Khẩn gây âm báo.

---

## 3. Tham khảo UI/UX từ các phần mềm lâm sàng khác

Nguồn là tài liệu công khai (blog nhà cung cấp, hướng dẫn sử dụng, design system), nhóm **chưa dùng thử** sản phẩm nào; phần quy trình phân việc đã so sánh ở `docs/build/cli-workflow-benchmark.md`. Bảng dưới chỉ giữ những gì dùng được cho giao diện.

| # | Mẫu thiết kế | Thấy ở đâu | Gợi ý cho Mẹ & Bé 360 |
|---|---|---|---|
| R1 | **Hàng đợi xếp theo mức rủi ro**, không theo thời gian; mỗi dòng chỉ ~4 thông tin: tên, mức, lý do một dòng, chờ bao lâu | Mindbowser (RPM dashboard), HRS ClinicianConnect, Current Health, Biofourmis | Giữ "Ưu tiên" mặc định; gọn bảng danh sách còn 5–6 cột, bỏ cuộn ngang |
| R2 | **Màn chính để phân loại, màn chi tiết để xử lý**; mở chi tiết ở **khung bên** để không mất danh sách | Mindbowser; HRS "Quick View" (đổi bệnh nhân không đóng khung) | Cân nhắc xem nhanh ca ở khung phải của danh sách |
| R3 | Mỗi cảnh báo kèm **giá trị, ngưỡng / nền của chính bệnh nhân, xu hướng, việc nên làm** | Mindbowser | Dòng ca nên có "việc tiếp theo" (Nhận / Chuyển bác sĩ / Đóng) và giá trị so với ngưỡng |
| R4 | **Ít mức, chỉ mức nặng nhất được làm gián đoạn**, có người cụ thể và hạn xác nhận; mức "xem trong ngày" vào danh sách, không kêu | Onix (4 tầng), AAMI, Vocera, TigerConnect | Đã đúng (chỉ Khẩn có âm báo). Banner nên tách rõ Khẩn và Cao |
| R5 | **Tag chỉ để báo trạng thái**: tính từ, không phải nút, không gắn link; ít loại; mỗi trạng thái một màu ở mọi nơi; không chỉ dựa vào màu; tương phản WCAG AAA | NHS design system (Tag) | Hiện có 3 loại pill cùng tông đỏ (Khẩn, Chưa xem, "chưa xử lý đúng hạn"): cần hệ thống tag 3 nhóm tách biệt: mức, trạng thái, hạn |
| R6 | **Thanh thông tin bệnh nhân** (patient banner) cố định ở đầu trang chi tiết: định danh, tuổi thai, bác sĩ phụ trách | NHS CUI, VA Clinical Design System (header dính khi có ngữ cảnh bệnh nhân, tối đa 2 hành động chính) | Trang ca dài: giữ dòng tên mẹ + mức + người giữ + nút chính dính ở đầu khi cuộn |
| R7 | **Mỗi việc một người có tên**, người khác thấy "đã có người nhận" | Epic In Basket (lọc "Not Taken By Others"), Onix | Đã có "Nhận ca"; cần chip người giữ nhất quán ở danh sách, bảng, banner |
| R8 | **Bàn giao ca trực**: chia 3 nhóm (chờ xem / đã xử lý / đang dở), ghi chú ngắn cho người ca sau, tóm tắt cuối ca | Mindbowser; checklist giao ca (MHA, Cleveland Clinic) | Chưa có màn "Bàn giao ca trực"; nhắc 15 phút hiện chỉ là banner |
| R9 | Sắp xếp nhiều cột (mức rồi thời gian), nền màu cho dòng ưu tiên cao, ẩn / đổi thứ tự cột | Epic In Basket | Nền dòng theo mức (đã có viền trái đỏ), có thể thêm sắp theo cột |
| R10 | Ghi chú mở **không mất khi bấm ra ngoài**; lưu bộ lọc; làm mới không tải lại trang | HRS ClinicianConnect | Đã có làm mới không nháy (D-133); giữ bản nháp hướng dẫn khi trang cập nhật |
| R11 | Tách **chỉ số / phân tích** khỏi màn lâm sàng | Mindbowser | Đã tách trang "Chỉ số"; giữ như vậy |
| R12 | HIS trong nước: đăng nhập xong **chọn khoa / phòng** làm ngữ cảnh làm việc | VNPT HIS (hướng dẫn app) | Về sau: chọn khoa / ca trực khi đăng nhập thay cho chọn tên |

### Nhận xét giao diện hiện tại (xem trên máy local, 19/12/2026)

1. **"Giao ca" dễ hiểu nhầm**: trong bệnh viện "giao ca" thường là bàn giao ca trực. Trang này là phân ca bệnh cho y tá. *Đã sửa (D-141): "Phân công ca" / nút "Phân công".*
2. **"Y tá" và "Điều dưỡng" lẫn nhau**: nhân viên là "Y tá", trưởng là "Điều dưỡng trưởng". Bệnh viện Việt Nam thường dùng "Điều dưỡng" → cần một từ thống nhất (hỏi Thu Cúc).
3. **Bảng danh sách ca phải cuộn ngang** ở bề rộng ~1200 px; cột "Chờ bao lâu" và nút nằm ngoài màn. *Đã sửa (D-141): 8 cột (bác sĩ 7), điện thoại xem dạng thẻ.*
4. **Pill cạnh tranh nhau**: mức (Khẩn), trạng thái (Chưa xem), hạn ("chưa xử lý đúng hạn"), nguồn ("Có triệu chứng báo động") cùng tông đỏ / cam (xem R5). *Đã sửa (D-141): 4 họ tag khác hình.*
5. **Ca y tá đang giữ mà vẫn "Chưa xem"** hiện chip "Ca của bạn" cùng nút "Nhận ca" và "Diễn biến ca" ghi "Y tá đã nhận". Có hai trường hợp: điều dưỡng trưởng giao mà y tá chưa nhận, hoặc y tá gửi hướng dẫn trước khi bấm nhận (gửi hướng dẫn không đổi trạng thái, BR-008). *Đã sửa phần hiển thị (D-141): "Được giao cho bạn · chưa nhận" + diễn biến "Đã giao cho y tá"; ca đã phản hồi thì nút là "Đánh dấu Đã xem".* Còn mở cho spec-CLI (Trung): gửi hướng dẫn trên ca "Chưa xem" có nên tự ghi "Đã xem" như khi chuyển hoặc đóng (D-43) không.
6. **Trang ca rất dài** (phản hồi, form hướng dẫn, diễn biến, lần khám, chỉ dẫn, tiền sử, lịch sử chỉ số, lịch sử khám): nút chính cuộn mất (xem R6). *Đã sửa một phần (D-141): thanh đầu dính (tên, mức, trạng thái, người giữ, "Đến phần xử lý").*
7. **Header chật**: "Đang trực đến 19:00 · đổi" xuống dòng, chữ "đổi" rơi một mình. *Đã sửa trên máy tính (D-141); trên điện thoại header vẫn tràn ngang.*
8. **Thanh điều hướng khác nhau theo vai trò** (4–5 mục) mà không có dấu vai trò rõ ngoài dòng nhỏ ở header.
9. Mẫu hướng dẫn trong dữ liệu mẫu lẫn tiếng Anh / tiếng Việt (nội dung, không phải lỗi UI: chờ bản mẫu của bệnh viện).

---

## 4. Bàn giao cho người làm UI

### 4.1 Phạm vi

Thiết kế lại giao diện web lâm sàng (CLI) cho 3 vai: y tá, điều dưỡng trưởng, bác sĩ (kể cả bác sĩ trực). **Không đổi luồng, quy tắc, dữ liệu**: luồng ở phần 1 là đầu vào cố định; muốn đổi luồng thì đề xuất qua spec-CLI (chủ: Trung) trước.

Màn hình cần thiết kế (theo thứ tự ưu tiên):

| Ưu tiên | Màn hình | Trạng thái spec | Ghi chú |
|---|---|---|---|
| P1 | Danh sách ca (S-061 / S-061D) | Có spec, cần cập nhật | Tab, lọc, dòng ca gọn, không cuộn ngang, chip người giữ |
| P1 | Trang ca (S-064 / S-064D) | Có spec, cần cập nhật | Thanh mẹ + hành động dính đầu trang; trạng thái "được giao, chờ nhận"; diễn biến ca |
| P1 | Banner ca gấp (mọi trang) | Không có màn riêng | Một dòng mỗi mẹ, tách Khẩn / Cao / quá hạn |
| P1 | Phân công ca (điều dưỡng trưởng) | **Chưa có ID và spec** | Ánh + Chi cấp ID, viết spec |
| P2 | Header + điều hướng theo vai | Không có | Vai, ca trực đến mấy giờ, âm báo, ngôn ngữ |
| P2 | Tổng quan, Bảng xử lý | D-85, không mockup | |
| P2 | Thông báo bác sĩ (S-059) | Không mockup | |
| P3 | Bàn giao ca trực (mới, xem R8) | Chưa có trong spec | Chỉ là ý tưởng: cần quyết định của nhóm |

### 4.2 Ràng buộc bắt buộc (test sẽ hỏng nếu vi phạm)

- **Không dùng chữ "Alert" / "Cảnh báo"** ở bất kỳ trang nhân viên nào, kể cả tên file, class CSS (ALR BR-010). Chỉ S-028 bên mẹ được dùng.
- **Không viết cứng ngưỡng hay hạn**: ngưỡng từ THRESHOLD_RULE, hạn từ RESPONSE_RULE (đọc qua code có sẵn).
- **Tên trạng thái giống hệt bên mẹ**: Chưa xem / Đã xem / Đã chuyển bác sĩ / Đã xử lý.
- **Ba mức**: Khẩn / Cao / Thường, hiển thị giống nhau ở mọi nơi (BR-016). Chỉ Khẩn được gây âm báo (BR-021).
- **Mọi chữ mới trên giao diện** phải có dòng tiếng Anh + tiếng Việt trong `docs/ui-label-reference.md` (test kiểm tra).
- Nút bị cấm theo vai thì **ẩn** (D-133), máy chủ vẫn tự từ chối; không dựa vào giao diện để chặn quyền.
- Không thêm thư viện / framework (AGENTS.md §2); giao diện là Jinja2 + CSS + JS thuần.

### 4.3 Nơi sửa

- Template: `app/mb360/templates/staff_base.html` (header, nav, banner), `cases.html`, `case.html`, `staff_assign.html`, `staff_dashboard.html`, `staff_board.html`, `staff_notices.html`, `staff_metrics.html`, `staff_select.html`, `_case_card.html`, `_staff_filters.html`.
- Style và hành vi: `app/mb360/static/staff.css`, `app/mb360/static/staff.js` (làm mới từng phần mỗi 60 giây, giữ vị trí cuộn, âm báo).
- Dữ liệu cho trang: `app/mb360/cli/routes.py`, `queue.py`; logic quyền `actions.py` (**không đổi khi làm UI**).
- Ảnh mockup cũ: `screens/img/S-061*.png`, `S-064*.png`; spec: `screens/screen-spec-S-061*.md`, `S-064*.md`; bộ UI cuối của nhóm: `screens/ui-final/`.

### 4.4 Chạy thử

```bash
uv run --no-sync python -m uvicorn mb360.server:app --app-dir app --host 127.0.0.1 --port 8765
```

Mở `http://127.0.0.1:8765/staff`, chọn nhân viên mẫu (không cần mật khẩu ở máy local). Nên xem lần lượt: **Hoàng Thị Yến** (điều dưỡng trưởng, ca 07:00–19:00), **Phạm Thị Lan** (y tá), **Lê Thị Hạnh** (y tá ca đêm 19:00–07:00, để xem "ngoài ca trực" ban ngày), một bác sĩ phụ trách và bác sĩ đang trực. Kiểm tra trước khi nộp:

```bash
PYTHONIOENCODING=utf-8 uv run python -m pytest -q -p no:warnings --deselect tests/integration/test_acc_profile_pages.py::test_profile_page
```

### 4.5 Câu hỏi còn mở (không tự quyết)

- Giá trị RESPONSE_RULE, nhắc 15 phút trước hết ca, câu chữ S-026: chờ SME lâm sàng (spec-CLI §10 Q29).
- Quy tắc lịch trực và bàn giao của Thu Cúc (Q30); y tá theo mẹ hay theo hàng đợi (Q31).
- "Y tá" hay "Điều dưỡng"; tên trang "Giao ca".
- Màn "Bàn giao ca trực" (R8) có vào MVP không.

### 4.6 Người duyệt

Màn hình: Ánh + Chi (chủ `screens/`), Trung duyệt. Luồng CLI: Trung. Câu chữ S-026 và chữ "Cảnh báo": Tâm (ALR). Mỗi lần agent sửa code / template: thêm mục vào `docs/build/build-log.md`.

---

**Nguồn tham khảo**: [Mindbowser — RPM dashboard design](https://www.mindbowser.com/rpm-dashboard-design/) · [NHS design system — Tag](https://service-manual.nhs.uk/design-system/components/tag) · [HRS ClinicianConnect release notes](https://www.healthrecoverysolutions.com/release-notes/clinicianconnect) · [Onix — RPM alert fatigue design](https://health.onix-systems.com/insights/rpm-alert-fatigue-design/) · [VA Clinical Design System — Header](https://department-of-veterans-affairs.github.io/clinical-design/components/header) · [Epic In Basket — U. Iowa](https://epicsupport.sites.uiowa.edu/node/1801) · [Epic Nurse SmartUser NUR204](https://ce.icep.wisc.edu/epic-nurse-smartuser-program/2026-2027-nur204) · [AVIA marketplace — HRS, Biofourmis, Current Health](https://marketplace.aviahealth.com/compare/25175/50374) · [Biofourmis platform](https://biofourmis.com/platform) · [VNPT HIS app](https://apps.apple.com/vn/app/id1384906577) · [AAMI — secondary alarm notification](https://www.aami.org/docs/default-source/foundation/alarms/bit/2017horizons_secondary_notification.pdf) · các nguồn quy trình trong `docs/build/cli-workflow-benchmark.md`.
