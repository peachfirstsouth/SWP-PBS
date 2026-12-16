# IMPLEMENTATION_PLAN.md — Kế hoạch Xây dựng Hallo Barber V4.2 (PBS)

> **Tech Stack:** React 19 + TypeScript + Vite (`pbs-fe`) | ASP.NET Core Web API (`pbs-be`) | Microsoft SQL Server (`AWS RDS`) | Triển khai trên `AWS EC2` + `Nginx` + `Cloudflare`.
> **Nguyên tắc chủ đạo:** Đơn giản — Dễ đọc — Dễ sửa lỗi (Modular Monolith 1 project Backend, không Clean Architecture rườm rà, không tự sinh API ngoài `docs/API_REGISTRY.md`).

---

## Tổng quan Lộ trình 8 Giai đoạn (Phases)

Mỗi Phase tạo ra một phần mềm chạy được và kiểm thử được ngay trước khi sang Phase tiếp theo:

| Phase | Tên giai đoạn | Đầu ra chính | Mã API thực hiện |
|---|---|---|---|
| **Phase 0** | Database Schema & Seed (MSSQL) | 28 bảng chuẩn BCNF, 6 Composite Indexes, 24 `PolicySettings` | *(SQL Scripts)* |
| **Phase 1** | Khung xương BE & FE + Xác thực | Khởi tạo `Pbs.Api` & `pbs-fe`, JWT, Cookie, OTP, gộp `CustomerId` theo SĐT, 3 Layouts | `AUTH-01..08`, `ADM-23..24` |
| **Phase 2** | Danh mục Chuỗi, Quản trị & Quét Mặt AI | Quản lý chi nhánh/dịch vụ/sản phẩm/nhân sự, `/shop`, `/styles` MediaPipe offline | `CAT-01..09`, `ADM-01..22`, `CNT-05` |
| **Phase 3** | Đặt lịch Online & Vai trò Khách hàng | Thuật toán lưới `20p` Pre-slotting, đặt nhóm `1–3` người, `Guest` Soft Lock vs `Customer` Hard Lock, đổi/hủy lịch & khóa vi phạm | `BOOK-01..10` |
| **Phase 4** | Điều phối Quầy (`Reception`) & Màn Thợ | Duyệt lịch chờ, hàng đợi `CHECKED_IN`, `Walk-in`, xử lý khách trễ, SignalR realtime, Cron 60s, `BarberNote` | `REC-01..16`, `HUB-01`, `ADM-25..27` |
| **Phase 5** | Thanh toán, Voucher giấy, POS & Kho | Thu tiền `Cash`/`PayOS` (Webhook idempotent), snapshot hoa hồng 10%, POS cache 15p, sổ cái kho & `StockIn` | `PAY-01..05`, `POS-01..04`, `INV-01..05` |
| **Phase 6** | Lịch Ca, Nghỉ phép, Blog & Thông báo | Đăng ký/công bố ca tuần, xin nghỉ + rút đơn + duyệt có check Capacity, Blog 2 bước | `HR-01..10`, `CNT-01..04`, `CNT-06..08` |
| **Phase 7** | Báo cáo 2 Cấp & Barber Leaderboard | Dashboard, 3 báo cáo chuẩn gốc thời gian, Leaderboard ẩn hoa hồng | `RPT-01..06` |
| **Phase 8** | Đóng gói & Deploy AWS EC2 + AWS RDS | Cấu hình RDS (`UTC+7`), EC2 `systemd` + Nginx, Cloudflare WAF/Turnstile & nghiệm thu UAT | *(DevOps & UAT)* |

---

## Chi tiết Từng Giai Đoạn

### Phase 0: Thiết kế & Khởi tạo Cơ sở dữ liệu (`pbs-be/sql/`)
**Mục tiêu:** Chốt cứng schema SQL Server trước khi viết C#, đảm bảo mọi ràng buộc dữ liệu nằm ngay ở tầng DB.
1. Tạo `pbs-be/sql/01_schema_v4_2.sql`:
   - Đúng **28 bảng** theo `docs/BUSINESS_SPEC_V4.2.md` (§9):
     - Tổ chức & Con người (6): `Branches`, `BranchClosures`, `Users`, `AuthTokens`, `Customers`, `Barbers`.
     - Danh mục & Năng lực (4): `Categories`, `Services` (`CHECK (DurationMinutes > 0 AND DurationMinutes % 20 = 0)`), `BarberServices`, `Products`.
     - Đặt lịch & Vi phạm (4): `CancelReasons`, `Bookings` (`BarberId NULL` kèm `CHECK` bắt buộc `NOT NULL` khi `IN_PROGRESS`/`COMPLETED`, `GroupCode`, `GuestAccessToken`, `BarberNote`, `Discount* CHECK`), `BookingServices`, `Violations`.
     - POS, Kho & Thanh toán (5): `BranchInventories` (`CHECK StockQuantity >= 0`), `InventoryTransactions`, `Orders`, `OrderItems`, `Payments` (`BranchId NOT NULL`, **CHECK Exclusive Arc** `BookingId` XOR `OrderId`).
     - Lịch ca & Nghỉ phép (6): `Shifts`, `WeeklyRosters`, `RosterRequirements`, `ShiftRegistrations`, `WorkSchedules`, `LeaveRequests`.
     - Nội dung & Cấu hình (3): `BlogPosts`, `Notifications`, `PolicySettings`.
   - Tạo đủ **6 Composite Indexes cốt lõi** + **3 Filtered Indexes** (§9.1).
2. Tạo `pbs-be/sql/02_seed_v4_2.sql`:
   - Seed đúng tên **24 khóa `PolicySettings`** (§10).
   - Seed danh mục `CancelReasons` (cả nhóm `HasViolation = 0` và `HasViolation = 1`).
   - Seed dữ liệu mẫu để test ngay: 2 chi nhánh, 2 ca làm/ngày (tách nghỉ trưa), dịch vụ chuẩn bội số 20p (`20p`, `40p`, `60p`, `80p`), sản phẩm, và 5 tài khoản mẫu (`ADMIN`, `BRANCH_MANAGER`, `STAFF`, `BARBER`, `CUSTOMER`).
- **Kiểm tra hoàn thành:** Chạy 2 file SQL trên SQL Server trắng 0 lỗi, kiểm tra đủ 28 bảng.

---

### Phase 1: Khung xương Backend (`pbs-be`) & Frontend (`pbs-fe`) + Auth
**Mục tiêu:** Dựng nền tảng gọn nhẹ để các phase sau chỉ việc thêm từng thư mục Feature.
1. **Backend (`pbs-be/Pbs.Api`):**
   - Khởi tạo project ASP.NET Core Web API (`dotnet new webapi`), cài `Microsoft.EntityFrameworkCore.SqlServer`, `Microsoft.AspNetCore.Authentication.JwtBearer`, `BCrypt.Net-Next`.
   - Cấu hình `AppDbContext` + 28 class Entity trong `Data/Entities/` khớp 1:1 với `01_schema_v4_2.sql`.
   - Viết 5 file nền tảng trong `Common/`:
     - `BusinessException.cs` & Global Exception Middleware (trả JSON `{ success, data, error }` thống nhất).
     - `CurrentUser.cs` (đọc `UserId`, `Role`, `BranchId` từ JWT + hàm `EnsureBranchAccess(int branchId)`).
     - `PolicyService.cs` (đọc 24 khóa `PolicySettings` có cache `IMemoryCache`).
     - `GuestCookieHelper.cs` (mã hóa/ký `pbs_guest_token` bằng ASP.NET Core Data Protection).
   - Thực hiện `Features/Auth` (`AUTH-01..08`): đăng ký có OTP + **logic gộp `Customers (UserId = NULL -> NewUserId)` theo SĐT**, đăng nhập JWT + Refresh Token, xem/sửa hồ sơ.
   - Thực hiện `ADM-23..24` (xem & cập nhật `PolicySettings`).
2. **Frontend (`pbs-fe`):**
   - Khởi tạo Vite + React + TypeScript, cài `@tanstack/react-query`, `react-router-dom`, `axios`, `@microsoft/signalr`, `lucide-react` (dùng CSS Modules thuần theo `docs/FRONTEND_STANDARDS.md`, không cài Tailwind/shadcn/animation).
   - Tạo `src/api/client.ts` (`baseURL: '/api/v1'`, `withCredentials: true`, interceptor tự refresh JWT khi 401).
   - Tạo `src/api/auth.api.ts` khớp `AUTH-01..08`.
   - Dựng 3 khung giao diện: `PublicLayout` (khách vãng lai & khách hàng), `AccountLayout` (`/account/*`), `ConsoleLayout` (menu động theo đúng quyền `BARBER` / `STAFF` / `BRANCH_MANAGER` / `ADMIN`).
- **Kiểm tra hoàn thành:** Đăng nhập được cả 5 vai trò mẫu, tự phân luồng đúng menu, gộp đúng `CustomerId` khi đăng ký trùng SĐT khách cũ.

---

### Phase 2: Danh mục Chuỗi, Quản trị Admin & Quét Mặt AI (`/styles`)
**Mục tiêu:** Có đầy đủ dữ liệu chi nhánh, dịch vụ, thợ, sản phẩm để phục vụ luồng đặt lịch và POS.
1. **Backend:**
   - `Features/Admin`: `ADM-01..22` (CRUD chi nhánh có chặn đóng khi còn lịch mở; lịch nghỉ lễ `BranchClosures`; danh mục; dịch vụ kiểm tra `DurationMinutes % 20 == 0`; sản phẩm kèm `CostPrice`; ca làm; nhân sự `Team` kèm `Barbers.TierLevel` & `BarberServices` và chặn `Admin` tự hạ quyền mình).
   - `Features/PublicCatalog`: `CAT-01..09` (API công khai cho chi nhánh, dịch vụ, thợ theo chi nhánh, `/shop` sản phẩm & tồn từng chi nhánh, blog, lý do hủy).
   - `CNT-05`: Upload ảnh tĩnh vào thư mục `/uploads`.
2. **Frontend:**
   - Các trang công khai: Trang chủ, Chi nhánh, Dịch vụ, Bảng giá, `/shop` (chỉ trưng bày + lọc tồn theo chi nhánh, không giỏ hàng).
   - Trang **`/styles` — Gợi ý kiểu tóc bằng Quét mặt AI Offline:**
     - Đặt model `.task` + `.wasm` của `@mediapipe/tasks-vision` vào `public/mediapipe/`.
     - Luồng: Hộp thoại đồng ý (Consent) -> Chụp/tải ảnh xử lý 100% trên trình duyệt (Network 0 gửi ảnh) -> Tính tỉ lệ ra 5 dáng mặt + nút *"Đổi nếu sai"* + **Phương án B (3 câu hỏi nhanh)** -> Gợi ý tối đa 3 kiểu -> Bấm *"Đặt kiểu này"* chuyển sang `/book?serviceId=...`.
   - Các màn quản trị danh mục & nhân sự của `Admin`.
- **Kiểm tra hoàn thành:** Tắt mạng sau khi mở `/styles` vẫn quét mặt và gợi ý được kiểu tóc; Admin tạo dịch vụ `45 phút` bị chặn đúng quy tắc bội số `20 phút`.

---

### Phase 3: Lõi Đặt lịch Online & Phân tầng `Guest` vs. `Customer`
**Mục tiêu:** Hoàn thiện trái tim nghiệp vụ đặt lịch với trải nghiệm mượt và chống phá hoại chặt chẽ.
1. **Backend (`Features/Bookings` — `BOOK-01..10`):**
   - Viết hàm tính khung giờ `SlotCalculator`:
     - Lưới cơ sở `20 phút` (`:00`, `:20`, `:40`).
     - Thuật toán **Pre-slotting & Anti-Fragmentation**: không sinh lỗ hổng lẻ `< MIN_SLOT_GAP_MINUTES (40p)` trước/sau lịch (trừ dịch vụ lẻ `20p`), tái tính toán động khi đổi dịch vụ, kiểm tra giao `[OpenTime, CloseTime]` + ca làm + lịch thợ hoặc Capacity chi nhánh cho nhóm `1–3` ghế.
   - Luồng `Guest` (`BOOK-02..05`):
     - Tích hợp xác thực Cloudflare Turnstile + Rate Limit theo `IP + Cookie + Device Fingerprint`.
     - Chặn chọn thợ `MASTER` và chặn tổng thời lượng `> GUEST_MAX_DURATION_MINUTES (60p)`.
     - Tách `N` dòng `Bookings` chung `GroupCode` vào `PENDING_CONFIRMATION` (`Soft Lock`), ghi HttpOnly Cookie `pbs_guest_token`.
   - Luồng `Customer` (`BOOK-06..10`):
     - Toàn quyền chọn `MASTER` & gói dài `> 60p`; kiểm tra `BlockedUntilAt`, không trùng giờ, hạn mức mở (`1` cho khách mới, `2/ngày` & `3/chuỗi` cho khách quen).
     - Khách quen vào thẳng `CONFIRMED` (`Hard Lock`) nếu `REQUIRE_CONFIRM_FOR_CUSTOMERS = false`.
     - Tự đổi lịch (`<= 2` lần, `>= 120p`) và tự hủy lịch (tự ghi `LateCancel` / `AbuseCancel` và khóa `30 ngày` nếu chạm `2` vi phạm / `90 ngày`).
2. **Frontend:**
   - Màn `/book`: chọn chi nhánh -> chọn 1–3 người -> chọn dịch vụ từng người -> chọn thợ hoặc *"Để tiệm sắp xếp"* -> lưới chọn giờ 3 hàng `:00 / :20 / :40` trực quan -> chốt lịch.
   - Banner trạng thái lịch cho `Guest` (F5 vẫn giữ trạng thái nhờ Cookie) + trang `/lookup`.
   - Khu vực `/account/bookings` cho `Customer`: danh sách lịch, nút **Đặt lại nhanh 1 chạm (`Re-book`)**, đổi giờ, hủy lịch (hiện rõ cảnh báo nếu còn `< 120p` hoặc đang có 1 vi phạm nhắc nhở).
- **Kiểm tra hoàn thành:** Test chọn gói 40p trên lịch trống thấy đúng bước nhảy `09:00 -> 09:40 -> 10:20`; thêm dịch vụ 20p (tổng 60p) mở khóa mốc `10:00`; Guest F5 vẫn thấy lịch đang chờ duyệt; hủy sát giờ 2 lần bị khóa đặt online 30 ngày.

---

### Phase 4: Điều phối Quầy (`Reception`), `Walk-in`, SignalR & Màn hình Thợ
**Mục tiêu:** Vận hành trơn tru thực tế tại tiệm, không chết ghế khi khách trễ hoặc bùng lịch.
1. **Backend:**
   - `Hubs/ReceptionHub.cs` (`HUB-01`) + `Jobs/MinuteCronWorker.cs` (quét mỗi 60s cảnh báo lịch chờ duyệt quá `30p`, cảnh báo quá Grace Period `10p` cho `Guest` / `15p` cho `Customer`, tự gỡ khóa khi qua `BlockedUntilAt`).
   - `Features/Reception` (`REC-01..16`):
     - Duyệt `PENDING_CONFIRMATION -> CONFIRMED` (check lại Capacity trong transaction) & từ chối spam không phạt SĐT.
     - Tạo `Walk-in`, Check-in, gán/đổi `BarberId` 1 chạm, đẩy khách `Walk-in` lên ghế trống ngay khi khách hẹn hủy/trễ, sửa `BookingServices` tại ghế, lùi slot `byShop = true` có kiểm tra bảo vệ khách đúng giờ phía sau, đánh `NO_SHOW` thủ công.
     - Màn hình thợ (`BarberToday`, `BarberCalendar`, `ConsoleBookingDetail` kèm 3–5 `BarberNote` gần nhất toàn chuỗi; khóa sửa `BarberNote` sau 24h kể từ `CompletedAt`).
   - `Features/Admin`: `ADM-25..27` (xem vi phạm, `excuseViolation`, `setBlocked`).
2. **Frontend:**
   - Màn `Reception` chia cột/tab trực quan có chuông âm thanh realtime qua SignalR.
   - Màn `Walk-in` nhập nhanh 15 giây tại quầy.
   - Màn `BarberToday`, `BarberCalendar`, `ConsoleBookingDetail` tối ưu cho điện thoại/tablet của thợ tại ghế.
   - Màn quản lý vi phạm của `Admin`.
- **Kiểm tra hoàn thành:** Đặt lịch Guest trên tab trình duyệt 1 -> tab `Reception` của Staff đổ chuông ngay không cần F5; Barber ghi `BarberNote` xong -> Customer xem chi tiết lịch không thấy trường `BarberNote`.

---

### Phase 5: Thanh toán (`Cash` & `PayOS`), Voucher Vật lý, POS & Kho Chi nhánh
**Mục tiêu:** Khép kín vòng đời tiền mặt/VietQR, hoa hồng bất biến và sổ cái tồn kho không bao giờ âm/lệch.
1. **Backend:**
   - `Features/Payments` (`PAY-01..05`):
     - Thu tiền mặt dịch vụ (`collect-cash`) hoặc tạo QR `PayOS` (`create-payos-link`).
     - Kiểm tra chặt trần voucher giấy: `STAFF <= MIN(30%, 100.000₫)`, vượt trần bắt buộc tài khoản `BRANCH_MANAGER` xác nhận, luôn bắt buộc `DiscountReason`.
     - Chuyển `IN_PROGRESS -> COMPLETED` đồng thời snapshot `CommissionPercentSnapshot` & `CommissionAmount = FLOOR((Subtotal - DiscountAmount) * 10 / 100)`.
     - Webhook `PAY-03`: xác thực chữ ký HMAC-SHA256 của PayOS + chống xử lý trùng lặp (idempotent).
   - `Features/Pos` (`POS-01..04`): bán lẻ thu `Cash` trực tiếp hoặc lưu giỏ hàng chờ `PayOS` trong `IMemoryCache` (TTL 15 phút, chỉ trừ kho và sinh `Orders` khi Webhook báo `Paid`).
   - `Features/Inventory` (`INV-01..05`): xem tồn kho chi nhánh, màn riêng `StockIn` theo lô `ReferenceCode`, điều chỉnh kho (`INTERNAL_USE`, `DAMAGED`, `ADJUSTMENT`), chuyển kho tay cặp 2 dòng `TRANSFER_OUT` / `TRANSFER_IN`.
2. **Frontend:**
   - Drawer/Modal **Thu tiền & Hoàn tất** tại quầy (hỗ trợ hiển thị QR PayOS realtime + nút fallback thu `Cash` nếu khách đổi ý).
   - Màn `POS` quầy bán sản phẩm nhanh, màn `Orders`, màn `Payments`.
   - Màn **Nhập hàng (`StockIn`)** riêng biệt và màn Sổ cái tồn kho cho `BranchManager` & `Admin`.
- **Kiểm tra hoàn thành:** Giả lập PayOS gọi lặp webhook 2 lần -> chỉ ghi 1 dòng `Payments` và trừ kho đúng 1 lần; Staff nhập giảm giá `150.000₫` bị chặn cho tới khi BranchManager xác nhận.

---

### Phase 6: Lịch Ca (`Rosters`), Nghỉ phép (`Leaves`), Blog & Thông báo
**Mục tiêu:** Hoàn thiện vận hành nhân sự ca kíp gắn liền với sức chứa đặt lịch (Capacity).
1. **Backend:**
   - `Features/Rosters` (`HR-01..06`): mở kỳ đăng ký ca tuần, nhân sự đăng ký, quản lý công bố vào `WorkSchedules` (giữ nghỉ trưa, cảnh báo thiếu ca tối thiểu, khóa sửa sau publish).
   - `Features/Leaves` (`HR-07..10`): xin nghỉ, nút rút đơn `PENDING`, duyệt đơn nghỉ (**bắt buộc chặn duyệt** nếu thợ đang có lịch đích danh mở hoặc việc nghỉ làm hụt Capacity so với số lịch đã nhận trong ngày đó).
   - `Features/Blog` & `Notifications` (`CNT-01..04`, `CNT-06..08`): viết nháp -> gửi duyệt -> Admin duyệt/từ chối kèm lý do; thông báo nội bộ.
2. **Frontend:**
   - Tách rõ giao diện 3 cặp màn hình dễ nhầm (§2.2): `My Shift Registration` vs `Roster Management`, `My Leave Request` vs `Leave Approval`, `Write Blog` vs `Blog Approval`.
- **Kiểm tra hoàn thành:** Thợ đang có khách đặt đích danh vào ngày mai xin nghỉ -> hệ thống chặn không cho `BranchManager` bấm duyệt cho đến khi `Staff` điều phối/bàn giao xong lịch đó.

---

### Phase 7: Báo cáo 2 Cấp & Barber Leaderboard
**Mục tiêu:** Cung cấp số liệu tài chính chính xác 100% với két tiền và vinh danh thợ minh bạch.
1. **Backend (`Features/Reports` — `RPT-01..06`):**
   - `RPT-01`: Dashboard chi nhánh (`BM`) & Dashboard toàn chuỗi so sánh cơ sở (`ADMIN`).
   - `RPT-02`: Báo cáo Dòng tiền theo `Payments.PaidAt` (0 JOIN nhờ `Payments.BranchId`).
   - `RPT-03`: Báo cáo Doanh thu, COGS, Lợi nhuận gộp, Hoa hồng & Danh sách hóa đơn có giảm giá voucher cuối ca theo `Bookings.CompletedAt` & `Orders.CreatedAt`.
   - `RPT-04` & `RPT-05`: Năng suất thợ theo `Bookings.StartAt` và hoa hồng cá nhân (đọc cột snapshot `CommissionAmount`, không nhân lại `%`).
   - `RPT-06`: `Barber Leaderboard` (Tuần/Tháng) — ẩn trường hoa hồng khi role là `BARBER`.
2. **Frontend:**
   - Giao diện báo cáo có bộ lọc ngày/chi nhánh rõ ràng, **mỗi màn hình gắn cố định dòng chú thích gốc thời gian đang sử dụng** theo đúng yêu cầu §8.1.
   - Bảng xếp hạng `Barber Leaderboard` kèm thanh tiến độ `% đạt KPI` và huy hiệu **Đạt KPI**.

---

### Phase 8: Đóng gói & Triển khai Lên AWS EC2 + AWS RDS + Cloudflare
**Mục tiêu:** Đưa hệ thống lên môi trường thật gọn nhẹ, dễ bảo trì, tốn ít chi phí hạ tầng nhất.

1. **Chuẩn bị AWS RDS (SQL Server):**
   - Chọn SQL Server Express hoặc Web Edition trong cùng VPC với EC2.
   - **Quan trọng:** Gắn Option Group / Parameter cấu hình **`Time Zone = SE Asia Standard Time`** ngay lúc tạo RDS để `SYSDATETIME()` chạy đúng `UTC+7`.
   - Security Group của RDS: Inbound port `1433` **chỉ cho phép nguồn từ Security Group của EC2** (không mở public `0.0.0.0/0`).
   - Bật Automated Backups (lưu 7 ngày). Chạy `01_schema_v4_2.sql` và `02_seed_v4_2.sql`.

2. **Chuẩn bị AWS EC2 (Ubuntu 24.04 LTS — ví dụ `t3.small` / `t3.medium`):**
   - Đặt múi giờ máy chủ về Việt Nam:
     ```bash
     sudo timedatectl set-timezone Asia/Ho_Chi_Minh
     ```
   - Cài đặt `.NET ASP.NET Core Runtime` và `Nginx`.
   - Tạo thư mục chứa code & ảnh: `/var/www/pbs-fe`, `/opt/pbs-api`, `/var/lib/pbs/uploads`.
   - Tạo `systemd` service `/etc/systemd/system/pbs-api.service` tự khởi động lại nếu crash (`Restart=always`), truyền ConnectionString RDS, JWT Secret, PayOS Keys và Turnstile Secret qua biến môi trường hoặc `/etc/pbs/pbs.env` (`chmod 600`).
   - Cấu hình Nginx:
     - `/` -> trả `index.html` từ `/var/www/pbs-fe` (`try_files $uri $uri/ /index.html;`).
     - `/uploads/` -> trả file tĩnh từ `/var/lib/pbs/uploads/` (tắt thực thi script).
     - `/api/` -> `proxy_pass http://127.0.0.1:5000;` (truyền `X-Forwarded-For` / `CF-Connecting-IP` để Rate Limit đọc đúng IP thật của khách sau Cloudflare).
     - `/hubs/` -> `proxy_pass http://127.0.0.1:5000;` kèm header `Upgrade` & `Connection "upgrade"` cho WebSocket SignalR.

3. **Cấu hình Cloudflare:**
   - Bật Proxy (đám mây cam), SSL/TLS chế độ `Full (Strict)` với Origin Certificate cài trên Nginx.
   - Tạo khóa **Cloudflare Turnstile** gắn vào form `/book` của `Guest` và form gửi OTP.
   - Tạo 1 WAF Rate Limiting Rule cho URI `/api/v1/bookings/guest` để chặn flood ngay từ biên mạng.

4. **Script Cập nhật Nhanh (Easy Fix & Deploy):**
   - Tạo sẵn 1 script `deploy.sh` đơn giản: build `pbs-fe` (`npm run build`), publish `pbs-be` (`dotnet publish -c Release`), copy lên EC2 qua `rsync`/`scp` hoặc GitHub Actions SSH, chạy `sudo systemctl restart pbs-api` — toàn bộ quá trình cập nhật bản vá chỉ mất dưới 60 giây.
