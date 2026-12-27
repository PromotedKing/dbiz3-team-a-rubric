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

- Địa chỉ gốc `/` mở **màn đăng nhập của app TCI mô phỏng** (D-208, đề xuất): chọn một mẹ → trang chủ TCI → bấm **Mẹ & Bé 360**.
- Trên máy tính, bên cạnh khung app có **bảng demo**, gồm các nút: "Đặt lại dữ liệu mẫu", "Web nhân viên y tế (bác sĩ, y tá) ↗", "Về màn đăng nhập ›" và "Ẩn bảng này". Trên điện thoại, bảng này không hiện.
- Nút "Tiếng Anh" / "Tiếng Việt" đổi ngôn ngữ giao diện.
- App và web **tự cập nhật** khoảng 2 giây sau khi có thay đổi (báo cáo mới, câu trả lời, số thông báo), không cần tải lại trang. Đang gõ dở thì nội dung trang chờ gõ xong mới đổi (D-206, đề xuất).
- Dữ liệu trên máy được giữ trong `.local/mb360-app.sqlite` (git-ignored). Mỗi lần merge vào `main`, Render deploy lại và dữ liệu mẫu được nạp lại từ đầu.

## 2. Thông tin đăng nhập

### 2.1 Mẹ (app Mẹ & Bé 360)

Mẹ **không có mật khẩu**: Mẹ & Bé 360 nằm trong app bệnh nhân TCI, nên mẹ mở từ app TCI là vào thẳng, không đăng nhập lại (ACC FR-015). Cách app TCI thật chuyển danh tính sang chưa được quyết định (spec-ACC §10 Q9), nên repo dùng một app TCI mô phỏng.

- **Đăng nhập app TCI**: mở link → chọn một trong 3 mẹ, không cần mật khẩu → vào trang chủ TCI bằng tài khoản mẹ đó → bấm ô **Mẹ & Bé 360**.
- **Đổi sang mẹ khác**: bấm **Đổi** ở góc phải trang chủ TCI, hoặc **Về màn đăng nhập ›** trên bảng demo.
- **Mỗi lần đăng nhập** sẽ đi lại phần mở đầu (Điều khoản → Hướng dẫn → Khai báo thai kỳ), chỉ trên trình duyệt đó. Người khác đang dùng cùng mẹ không bị ảnh hưởng; lần khám, báo cáo và nhật ký giữ nguyên. Đóng rồi mở lại Mẹ & Bé 360 thì vào thẳng Trang chủ.
- **Danh sách này hiện 3 mẹ**, mỗi mẹ một tình huống: **An Nhiên** (mới mang thai, chưa có gì), **Lan** (mai có lịch khám), **Mai** (còn 10 ngày tới lịch khám). Phạm Ngọc Mai và Đỗ Thị Hương chỉ còn trong dữ liệu mẫu, không hiện ở đâu trên app (D-204).
- Mỗi lúc chỉ dùng được một mẹ trên một trình duyệt: mở mẹ khác thì phiên của mẹ trước hết hạn.

| Họ tên | Mã tài khoản TCI | Ngày sinh | Số điện thoại | Mã hồ sơ khám | Dùng để xem |
|---|---|---|---|---|---|
| **Nguyễn Thị Mai** | `tci-000200` | 12/04/1996 | 0912000678 | TC-00200 | Hồ sơ đầy đủ nhất, luôn ở tuần thai 24 + 3–4 ngày tính từ ngày tạo dữ liệu. Có 5 lần khám, 3 chỉ số bác sĩ dặn theo dõi (huyết áp, đường huyết, đạm niệu), 12 báo cáo, 3 ca đều đã xử lý (từ D-181 không có sẵn ca vượt ngưỡng; muốn xem thì tự báo cáo như mục 3.2), nhật ký có ảnh, lịch hẹn sau 10 ngày. Bác sĩ phụ trách: BS. Trần Thu Hà. |
| Nguyễn Thị Lan | `tci-000123` | 12/04/1996 | 0900000101 | TC-00123 | Tuần 32. 6 lần khám (4 lần có ảnh siêu âm), theo dõi huyết áp và đường huyết, chưa có ca nào, nhiều nhật ký, ngày mai có lịch khám. Bác sĩ phụ trách: BS. Nguyễn Văn A. |
| Nguyễn Thị An Nhiên | `tci-000133` | 16/05/1997 | 0900000111 | (không có) | Chưa liên kết hồ sơ khám: không có lần khám nào, chưa có báo cáo, nhật ký hay lịch hẹn. |

**Tạo một mẹ mới**: ở màn đăng nhập bấm **Tạo tài khoản thử**, nhập họ tên, ngày sinh, số điện thoại (chỉ nhập dữ liệu giả). Tài khoản thử không có trong danh sách chọn: bấm **Đổi** rồi thì phải tạo lại.

**Đặt lại dữ liệu mẫu**: nút trên bảng demo, xóa toàn bộ dữ liệu đã nhập rồi nạp lại dữ liệu mẫu và về màn đăng nhập. Nút này xóa dữ liệu của mọi người đang dùng thử, nên app hỏi lại một lần trước khi làm. Chỉ muốn xem lại phần mở đầu thì đăng nhập lại, không cần nút này.

### 2.2 Nhân viên y tế (web nhân viên y tế)

Mở `/staff` (hoặc **Web nhân viên y tế (bác sĩ, y tá) ↗** trên bảng demo) → chọn tên → **Đăng nhập**. Chưa có tài khoản riêng cho từng nhân viên (spec-CLI §10 Q11 còn mở), nên không có mật khẩu cá nhân. Trên bản host cũng không cần mật khẩu (D-205, đề xuất).

| Họ tên | Vai trò | Tên đăng nhập (dữ liệu mẫu) | Dùng để xem |
|---|---|---|---|
| **Phạm Thị Lan** | Y tá | `yt.lan` | Y tá của kịch bản demo, có ca trực cả ngày lẫn đêm nên demo giờ nào cũng được: nhận ca của mẹ Nguyễn Thị Mai, phản hồi, chuyển bác sĩ. |
| **Trần Thu Hà** | Bác sĩ | `bs.thuha` | Bác sĩ đang trực, phụ trách mẹ Nguyễn Thị Mai: nhận ca được chuyển, gửi hướng dẫn, đóng ca. |
| Nguyễn Văn A | Bác sĩ | `dr.nguyenvana` | Phụ trách Nguyễn Thị Lan. Trạng thái: Có mặt. |
| Hoàng Thị Yến | **Điều dưỡng trưởng** | `nurse.hoangthiyen` | Phân công ca, xem ca bị trễ, giao lại ca. Trực 07:00 – 19:00. |
| Trần Thị B | Y tá | `nurse.tranthib` | Trực 07:00 – 19:00. |
| Lê Thị Hạnh | Y tá | `nurse.lethihanh` | Trực 19:00 – 07:00. |

- Danh sách ghi ai đang trực, ai ngoài ca. Y tá ngoài ca chỉ xem được, không xử lý ca.
- Muốn đổi người, bấm **đổi** cạnh tên ở góc trên.
- Dữ liệu mẫu còn một y tá có tên rất dài, chỉ dùng để kiểm thử độ dài trường; trang đăng nhập ẩn y tá này.

Menu theo vai trò:
- **Y tá**: Việc của tôi · Danh sách ca · Thông báo; bấm vào **thẻ tên** ở cuối menu để mở **Lịch trực**, **Tạm vắng** và **Kết thúc ca** (D-182, đề xuất).
- **Bác sĩ**: Việc của tôi · Danh sách ca · Thông báo; **Lịch trực** và **Các mẹ sau khám** mở từ trang Việc của tôi (D-184, đề xuất).
- **Điều dưỡng trưởng**: Giao ca · Tổng quan khoa · Lịch trực · Danh sách ca · Chỉ số · Thông báo (D-183, đề xuất).

### 2.3 Mật khẩu nhóm trên bản host

> **Từ 26/12/2026 (D-205, đề xuất) thầy cô không cần nhập gì:** app của mẹ, danh sách tài khoản, web nhân viên y tế và nút "Đặt lại dữ liệu mẫu" đều mở thẳng. Mật khẩu nhóm chỉ còn dùng cho `/metrics` và `/docs`; các dòng dưới đây áp dụng cho hai trang đó.

Bản host khóa các trang người lạ không được vào bằng **1234dbiz** (HTTP Basic, D-82): `/staff`, `/tci/accounts`, `/showcase` (gồm cả nút "Đặt lại dữ liệu mẫu") và `/metrics`.

- Khi trình duyệt hỏi: ô **tên người dùng** nhập gì cũng được (ví dụ `team`); ô **mật khẩu** nhập mật khẩu nhóm.
- **Lấy mật khẩu**: Render tự sinh. Xem tại Render → service `mother-baby-360` → **Environment** → biến `MB360_STAFF_PASSWORD`, hoặc hỏi Sang. Nhóm gửi mật khẩu cho giảng viên hoặc người chấm qua kênh riêng (tin nhắn, email), **không ghi vào repo**, issue hay pull request.
- Trên máy của nhóm: không đặt `MB360_STAFF_PASSWORD` thì các trang này mở tự do. Muốn thử màn hỏi mật khẩu thì đặt biến này trong `.env` (git-ignored).
- Nếu mật khẩu đã từng bị ghi vào file trong repo, tài liệu hay tin nhắn công khai: vào Render → Environment, tạo giá trị mới cho `MB360_STAFF_PASSWORD` rồi lưu. Render khởi động lại service với mật khẩu mới.

### 2.4 Chatbot và API key

- Không có key thì chatbot dùng **câu trả lời có sẵn** (bảng demo ghi "Chatbot: câu trả lời có sẵn"). Kịch bản demo vẫn chạy đủ.
- Muốn dùng LLM thật: đặt `GROQ_API_KEY` (ưu tiên, D-84) hoặc `GEMINI_API_KEY` (D-83).
  - Trên Render: đặt ở trang **Environment**.
  - Trên máy: đặt trong file `.env` (chép từ `env.example`; file này git-ignored).
  - **Không bao giờ** ghi key vào repo, vào file này hay vào pull request.
- Kiểm tra key trên máy:

```powershell
uv run python app/mb360/bot/llm.py
```

## 3. Kịch bản demo chính

### 3.1 Mẹ mở app lần đầu

Ở màn đăng nhập (`/tci/accounts`), chọn một mẹ hoặc tạo tài khoản thử.

1. Ở trang chủ TCI bấm **Mẹ & Bé 360** → màn đồng ý nói rõ app dùng thông tin nào, để làm gì. Chưa tích ô đồng ý thì không đi tiếp được.
2. **Hướng dẫn 3 trang**: kết quả khám tự về, nhật ký và chỉ số của mẹ, khi mẹ thấy bất thường. Bấm **Tiếp**, hoặc **Bỏ qua**.
3. **Khai báo thai kỳ**: nhập ngày dự sinh. Không nhớ thì bấm **Mẹ không biết? Tính từ kỳ kinh cuối**. Chiều cao, cân nặng không bắt buộc. Bấm **Bắt đầu**.
4. Trang chủ mở ra kèm 3 bước chỉ chỗ: nút báo cáo, Chatbot, Thông báo.

Muốn xem lại: **Hồ sơ** → **Xem lại hướng dẫn sử dụng**.

### 3.2 Mẹ báo chỉ số vượt ngưỡng (tài khoản Nguyễn Thị Mai)

1. `/tci` → bấm **Mẹ & Bé 360** → Trang chủ ("Xin chào, Mẹ Mai!").
2. Bấm **Báo cáo chỉ số / triệu chứng** → chọn **Huyết áp** → nhập `150/95` → gửi.
3. Màn kết quả báo chỉ số vượt ngưỡng (S-028). Đây là màn duy nhất dùng chữ "Cảnh báo" (ALR BR-010). Ngưỡng lấy từ THRESHOLD_RULE: tâm thu ≥ 140 hoặc tâm trương ≥ 90 mmHg.
4. Bấm **Xem trạng thái**: ca ở trạng thái "Chưa xem". Ca được giao ngay cho một y tá đang trực.
5. Thử thêm:
   - Báo một **triệu chứng**: ca luôn vào hàng chờ y tá với trạng thái "Chưa xem", dù chỉ số có vượt ngưỡng hay không (ALR BR-007).
   - Mở **Chatbot**: hỏi một câu chung về thai kỳ, rồi hỏi một câu về sức khỏe của chính mẹ. Câu sau được đề nghị chuyển cho y tá, không được trả lời trực tiếp (BOT BR-001, BR-002).
   - Ghi **38,5 °C** vào **Viết nhật ký hôm nay**: app gợi ý **Gửi cho y tá**; bấm vào thì báo cáo đã điền sẵn triệu chứng sốt, mẹ chỉ cần kiểm tra và gửi.
   - Mở **Thai kỳ** (dòng thời gian, nhật ký), **Thông báo** và **Hồ sơ**.

### 3.3 Xem chỉ số của con

1. Mở app bằng **Nguyễn Thị Mai** → **Thai kỳ** → chọn tuần có lần khám → bấm vào lần khám (hoặc **Lịch khám › Lịch sử đặt › Xem kết quả**).
2. Trang ngày khám có ảnh siêu âm và hai nhóm: **Chỉ số của con** (tim thai, cân nặng ước tính, chiều dài thai) và **Chỉ số của mẹ**.
3. Cân nặng ước tính ghi mức tăng so với phiếu siêu âm trước. App chỉ nêu số, không kết luận con to hay nhỏ.

### 3.4 Y tá và bác sĩ xử lý ca

1. Mở `/staff` → chọn **Y tá: Phạm Thị Lan** → **Đăng nhập**.
2. **Việc của tôi** → bấm **Nhận ca** ở ca vừa gửi (ca khẩn nằm trong khung đỏ); app mở luôn trang ca. Nếu ca đang giao cho y tá khác, trang ca ghi tên người đó; đăng nhập bằng tên đó để xử lý. Ca có lịch sử chỉ số, các lần khám, triệu chứng và ghi chú của mẹ.
3. Bấm **Chuyển bác sĩ**. Y tá không được đóng ca vượt ngưỡng; chỉ bác sĩ được đóng (D-98, D-99).
4. Bấm **Đăng xuất** → chọn **BS. Trần Thu Hà** → **Việc của tôi**: ca khẩn nằm trong khung đỏ, các ca khác ở **Cần bạn trả lời** → bấm **Trả lời mẹ** (ca khẩn giao thẳng cho bác sĩ thì bấm **Nhận ca** trước, hoặc **Chuyển bác sĩ khác**).
5. Viết hướng dẫn → **Gửi hướng dẫn**. Bên app của mẹ, lời nhắn tự hiện lên sau khoảng 2 giây dù mẹ đang ở màn nào (D-210, đề xuất); bấm **Xem hướng dẫn** rồi bấm **Mẹ đã hiểu** (D-181, đề xuất; nút này chỉ có khi ca chưa đóng). Trang ca của bác sĩ báo **Mẹ đã xem** khi mẹ mở; lúc đó bấm **Đóng ca**. Bác sĩ chưa trả lời thì chưa đóng được ca.
6. Quay lại app của mẹ: Trang chủ báo bác sĩ vừa gửi thông báo, và trạng thái ca chuyển thành "Đã xử lý".
7. Đăng nhập **Hoàng Thị Yến** → mục **Chỉ số** (D-113, đề xuất) hiển thị tỷ lệ ca được phản hồi trong 30 phút, các ca trễ, chatbot và mức sử dụng của mẹ.

### 3.5 Phân ca và lịch trực

- Ca mới tự giao cho một y tá đang trực: ưu tiên người đang theo dõi mẹ, rồi người ít việc nhất. Y tá không nhận kịp thì hệ thống chuyển ca cho người khác; bác sĩ không trả lời kịp thì ca về điều dưỡng trưởng.
- **Báo cáo khẩn đi đâu**: có y tá đang trực thì báo cáo tới y tá trước, y tá bấm **Chuyển bác sĩ** thì ca mới sang bác sĩ. Không có y tá nào đang trực, hoặc y tá không xử lý kịp, thì ca khẩn chuyển thẳng cho bác sĩ trực. Bản demo cho Phạm Thị Lan vào ca sẵn khi khởi động (D-209, đề xuất).
- **Đăng nhập bác sĩ nào**: ca của Nguyễn Thị Mai và An Nhiên chuyển tới **BS. Trần Thu Hà**; ca của Nguyễn Thị Lan chuyển tới **BS. Nguyễn Văn A**. Demo chỉ có hai bác sĩ này (D-210, đề xuất).
- Y tá bắt đầu ca trực ngay khi mở trang đầu tiên trong giờ trực. **Tạm vắng** để không nhận ca mới; **Kết thúc ca** thì viết ghi chú bàn giao cho từng ca còn mở.
- **Lịch trực** cho mọi nhân viên xem ai làm ca nào trong tuần và ai đang trực, tạm vắng hay chưa vào ca hôm nay. Bấm vào một ca để xem chi tiết; lọc theo ca đêm, ca ngày; xem tuần trước, tuần sau.
- **Giao ca** (điều dưỡng trưởng) để giao hoặc giao lại ca: các ca quá hạn được xếp theo nhóm, bấm **Giao người khác** để chọn y tá. Các mốc thời gian là bản nháp của nhóm, chờ bệnh viện xác nhận.

### 3.6 Bác sĩ xem lại chỉ dẫn sau mỗi lần khám

1. Đăng nhập **BS. Trần Thu Hà** → **Việc của tôi** → **Các mẹ sau khám** ở cuối trang → chọn một mẹ.
2. Với mỗi chỉ số đang dặn theo dõi, chọn **Tiếp tục**, **Sửa** hoặc **Ngừng**, hoặc thêm chỉ số mới → **Lưu chỉ dẫn**.
3. Mẹ nhận một thông báo nếu có thay đổi. Bác sĩ chưa xem lại thì chỉ dẫn cũ vẫn giữ nguyên.

Cùng trang này có thẻ **Tóm tắt các lần khám** (D-220, đề xuất): chỉ số đầu và mới nhất, chỉ số ngoài ngưỡng, lời bác sĩ đã ghi, kèm tuần của từng lần khám. App tự tổng hợp từ hồ sơ, không dùng AI. Thẻ này cũng có trong trang ca của bác sĩ, tab **Thai kỳ**.

### 3.7 Y tá tóm tắt cuộc gọi với mẹ (D-219, đề xuất)

0. Mẹ phải tự bật **Hồ sơ → Cho phép AI tóm tắt cuộc gọi của mẹ với y tá**. Bản demo bật sẵn cho **Nguyễn Thị Mai**; các mẹ khác đang tắt.
1. Đăng nhập **Phạm Thị Lan** → **Cuộc gọi** → chọn mẹ. Mẹ chưa bật thì chỉ có nút **Tự viết ghi chú, không dùng AI**.
2. Tải tệp ghi âm lên hoặc dán lời thoại. Khi demo, bấm **Dùng cuộc gọi mẫu**. Máy chép lời có thể sai, nhất là số đo: xem các dòng có **[?]** và khung **Cụm từ không rõ nghĩa**, rồi hỏi lại mẹ.
3. Đánh dấu ô xác nhận mẹ đã đồng ý trong cuộc gọi này → **Tóm tắt cuộc gọi này**.
4. Đọc lại bản nháp, sửa chỗ sai. Dòng ghi "Không thấy trong lời thoại, cần kiểm tra" là dòng AI viết mà app không tìm thấy trong cuộc gọi.
5. Bấm **Đã đọc lại, lưu vào hồ sơ**. Ghi chú hiện ở trang ca và trang **Các mẹ sau khám**, sau đó không sửa được nữa.

Cần có `GROQ_API_KEY` để nghe tệp ghi âm. Không có khóa AI thì y tá dán lời thoại và tự viết ghi chú.

## 4. Địa chỉ kỹ thuật

| Địa chỉ | Dùng để | Cần mật khẩu nhóm trên bản host |
|---|---|---|
| `/livez` | Server còn chạy | Không |
| `/readyz` | Server và cơ sở dữ liệu sẵn sàng; Render dùng làm health check | Không |
| `/metrics` | Số liệu cho hệ thống giám sát (Prometheus) | Có |

Chi tiết: `docs/build/measurement-plan.md`. Cách deploy: `docs/build/adr-hosting.md` và `docs/build/mother-app-v1.md`.

## 5. Lưu ý

- Không tải ghi âm cuộc gọi thật lên: tệp được gửi nguyên vẹn tới Groq, và bệnh viện chưa duyệt việc này (spec-CLI §10 Q44).
- Không nhập dữ liệu thật của bệnh nhân hay nhân viên vào bản host: ai có đường link đều mở được app của mẹ và web nhân viên y tế.
- Nút gọi hotline mở đúng số Trực sản 24/24 của bệnh viện (0936 245 499, D-216) và nút 115 là số cấp cứu thật: khi demo, không bấm gọi.
- Không ghi mật khẩu, API key hay token vào bất kỳ file nào trong repo, kể cả file này (AGENTS.md quy tắc 3).
- Danh sách tài khoản ở trên lấy từ `data/seed/` và `app/mb360/persona.py`. Khi các file này đổi, cập nhật lại mục 2.
