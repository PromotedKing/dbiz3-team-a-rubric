# Pilot satisfaction survey — mothers and clinical staff

D-113 (proposed), measurement plan §4 and §7 R14. Two short anonymous questionnaires for the end of the pilot, written in the style of the Ministry of Health's patient and health-worker satisfaction surveys (QĐ 3652/QĐ-BYT, 03/12/2024: five-level scale, an overall "how well did it meet your expectations" percentage, and whether the person would use it again), so Thu Cuc can put the results beside its own quality report. Whether to follow the Ministry's form exactly is open (Q-M6, Client).

**How it is run**
- On paper or in a form tool chosen by the hospital, **outside the app**. The app stores no answers: an in-app survey would need a new entity, so it goes through the spec and the data model first. It is not built.
- Anonymous. There is no name, phone, record number or health detail, and the free-text boxes say so.
- At the end of the pilot, every mother who used the app at least once and every nurse and doctor who handled a case. At least 5 per group; report "too few answers" below that.
- Only the totals go into the repository (`docs/build/build-log.md`). Never commit the filled forms or the raw CSV (AGENTS.md rule 3).
- Scores are computed with `uv run tools/survey_score.py answers.csv`. The CSV columns are the item codes below.

**Scale for every rated item** (as in the Ministry's surveys): 1 = Rất không hài lòng / rất không đồng ý · 2 = Không hài lòng · 3 = Bình thường · 4 = Hài lòng · 5 = Rất hài lòng / rất đồng ý · 0 = Không sử dụng / không biết (left out of the item's score).

## 1. Phiếu khảo sát dành cho mẹ (M)

> Phiếu này không hỏi tên, số điện thoại hay thông tin sức khỏe của mẹ. Mẹ vui lòng không ghi các thông tin đó vào ô trả lời.

**Thông tin chung** (chọn một)

| Mã | Câu hỏi | Lựa chọn |
|---|---|---|
| M0a | Tuổi thai hiện tại | Dưới 13 tuần / 13–27 tuần / Từ 28 tuần / Đã sinh |
| M0b | Đây có phải lần mang thai đầu tiên? | Có / Không |
| M0c | Mẹ đã dùng Mẹ & Bé 360 bao lâu? | Dưới 2 tuần / 2–8 tuần / Trên 8 tuần |

**Mức độ hài lòng** (1–5, 0 nếu chưa dùng)

| Mã | Nội dung | Liên quan |
|---|---|---|
| M1 | Mở Mẹ & Bé 360 từ ứng dụng Thu Cúc dễ dàng, không phải đăng nhập lại | ACC SC-002 |
| M2 | Dễ xem kết quả lần khám gần nhất | HLT SC-001 |
| M3 | Mẹ biết rõ những chỉ số bác sĩ dặn theo dõi | HLT SC-002 |
| M4 | Gửi báo cáo chỉ số hoặc triệu chứng dễ dàng | ALR |
| M5 | Mẹ biết báo cáo của mình đang được xử lý đến đâu | ALR SC-002 |
| M6 | Nhân viên y tế phản hồi báo cáo kịp thời | ALR SC-001 |
| M7 | Hướng dẫn của nhân viên y tế rõ ràng, mẹ làm theo được | CLI SC-003 |
| M8 | Chatbot trả lời câu hỏi chung về thai kỳ có ích | BOT SC-001 |
| M9 | Khi hỏi về sức khỏe của mình, mẹ được chuyển đến y tá | BOT SC-002 |
| M10 | Dòng thời gian và nhật ký thai kỳ hữu ích | TML SC-001, SC-002 |
| M11 | Nhờ ứng dụng, mẹ thấy an tâm hơn trong thai kỳ | overall |

**Đánh giá chung**

| Mã | Câu hỏi | Lựa chọn |
|---|---|---|
| M12 | Ứng dụng đáp ứng bao nhiêu phần trăm mong đợi của mẹ? | 0–100 % |
| M13 | Mẹ có tiếp tục dùng ứng dụng trong thai kỳ này? | Chắc chắn không (1) / Không (2) / Chưa chắc (3) / Có (4) / Chắc chắn có (5) |
| M14 | Mẹ có giới thiệu ứng dụng cho người thân, bạn bè đang mang thai? | Như M13 (1–5) |
| M15 | Điều mẹ thích nhất | ghi ngắn |
| M16 | Điều mẹ muốn cải thiện nhất | ghi ngắn |

## 2. Phiếu khảo sát dành cho y tá, bác sĩ (S)

> Phiếu không hỏi tên. Vui lòng không ghi tên hay thông tin của sản phụ vào ô trả lời.

| Mã | Câu hỏi | Lựa chọn |
|---|---|---|
| S0a | Vai trò | Y tá / Bác sĩ |
| S0b | Số ca anh/chị đã xử lý trên web nhân viên y tế | 1–5 / 6–20 / Trên 20 |

**Mức độ đồng ý** (1–5, 0 nếu không dùng)

| Mã | Nội dung | Liên quan |
|---|---|---|
| S1 | Tôi biết ngay ca nào cần xử lý trước | CLI SC-001 |
| S2 | Mở một ca, tôi có đủ thông tin (lịch sử chỉ số, lần khám, triệu chứng, ghi chú của mẹ) để quyết định | CLI SC-002 |
| S3 | Gửi phản hồi và hướng dẫn cho mẹ nhanh, dễ | CLI SC-003 |
| S4 | Ca đến từ chatbot kèm đoạn hội thoại giúp tôi hiểu mẹ cần gì | BOT, D-78 |
| S5 | Các ca vượt ngưỡng thường đúng là cần xem sớm | ALR, §7 R5 |
| S6 | Số ca mỗi ngày phù hợp với khối lượng công việc của tôi | §7 R5 |
| S7 | Chuyển ca cho bác sĩ và nhận lại quyết định thuận tiện | CLI |
| S8 | Trang Chỉ số giúp tôi thấy đội xử lý ca kịp thời không | D-113 |
| S9 | Nhìn chung, web nhân viên y tế giúp tôi theo dõi sản phụ từ xa tốt hơn | overall |

**Đánh giá chung**

| Mã | Câu hỏi | Lựa chọn |
|---|---|---|
| S10 | Hệ thống đáp ứng bao nhiêu phần trăm mong đợi của anh/chị? | 0–100 % |
| S11 | Anh/chị có muốn tiếp tục dùng sau thí điểm? | 1–5 như M13 |
| S12 | Một ca thường mất bao nhiêu phút từ lúc mở đến lúc gửi phản hồi? | số phút |
| S13 | Điều cần cải thiện nhất | ghi ngắn |

## 3. Scores

Computed by `tools/survey_score.py` for each group:

| Score | Formula | Target (*proposed*) |
|---|---|---|
| Satisfaction per item | share of answers 4 or 5 among answers 1–5 (0 left out); also the mean | ≥ 80% per item; an item below 60% is a finding to act on |
| Overall satisfaction | the same share over all rated items (M1–M11 or S1–S9) | ≥ 80% |
| Met expectations | mean of M12 / S10 | ≥ 80% |
| Would continue / recommend | share of 4 or 5 in M13, M14 / S11 | ≥ 80% |
| Minutes per case (staff) | median of S12 | watch; compare with the first-response time on **Chỉ số** |
| Answers | count per group; below 5 the scores are not shown | — |

Read the scores together with the measures on **Chỉ số**. For example, if M6 is low but most cases are answered within 30 minutes, the reply is arriving but the mother may not see it. Check the notification and the status screen.
