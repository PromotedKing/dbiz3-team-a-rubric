# Hướng dẫn sử dụng hệ thống Mẹ & Bé 360

Tài liệu cho người dùng thử và người chấm: cách mở hệ thống, các tài khoản mẫu để đăng nhập, và các bước demo chính. Mọi tên người, số điện thoại, mã hồ sơ dưới đây đều là **dữ liệu giả** (AGENTS.md quy tắc 3). Nội dung y khoa trong app là dữ liệu mẫu, đang chờ bệnh viện duyệt.

> **Mật khẩu web nhân viên y tế không được ghi trong file này.** Repo đang để công khai (public), nên mọi mật khẩu hay API key ghi vào đây sẽ lộ cho bất kỳ ai. Cách lấy mật khẩu: xem [mục 2.3](#23-mật-khẩu-nhóm-trên-bản-host).

## 1. Mở hệ thống

| Cách | Địa chỉ | Ghi chú |
|---|---|---|
| Trên internet (Render) | https://mother-baby-360.onrender.com | Gói miễn phí: server ngủ sau 15 phút không ai dùng, lần mở đầu chờ khoảng 1 phút. Mở trước buổi demo vài phút. |
| Trên máy của nhóm | http://localhost:8000 | Chạy theo các lệnh bên dưới, từ thư mục gốc của repo. |

```powershell
uv sync
```

```powershell
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

- Địa chỉ gốc `/` tự chuyển sang **app TCI mô phỏng** (`/tci`), là nơi mẹ mở Mẹ & Bé 360.
- Trên máy tính, bên cạnh khung app có **bảng demo**, gồm các nút: "Chạy lại từ lần mở đầu tiên", "Web nhân viên y tế (bác sĩ, y tá) ↗", "Mở bằng tài khoản TCI khác ›" và "Ẩn bảng này". Trên điện thoại, bảng này không hiện.
- Nút "Tiếng Anh" / "Tiếng Việt" đổi ngôn ngữ giao diện.
- Dữ liệu trên máy được giữ trong `.local/mb360-app.sqlite` (git-ignored). Mỗi lần merge vào `main`, Render deploy lại và dữ liệu mẫu được nạp lại từ đầu.

## 2. Thông tin đăng nhập

### 2.1 Mẹ (app Mẹ & Bé 360)

Mẹ **không có mật khẩu**: Mẹ & Bé 360 nằm trong app bệnh nhân TCI, nên mẹ mở từ app TCI là vào thẳng, không đăng nhập lại (ACC FR-015). Cách app TCI thật chuyển danh tính sang chưa được quyết định (spec-ACC §10 Q9), nên repo dùng một app TCI mô phỏng.

- **Tài khoản mặc định**: mở `/tci` → bấm ô **Mẹ & Bé 360**. Hệ thống vào bằng tài khoản Nguyễn Thị Mai.
- **Đổi sang tài khoản khác**: trên bảng demo bấm **Mở bằng tài khoản TCI khác ›** (`/tci/accounts`) → bấm **Mở** cạnh tên mẹ. Trên bản host, trang này hỏi mật khẩu nhóm (mục 2.3).
- **Danh sách này hiện 3 mẹ**, mỗi mẹ một tình huống: **An Nhiên** (mới mang thai, chưa có gì), **Lan** (mai có lịch khám), **Mai** (còn 10 ngày tới lịch khám). Phạm Ngọc Mai và Đỗ Thị Hương chỉ còn trong dữ liệu mẫu và trên web nhân viên y tế.
- Mỗi lúc chỉ dùng được một mẹ trên một trình duyệt: mở mẹ khác thì phiên của mẹ trước hết hạn.

| Họ tên | Mã tài khoản TCI | Ngày sinh | Số điện thoại | Mã hồ sơ khám | Dùng để xem |
|---|---|---|---|---|---|
| **Nguyễn Thị Mai** (mặc định) | `tci-000200` | 12/04/1996 | 0912000678 | TC-00200 | Hồ sơ đầy đủ nhất, luôn ở tuần thai 24 + 3–4 ngày tính từ ngày tạo dữ liệu. Có 5 lần khám, 3 chỉ số bác sĩ dặn theo dõi (huyết áp, đường huyết, đạm niệu), 12 báo cáo, 3 ca (có 1 ca đã chuyển bác sĩ), nhật ký có ảnh, lịch hẹn sau 10 ngày. Bác sĩ phụ trách: BS. Trần Thu Hà. |
| Nguyễn Thị Lan | `tci-000123` | 12/04/1996 | 0900000101 | TC-00123 | Tuần 32. 6 lần khám (4 lần có ảnh siêu âm), theo dõi huyết áp và đường huyết, 3 ca (1 đã xử lý, 2 chưa xem), nhiều nhật ký, ngày mai có lịch khám. Bác sĩ phụ trách: BS. Nguyễn Văn A. |
| Phạm Ngọc Mai | `tci-000126` | 14/02/1990 | 0900000104 | TC-00126 | 2 lần khám, theo dõi huyết áp, 2 ca (1 đã chuyển bác sĩ, 1 từ chatbot). Bác sĩ phụ trách: BS. Nguyễn Văn A. |
| Đỗ Thị Hương | `tci-000128` | 09/01/1986 | +84 (0)900 000 1060 | TC-00128 | 9 lần khám, theo dõi huyết áp, 2 ca. Phân công BS. Phạm Quốc Dũng đã hết hạn ngày 27/09/2026. Số điện thoại có định dạng quốc tế. |
| Nguyễn Thị An Nhiên | `tci-000133` | 16/05/1997 | 0900000111 | (không có) | Chưa liên kết hồ sơ khám: không có lần khám nào, chưa có báo cáo, nhật ký hay lịch hẹn. |

**Tạo một mẹ mới (luồng lần đầu mở app)**: trên `/tci/accounts`, điền mục **Mô phỏng tài khoản TCI khác** (họ tên, ngày sinh, giới tính, số điện thoại; mã hồ sơ khám không bắt buộc) rồi mở app. Mẹ mới sẽ đi qua các bước: Điều khoản → Hướng dẫn → Thiết lập thai kỳ → Trang chủ.
- Chọn giới tính **Nam** để xem màn báo app chỉ dành cho nữ.
- Chỉ nhập dữ liệu giả.

**Chạy lại từ đầu (cả An Nhiên, Lan và Mai)**: bấm **Chạy lại từ lần mở đầu tiên** trên bảng demo. Toàn bộ dữ liệu bị xóa và nạp lại dữ liệu mẫu, rồi mở mẹ nào trong 3 mẹ cũng đi lại các bước Điều khoản → Hướng dẫn → Thiết lập (ngày dự sinh điền sẵn từ bệnh viện). Khi web chỉ khởi động lại hoặc deploy, 3 mẹ vào thẳng Trang chủ. Trên bản host, nút này cũng hỏi mật khẩu nhóm, và nó xóa dữ liệu của mọi người đang dùng thử.

### 2.2 Nhân viên y tế (web nhân viên y tế)

Mở `/staff` (hoặc **Web nhân viên y tế (bác sĩ, y tá) ↗** trên bảng demo) → chọn tên → **Đăng nhập**. Chưa có tài khoản riêng cho từng nhân viên (spec-CLI §10 Q11 còn mở), nên không có mật khẩu cá nhân. Trên bản host, cả trang này hỏi một mật khẩu chung của nhóm (mục 2.3).

| Họ tên | Vai trò | Tên đăng nhập (dữ liệu mẫu) | Dùng để xem |
|---|---|---|---|
| **Phạm Thị Lan** | Y tá | `yt.lan` | Y tá của kịch bản demo: tiếp nhận ca của mẹ Nguyễn Thị Mai, phản hồi, chuyển bác sĩ. |
| **Trần Thu Hà** | Bác sĩ | `bs.thuha` | Bác sĩ phụ trách mẹ Nguyễn Thị Mai: nhận ca được chuyển, gửi hướng dẫn, đóng ca. |
| Nguyễn Văn A | Bác sĩ | `dr.nguyenvana` | Phụ trách Nguyễn Thị Lan và Phạm Ngọc Mai. Trạng thái: Có mặt. |
| Phạm Quốc Dũng | Bác sĩ | `dr.phamquocdung` | Phụ trách cũ của Đỗ Thị Hương. Trạng thái: Vắng. |
| Vũ Minh Hải | Bác sĩ | `dr.vuminhhai` | Bác sĩ đang trực: nhận ca khi bác sĩ phụ trách vắng (D-96, D-97). |
| Hoàng Thị Yến | Y tá | `nurse.hoangthiyen` | Y tá khác, xem cùng hàng chờ. |
| Lê Thị Hạnh | Y tá | `nurse.lethihanh` | Như trên. |
| Trần Thị B | Y tá | `nurse.tranthib` | Như trên. |

- Danh sách được sắp theo vai trò, rồi theo tên.
- Muốn đổi người, bấm **đổi** cạnh tên ở góc trên.
- Dữ liệu mẫu còn một y tá có tên rất dài, chỉ dùng để kiểm thử độ dài trường; trang đăng nhập ẩn y tá này.

Menu theo vai trò:
- **Y tá**: Tổng quan · Bảng xử lý · Danh sách ca (kèm số đếm) · Chỉ số.
- **Bác sĩ**: các mục như trên, cộng chuông Thông báo cho các ca y tá chuyển đến.

### 2.3 Mật khẩu nhóm trên bản host

Bản host khóa các trang người lạ không được vào bằng **một mật khẩu chung** (HTTP Basic, D-82): `/staff`, `/tci/accounts`, `/showcase` (gồm cả nút "Chạy lại từ lần mở đầu tiên") và `/metrics`.

- Khi trình duyệt hỏi: ô **tên người dùng** nhập gì cũng được (ví dụ `team`); ô **mật khẩu** nhập mật khẩu nhóm.
- **Lấy mật khẩu**: Render tự sinh. Xem tại Render → service `mother-baby-360` → **Environment** → biến `MB360_STAFF_PASSWORD`, hoặc hỏi Sang. Nhóm gửi mật khẩu cho giảng viên hoặc người chấm qua kênh riêng (tin nhắn, email), **không ghi vào repo**, issue hay pull request.
- Trên máy của nhóm: không đặt `MB360_STAFF_PASSWORD` thì các trang này mở tự do. Muốn thử màn hỏi mật khẩu thì đặt biến này trong `.env` (git-ignored).
- Nếu mật khẩu đã từng bị ghi vào file trong repo, tài liệu hay tin nhắn công khai: vào Render → Environment, tạo giá trị mới cho `MB360_STAFF_PASSWORD` rồi lưu. Render khởi động lại service với mật khẩu mới.

### 2.4 Chatbot và API key

- Không có key thì chatbot dùng **câu trả lời mẫu** (bảng demo ghi "Chatbot: câu trả lời mẫu"). Kịch bản demo vẫn chạy đủ.
- Muốn dùng LLM thật: đặt `GROQ_API_KEY` (ưu tiên, D-84) hoặc `GEMINI_API_KEY` (D-83).
  - Trên Render: đặt ở trang **Environment**.
  - Trên máy: đặt trong file `.env` (chép từ `env.example`; file này git-ignored).
  - **Không bao giờ** ghi key vào repo, vào file này hay vào pull request.
- Kiểm tra key trên máy:

```powershell
uv run python app/mb360/bot/llm.py
```

## 3. Kịch bản demo chính

### 3.1 Mẹ báo chỉ số vượt ngưỡng (tài khoản Nguyễn Thị Mai)

1. `/tci` → bấm **Mẹ & Bé 360** → Trang chủ ("Xin chào, Mẹ Mai!").
2. Bấm **Báo cáo chỉ số / triệu chứng** → chọn **Huyết áp** → nhập `150/95` → gửi.
3. Màn kết quả báo chỉ số vượt ngưỡng (S-028). Đây là màn duy nhất dùng chữ "Cảnh báo" (ALR BR-010). Ngưỡng lấy từ THRESHOLD_RULE: tâm thu ≥ 140 hoặc tâm trương ≥ 90 mmHg.
4. Bấm **Xem trạng thái**: ca ở trạng thái "Chưa xem".
5. Thử thêm:
   - Báo một **triệu chứng**: ca luôn vào hàng chờ y tá với trạng thái "Chưa xem", dù chỉ số có vượt ngưỡng hay không (ALR BR-007).
   - Mở **Chatbot**: hỏi một câu chung về thai kỳ, rồi hỏi một câu về sức khỏe của chính mẹ. Câu sau được đề nghị chuyển cho y tá, không được trả lời trực tiếp (BOT BR-001, BR-002).
   - Mở **Thai kỳ** (dòng thời gian, nhật ký), **Thông báo** và **Hồ sơ**.

### 3.2 Xem chỉ số của con

1. Mở app bằng **Nguyễn Thị Mai** → **Thai kỳ** → chọn tuần có lần khám → bấm vào lần khám (hoặc **Lịch khám › Lịch sử đặt › Xem kết quả**).
2. Trang ngày khám có ảnh siêu âm và hai nhóm: **Chỉ số của con** (tim thai, cân nặng ước tính, chiều dài thai) và **Chỉ số của mẹ**.
3. Cân nặng ước tính ghi mức tăng so với phiếu siêu âm trước. App chỉ nêu số, không kết luận con to hay nhỏ.

### 3.3 Y tá và bác sĩ xử lý ca

1. Mở `/staff` → chọn **Y tá: Phạm Thị Lan** → **Đăng nhập**.
2. **Tổng quan** → ô **Vượt ngưỡng, chưa xem** → mở ca vừa gửi → bấm **Nhận ca**. Ca có lịch sử chỉ số, các lần khám, triệu chứng và ghi chú của mẹ.
3. Bấm **Chuyển bác sĩ**. Y tá không được đóng ca vượt ngưỡng; chỉ bác sĩ được đóng (D-98, D-99).
4. Bấm **đổi** → chọn **BS. Trần Thu Hà** → chuông **Thông báo** hoặc **Bảng xử lý** → mở ca.
5. Bấm **Gửi hướng dẫn** → **Đóng ca**.
6. Quay lại app của mẹ: Trang chủ báo bác sĩ vừa gửi thông báo, và trạng thái ca chuyển thành "Đã xử lý".
7. Mục **Chỉ số** trên web nhân viên y tế (D-113, đề xuất) hiển thị tỷ lệ ca được phản hồi trong 30 phút, các ca trễ, chatbot và mức sử dụng của mẹ.

## 4. Địa chỉ kỹ thuật

| Địa chỉ | Dùng để | Cần mật khẩu nhóm trên bản host |
|---|---|---|
| `/livez` | Server còn chạy | Không |
| `/readyz` | Server và cơ sở dữ liệu sẵn sàng; Render dùng làm health check | Không |
| `/metrics` | Số liệu cho hệ thống giám sát (Prometheus) | Có |

Chi tiết: `docs/build/measurement-plan.md`. Cách deploy: `docs/build/adr-hosting.md` và `docs/build/mother-app-v1.md`.

## 5. Lưu ý

- Không nhập dữ liệu thật của bệnh nhân hay nhân viên vào bản host: ai có đường link đều mở được app của mẹ.
- Không ghi mật khẩu, API key hay token vào bất kỳ file nào trong repo, kể cả file này (AGENTS.md quy tắc 3).
- Danh sách tài khoản ở trên lấy từ `data/seed/` và `app/mb360/persona.py`. Khi các file này đổi, cập nhật lại mục 2.
