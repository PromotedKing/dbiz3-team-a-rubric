# Đề xuất thiết kế lại UI/UX web lâm sàng và app của mẹ (D-144, Proposed)

Viết ngày 19/12/2026 (Sang, với Claude Code), theo code nhánh `sang/lecturer-review` tại `707a271`. Đây là **đề xuất**, chưa phải quyết định. Mọi chỗ đổi luồng phải được chủ spec duyệt và sửa spec trước, rồi mới làm code. Mọi quy tắc đang Proposed (D-125, D-130 – D-142) vẫn giữ nguyên trạng thái đó, và mọi giá trị RESPONSE_RULE vẫn Pending SME.

- **Bản vẽ Figma**: https://www.figma.com/design/EalxR0bCBXI5dCMLYnTkZX. Có 13 khung: bìa, bộ thiết kế, luồng, 4 màn web 1440×900 và 6 màn app 390×844.
- **Nguồn của bản vẽ**: `docs/design/ux-redesign-d144.html`. Mở bằng trình duyệt để xem; mỗi phần tử `.frame` thành một khung khi nhập vào Figma.
- **Dữ liệu trong màn**: chỉ là dữ liệu mẫu, không phải người thật. Nội dung y khoa (kích thước bé, câu trả lời chatbot, mẫu hướng dẫn) chỉ để minh hoạ và chưa được bệnh viện duyệt.

## 1. Nguyên tắc

1. **Một nơi để phân loại.** Y tá làm việc trên một "Hàng đợi" xếp theo mức rủi ro. Bấm một ca thì ca mở ở khung bên, còn danh sách vẫn ở đó (R1, R2 trong `cli-flow-ui-handover.md` §3).
2. **Mỗi màn một việc chính.** Nút chính đổi theo trạng thái ca và luôn nằm ở đầu khung. Mỗi màn có tối đa 2 hành động chính; việc phụ dùng nút viền (R6, VA).
3. **Nhãn có nghĩa cố định, theo D-141.**
   - Mức: nhãn nền đặc.
   - Trạng thái: nhãn nền trắng có chấm màu.
   - Kết quả: ô vuông nền nhạt.
   - Hạn: chữ đỏ có đồng hồ.
4. **Mẹ thấy ngay việc cần làm.** Trang chủ có một thẻ "Bây giờ" theo 3 mức khẩn của D-137, và 4 nút nhanh.
5. **Gửi xong, mẹ biết chuyện gì xảy ra tiếp.** Mỗi báo cáo có thanh tiến trình: Đã gửi → Y tá đã xem → Có phản hồi.
6. **An toàn trước.**
   - Trang nhân viên không dùng chữ "Cảnh báo".
   - Ngưỡng chỉ lấy từ THRESHOLD_RULE.
   - Không hứa thời gian phản hồi khi RESPONSE_RULE còn Pending (D-134).
   - Chatbot không chẩn đoán và luôn có đường tới y tá và 115 (BOT BR-001, BR-002).

## 2. Bộ thiết kế (khung 1)

- **Màu chính**: giữ xanh Thu Cúc ở mức đạt WCAG AA (#00803F; QA BUG-24).
- **Màu mức**: Khẩn #B3261E, Cao #E8891C (chữ tối), Thường #DDE3E0.
- **Chấm trạng thái**: Chưa xem #C2410C, Đã xem #2563EB, Đã chuyển bác sĩ #7C3AED, Đã xử lý #15803D.
- **Chữ**: thang 30 / 20 / 14 – 17 / 13 / 12. Trên app của mẹ, chữ thân tối thiểu 15 px (D-128).
- **Khoảng cách**: lưới 4 px. Vùng chạm trên app tối thiểu 44 px.

Mọi chữ mới phải có dòng Anh – Việt trong `docs/ui-label-reference.md` trước khi đưa vào code.

## 3. Thay đổi đề xuất

| # | Thay đổi | Khung | Đổi luồng? | Ảnh hưởng | Người duyệt |
|---|---|---|---|---|---|
| 1 | Gộp "Bảng xử lý" và "Danh sách ca" thành một **Hàng đợi**, xem được dạng danh sách hoặc dạng cột. Có dải tóm tắt (Khẩn / Cao / Thường / Quá hạn) và 4 tab phạm vi (của tôi và chưa ai nhận / chỉ của tôi / chưa ai nhận / toàn khoa). | W1 | Có (màn) | S-061, S-061D, S-064, S-064D; quy tắc không đổi | Ánh, Chi; Trung |
| 2 | **Mở ca ở khung bên** khi màn rộng từ 1280 px; dưới 1280 px vẫn mở trang riêng như hiện nay. Đầu khung có băng thông tin người mẹ, một thanh hành động theo trạng thái, giá trị so với ngưỡng kèm 7 lần đo gần nhất, ô soạn hướng dẫn có các mẫu chọn nhanh và diễn biến ca. | W1 | Có (màn) | S-062 / trang ca | Ánh, Chi; Trung |
| 3 | Khi y tá **gửi hướng dẫn trên ca "Chưa xem"**, ca tự ghi "Đã xem", giống như chuyển hoặc đóng (D-43). | W1 | Có (quy tắc) | spec-CLI BR-008, lịch sử trạng thái | Trung |
| 4 | **Bác sĩ vào thẳng "Ca chuyển đến tôi"** thay cho Tổng quan. Lý do y tá chuyển hiện ở đầu ca. Hai việc chính: Gửi chỉ dẫn cho mẹ, Hẹn mẹ khám sớm. | W2 | Có (điều hướng) | S-059, S-061D | Ánh, Chi; Trung |
| 5 | **Phân công ca có gợi ý người nhận**: y tá của mẹ trước (BR-022), sau đó người ít ca nhất. Điều dưỡng trưởng vẫn là người chọn (BR-015). Có thêm thanh tải của từng y tá (FR-036). | W3 | Có (gợi ý) | BR-015, BR-017, BR-022 | Trung |
| 6 | **Bàn giao ca trực**, 15 phút cuối ca, gồm 3 nhóm: Chờ xem, Đang dở, Đã xử lý trong ca. Mỗi ca để lại một dòng ghi chú cho người ca sau (R8). | W4 | Có (màn mới) | FR mới trong spec-CLI; chưa có mã màn; câu chữ và mốc 15 phút chờ SME | Trung; Ánh, Chi; SME điều dưỡng |
| 7 | **Trang chủ của mẹ**: một thẻ "Bây giờ" theo thứ tự 115 › báo cáo đang mở › lịch khám › tuần thai, cùng 4 nút nhanh (Báo cáo, Hỏi chatbot, Nhật ký, Lịch khám). Báo cáo đang mở được ghim tới khi có phản hồi. | M1, M2 | Có (màn) | S-008; phần mẹ của Hải Anh (D-135 – D-140) | Hải Anh; Tâm |
| 8 | **Báo cáo trên một màn**: chuyển giữa Chỉ số và Triệu chứng bằng nút chọn; ô nhập số lớn; ngay khi nhập đã báo nếu ngoài ngưỡng (theo THRESHOLD_RULE); có hỏi triệu chứng kèm theo. | M3 | Có (màn) | S-023, S-024, S-025A; spec-ALR | Tâm; Ánh (HLT) |
| 9 | **Màn "Báo cáo của tôi"** cho biết chuyện gì xảy ra tiếp, kèm khối 115 khi tình trạng nặng hơn. Không hứa thời gian phản hồi. | M4 | Không (S-026 đã có) | S-026 | Tâm |
| 10 | Tab **Thai kỳ** và **Chatbot** chỉ làm lại giao diện: dải chọn tuần, việc nên làm trong tuần, nhật ký; câu hỏi gợi ý; khối "chuyển y tá / 115" khi gặp từ khoá nguy hiểm. | M5, M6 | Không | spec-TML, spec-BOT (không đổi quy tắc) | Tâm; Sang |

Giữ nguyên: 5 tab của app (D-80), chuyển trang của D-142, các nhãn của D-141 và chữ "Phân công ca".

## 4. Câu hỏi mở, không tự quyết

1. Gửi hướng dẫn trên ca "Chưa xem" có tự ghi "Đã xem" không? (Trung, BR-008)
2. Có làm màn Bàn giao ca trực không? Mốc 15 phút và câu chữ cần SME điều dưỡng xác nhận.
3. Dùng "Y tá" hay "Điều dưỡng"? Cần hỏi Thu Cúc; quan sát này còn mở trong handover §3.
4. Gợi ý người nhận có cần thêm quy tắc mới, hay chỉ là cách hiển thị BR-022 và tải ca?
5. Trang chủ mẹ (thay đổi 7) chạm vào phần Hải Anh vừa làm (D-136, D-137, D-140): Hải Anh quyết có theo hay không.

## 5. Phần đã làm trên nhánh demo (19/12/2026)

Đã có trong code, không đổi quy tắc hay dữ liệu:
- Thay đổi 1 (một phần): nút chuyển Danh sách / Cột giữa danh sách ca và bảng xử lý; dải đếm ca đang mở theo mức và số ca quá hạn.
- Thay đổi 2: hàng đợi nằm bên cạnh trang ca khi màn rộng từ 1280 px; ca đang mở luôn có trong hàng đợi và được đánh dấu.
- Thay đổi 4: bác sĩ đăng nhập vào thẳng danh sách ca của mình.
- Thay đổi 5: gợi ý người nhận, phân công bằng một chạm.
- Tên và vai trò người đăng nhập hiện thành nhãn trên đầu trang.

Chưa làm, vì cần chủ spec duyệt trước: thay đổi 3, 6, 7, 8. Thay đổi 9 – 10 đã gần đúng với app hiện tại.

## 6. Cách làm tiếp

1. Chủ spec xem bản Figma và ghi ý kiến ngay trên khung.
2. Với mỗi thay đổi được duyệt: sửa spec và screen spec trước (đúng chuỗi trong AGENTS.md §3 quy tắc 4), rồi làm code theo từng thay đổi, mỗi thay đổi có test riêng.
3. Các thay đổi 9 và 10 không đổi luồng nên làm được trước, chỉ cần chủ màn duyệt.
4. Tài khoản Figma của nhóm ở gói Starter, ghế View, nên chỉ có vài lượt gọi MCP mỗi tháng. Sửa bản vẽ thì sửa trực tiếp trong Figma, hoặc sửa file HTML nguồn rồi nhập lại một lần.
