# Guidance templates for the mother: detailed drafts for SME review

Answers review item 21 of the 17/12/2026 review (06:31): the guidance a nurse or doctor sends to the mother is too thin.
Status: **draft, D-120 proposed, not in the app** (open question: spec-ALR §10 Q24). Owner: Sang (BOT/ALR side). SME reviewer: a Thu Cuc obstetrician
or midwife. Seed owner: Hải Anh.

> **24/12/2026:** the app now carries template texts (D-197, proposed; `data/seed/generate_seed.py`). The drafts below are kept as history.

## Why the app showed short templates

- `data/seed/09_GUIDANCE_TEMPLATE.csv` holds the title as the content ("Blood pressure guidance"). This is on purpose: under D-24 (decided) the hospital supplies the clinical text, and the seed generator says so (`data/seed/generate_seed.py`, GUIDANCE_TEMPLATE).
- Writing clinical instructions into the seed without a clinician would break that decision. So this page gives the SME a structured draft to correct, instead of changing the seed.

## How a template is built

Every template has the same four parts, so that the mother knows what to do, how, and when not to wait:

1. **Why you get this**: one line in plain words, no diagnosis.
2. **What to do now**: two or three concrete steps.
3. **Go to the hospital at once / call the hotline if**: the warning signs that apply.
4. **Who follows up**: the nurse or doctor, and how the mother reports back in the app.

Wording rules:
- address the mother as "mẹ";
- at most about 1000 characters (the column limit in `generate_seed.py`);
- no dose and no new medicine;
- the word "Cảnh báo" only on S-028 (ALR BR-010);
- thresholds are never written as numbers, because they come from THRESHOLD_RULE.

`[SME: …]` marks a value or a step that a clinician must give. Text with a source is taken from the pages named at the
end. The rest is team wording to be checked.

## Drafts (Vietnamese, as the mother would read them)

### Default above-threshold guidance (the hospital default, shown on S-028 when the doctor wrote none; BR-013)

> **Vì sao mẹ nhận hướng dẫn này:** chỉ số mẹ vừa báo cao hơn mức bác sĩ đặt cho mẹ. Y tá đã nhận báo cáo và sẽ xem trong [SME: thời gian phản hồi cam kết].
> **Mẹ làm ngay:** ngồi nghỉ yên [SME: số phút], đo lại theo đúng cách bác sĩ đã dặn, rồi báo lại kết quả trong app (Báo cáo chỉ số).
> **Mẹ đến viện ngay hoặc gọi [hotline] nếu có:** đau đầu dữ dội; nhìn mờ; phù mặt, tay hoặc chân xuất hiện đột ngột; ra máu; ra nước ối; bé máy ít hơn hoặc khác thường ngày.¹ ²
> **Theo dõi:** y tá sẽ trả lời mẹ trong mục Từ bác sĩ. Mẹ không tự dùng thuốc khi chưa hỏi bác sĩ.

### Blood pressure guidance

> **Vì sao:** bác sĩ muốn theo dõi huyết áp của mẹ sát hơn trong thời gian này.
> **Cách đo:** [SME: tư thế, thời gian nghỉ trước khi đo, tay đo, số lần đo mỗi lần, giờ đo trong ngày — bản demo hiện dùng "đo sáng 07:00 và tối 20:00, ngồi nghỉ 5 phút trước khi đo", chưa được duyệt].
> **Mẹ báo ngay trong app** mỗi lần đo theo lịch bác sĩ dặn.
> **Mẹ đến viện ngay nếu** có đau đầu dữ dội, nhìn mờ, phù mặt hoặc tay đột ngột.¹ [SME: các dấu hiệu khác cần thêm]
> **Theo dõi:** [SME: ai gọi lại mẹ, sau bao lâu].

### Blood glucose guidance

> **Vì sao:** bác sĩ muốn theo dõi đường huyết của mẹ.
> **Cách đo:** [SME: lúc đói / sau ăn bao lâu, số ngày mỗi tuần, cách ghi bữa ăn].
> **Ăn uống:** chia bữa đều, nhiều rau, hạn chế đồ ngọt và nước ngọt.³ [SME: hướng dẫn dinh dưỡng của bệnh viện cho mẹ có đường huyết cao].
> **Mẹ liên hệ ngay nếu** [SME: dấu hiệu cần đến viện khi đường huyết bất thường].

### Urine protein guidance

> **Vì sao:** bác sĩ muốn kiểm tra đạm trong nước tiểu của mẹ.
> **Cách thử:** [SME: thời điểm lấy mẫu, cách dùng que thử, cách đọc kết quả].
> **Mẹ đến viện ngay nếu** có đau đầu dữ dội, nhìn mờ, phù mặt hoặc tay đột ngột.¹

### Rest and measure again

> Mẹ ngồi nghỉ yên [SME: số phút] ở nơi yên tĩnh, không nói chuyện khi đo, rồi đo lại và báo kết quả trong app. Nếu lần đo lại vẫn cao hơn mức bác sĩ đặt, hoặc mẹ có đau đầu dữ dội, nhìn mờ, phù đột ngột, mẹ gọi [hotline] hoặc đến viện ngay.¹

### Follow-up visit

> Bác sĩ muốn mẹ đến khám lại để kiểm tra kỹ hơn. Mẹ đặt lịch trong mục Lịch khám (app TCI) [SME: trong vòng bao nhiêu ngày], mang theo sổ khám thai và kết quả xét nghiệm gần nhất. Nếu trước ngày khám mẹ thấy ra máu, ra nước ối, đau bụng dữ dội hoặc bé máy ít đi, mẹ đến viện ngay, không chờ đến lịch hẹn.² ⁴

### Contact the hospital

> Bác sĩ cần trao đổi trực tiếp với mẹ. Mẹ vui lòng gọi [hotline] [SME: trong khung giờ nào, hỏi gặp ai] hôm nay. Nếu mẹ có dấu hiệu bất thường như ra máu, đau bụng dữ dội, ra nước ối hoặc bé máy ít đi, mẹ đến viện ngay.² ⁴

## Sources (read 17/12/2026)

1. NHS, *Swollen ankles, feet and fingers in pregnancy*: sudden swelling with a severe headache or vision problems needs urgent care (possible pre-eclampsia). https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/swollen-ankles-feet-and-fingers/
2. NHS, *Your baby's movements*: call at once if the baby moves less or differently. https://www.nhs.uk/pregnancy/keeping-well/your-babys-movements/
3. NHS, *Have a healthy diet in pregnancy*. https://www.nhs.uk/pregnancy/keeping-well/have-a-healthy-diet/
4. NHS, *Signs that labour has begun*: waters breaking and bleeding need the hospital. https://www.nhs.uk/pregnancy/labour-and-birth/signs-of-labour/signs-that-labour-has-begun/

## After the SME review (not done in this change)

The approved texts replace the title-only content through the usual chain (AGENTS.md rule 4):
- spec-ALR §6 (Guidance Template);
- `data/04-data-model.md`;
- `data/seed/generate_seed.py` (Hải Anh);
- the seed command;
- the screens that show a template: S-026, S-028, S-064.

The hotline placeholder (BOT §10 Q8) must be filled first.
