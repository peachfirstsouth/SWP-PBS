# SQL Phantom Barber

| File | Việc |
|---|---|
| `00_drop_all.sql` | Xóa sạch mọi bảng + khóa ngoại (chỉ DEV, mất dữ liệu) |
| `01_schema_v4_3.sql` | Schema đầy đủ 32 bảng (đã gộp migration 06–12, 14) |
| `02_seed_reference_v4_3.sql` | 21 chính sách, 8 lý do hủy, 2 ca, 6 danh mục — idempotent, dùng được cho Production |
| `03_seed_sample_data.sql` | Dữ liệu mẫu DEV (~10.000 trường). **Sinh tự động, không sửa tay** |
| `run_init.ps1` | Chạy lần lượt các file trên bằng `sqlcmd` |
| `tools/gen_sample_data.py` | Bộ sinh `03_seed_sample_data.sql` (chỉ cần Python, không cần thư viện ngoài) |
| `06`–`14_*.sql` | Migration nâng cấp DB **cũ** (idempotent). DB dựng mới từ `01` không cần chạy |
| `_backup_before_v5/` | Bản sao các file seed cũ trước khi viết lại |

## Dựng lại DB
```powershell
cd pbs-be\sql
.\run_init.ps1 -Reset                       # xóa sạch PhantomBarberDb trên .\P1MAN rồi dựng lại + dữ liệu mẫu
.\run_init.ps1 -Database PhantomBarberDb_Test -Reset -NoSample   # chỉ schema + tham chiếu
```
Sau khi nạp: **khởi động lại backend** (cache chính sách) và đăng nhập lại.

## Dữ liệu mẫu (mật khẩu mọi tài khoản: `Admin@123`)
| Vai trò | SĐT đăng nhập |
|---|---|
| Admin | `0900000001` |
| Branch Manager | `0900000011` (Quận 1), `0900000012` (Thảo Điền), `0900000013` (Bình Thạnh) |
| Staff (2/chi nhánh) | `0900000021` … `0900000026` |
| Barber (5/chi nhánh) | `0900000101` … `0900000115` — `101`, `106`, `111` là MASTER |
| Khách có tài khoản | `0900001001` … `0900001020` — `0900001007` đang bị khóa đặt lịch online |

Quy mô: 3 chi nhánh · 45 người dùng · 10 dịch vụ · 23 sản phẩm · 35 khách (20 có tài khoản + 15 vãng lai) · ~65 lịch hẹn đủ 7 trạng thái và 4 nguồn · ~27 đơn POS/Lounge · ~57 thanh toán (Cash/PayOS) · 2 tuần ca đã công bố có điểm danh + 1 tuần đang mở đăng ký · nghỉ phép, đổi ca, vi phạm, blog, thông báo, ngày đóng cửa.

Hôm nay (mặc định 15/12/2026, 14:30) có sẵn: lịch đang cắt, lịch đã check-in, lịch chờ duyệt trùng giờ ở Thảo Điền, cảnh báo kho thấp, bàn giao ca ở Quận 1/Thảo Điền.

Dữ liệu được sinh quanh một ngày cố định. Làm mới theo ngày khác:
```powershell
python tools\gen_sample_data.py --today 2027-01-20 --now 14:30 [--bookings 54]
```
