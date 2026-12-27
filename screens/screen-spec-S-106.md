# S-106 — Lịch khám

**Proposed D-88** · APT FR-011–014 · GET /m/{user_id}/appointments

![S-106](img/S-106.png)

From left to right: current appointments, booking history, detail (screenshots of the built app with sample data, 27/12/2026; Chi to review).

| Element | Behavior |
|---|---|
| Back | S-008. No root tab bar. |
| Lịch hiện tại / Lịch sử đặt | Two tabs side by side. The signed-in mother's host records; each row shows time, doctor (or reason) and status and opens its detail. Current same-day rows show Hôm nay. |
| Empty current / history | Mẹ chưa có lịch hẹn nào / Mẹ chưa có lần khám nào. Current offers a TCI booking handoff. |
| Đặt lịch khám (fixed at the bottom) | TCI booking. The server binds the return path to the verified mother and session. |
| Detail › Xem kết quả khám | Timeline day for a completed appointment linked to the same mother's visit on that date. |
| Past without visit | History shows Đã qua giờ hẹn, chưa ghi nhận lần khám. |

S-106 is read-only. Entry points are S-008 and S-009. Other mothers' lists are denied. Booking and cancellation stay in TCI.

**Exception pending team review:** Đổi hoặc hủy trong app TCI ↗, on the detail of an upcoming appointment, opens that appointment in TCI for cancellation or rebooking.

Booking and cancellation notices open the corresponding host card under proposed FR-015.


## Proposed D-177 — consistent empty states

Current empty text is “Chưa có lịch khám sắp tới”. History empty text is “Mẹ chưa có lần khám nào. Lịch và lịch sử khám sẽ hiện ở đây.”. The existing top booking link uses the same full-width green outline component and accessible label as Home. Empty bodies do not repeat the booking button.


## Proposed D-189 — detail and one card (23/12/2026)

GET /m/{user_id}/appointments/{appointment_id} · APT FR-017

| Element | Behavior |
|---|---|
| Card | Date · time, weekday, status; days left for today and tomorrow. Mint: upcoming; mint to peach: one day left; white: history. |
| Rows | Bác sĩ, Chuyên khoa, Nơi khám, Lý do khám; Phí dự kiến and Nhắc lịch only when the host has them. |
| Bottom button | Upcoming: Đổi hoặc hủy trong app TCI ↗. Completed with a linked visit: Xem kết quả khám. Otherwise none. |

A visit the doctor asked for and not booked yet is the peach card on top of Lịch hiện tại, with “Đặt lịch khám này”. Text sizes: 17 px and 14 px. The booking link is one button at the bottom of both tabs (this replaces the link at the top).

## Proposed D-194 — visit details (23/12/2026)

- Top card: calendar tile (month, day), time, weekday and date, status. Then one row per fact: icon, small label above, value in bold.
