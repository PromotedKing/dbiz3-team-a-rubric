# Quickstart: APT — appointments read from the TCI host

```bash
uv sync
uv run python -m pytest tests/integration/test_tci_booking.py tests/integration/test_appointment_demo.py
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

Use `mb360.server` (not `mb360.main`): only the served app creates the simulated TCI host.

1. Open http://127.0.0.1:8000/tci/accounts and open **Nguyễn Thị Lan**: Home shows an appointment tomorrow.
2. Open **Nguyễn Thị An Nhiên** and finish the first-time steps: Home shows "Chưa có lịch khám sắp tới" with the booking link.
3. **Đặt lịch khám** → choose a day, a time on the half hour and a reason → confirm → **Về Mẹ & Bé 360**: the new visit is on Home and in **Lịch khám**.
4. **Lịch khám › Lịch sử đặt** of Nguyễn Thị Lan: a finished visit opens its day with **Xem kết quả**.
