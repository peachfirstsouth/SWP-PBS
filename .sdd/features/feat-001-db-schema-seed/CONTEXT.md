# CONTEXT.md — `feat-001-db-schema-seed` (Phase 0: Database Schema & Seed)

> **Feature Slug:** `feat-001-db-schema-seed`
> **Phase Reference:** Phase 0 — `docs/IMPLEMENTATION_PLAN.md`
> **Architecture Profile:** `.sdd/architecture-profile.md` (v1.0.0 — `PENDING HUMAN REVIEW`, bindings đã chọn bởi Human Director, chờ đóng dấu `APPROVED`)
> **Status:** DRAFT (`PENDING HUMAN REVIEW`)
> **Created At:** 2026-12-09

---

## 1. Architecture Profile Preflight

- **Governance & Constraints đã đọc:** `CONSTITUTION.md`, `CLAUDE.md`, `AGENTS.md`, `.sdd/architecture-profile.md`, `.sdd/constraints/{global,business,safety}.md`.
- **Evidence liên quan feature:**
  - `docs/BUSINESS_SPEC_V4.2.md` (§3.7, §9, §9.1, §10, §11) định nghĩa cứng 28 bảng (27 bảng nghiệp vụ + 1 bảng danh mục `CancelReasons`), 6 Composite Indexes + 3 Filtered Indexes, 24 khóa `PolicySettings`, 7 trạng thái `Bookings.Status`, 6 vai trò và múi giờ `UTC+7` (`SE Asia Standard Time`).
  - `docs/IMPLEMENTATION_PLAN.md` (Phase 0) quy định đầu ra là 2 script khởi tạo trong `pbs-be/sql/`: `01_schema_v4_2.sql` và `02_seed_v4_2.sql`.
  - Workspace hiện chưa có file nào trong `pbs-be/sql/` (dự án greenfield).
- **Unknowns / Gaps liên quan trực tiếp feature này:**
  - Thông tin instance SQL Server local/dev (server name, authentication mode, tên database `HalloBarberDb`) dùng để chạy xác minh 2 script SQL ở pha thực thi.
  - Mật khẩu mẫu (và định dạng hash BCrypt) cho 5 tài khoản seed (`ADMIN`, `BRANCH_MANAGER`, `STAFF`, `BARBER`, `CUSTOMER`) ở môi trường dev/test.

---

## 2. Problem Statement & Desired Behavior

### 2.1. Bài toán nghiệp vụ (Problem)
- Hệ thống Hallo Barber (PBS) hiện mới có bộ tài liệu đặc tả nghiệp vụ (`docs/BUSINESS_SPEC_V4.2.md`) và danh mục API (`docs/API_REGISTRY.md`), chưa có lược đồ cơ sở dữ liệu nền tảng và dữ liệu khởi tạo.
- Toàn bộ 7 giai đoạn phát triển tiếp theo (Phase 1–7: Auth, Danh mục, Đặt lịch 20 phút, Điều phối quầy, Thanh toán/POS/Kho, Lịch ca/Nghỉ phép/Blog, Báo cáo/Leaderboard) đều phụ thuộc trực tiếp vào mô hình dữ liệu chuẩn 28 bảng và 24 khóa cấu hình `PolicySettings`.
- Nếu các ràng buộc toàn vẹn (bội số thời lượng 20 phút, `BarberId NOT NULL` khi đang phục vụ/hoàn tất, tồn kho không âm, thanh toán Exclusive Arc `BookingId` XOR `OrderId`, phạm vi `BranchId` của nhân sự) chỉ kiểm tra ở tầng ứng dụng mà không khóa ngay ở tầng cơ sở dữ liệu, dữ liệu chuỗi chi nhánh dễ bị sai lệch, trùng lịch, âm kho hoặc lệch đối soát dòng tiền.

### 2.2. Nỗi đau nếu làm sai (User / Business Pain)
- **Sai tên khóa `PolicySettings`:** Code đọc theo `PolicyKey`; sai 1 ký tự sẽ âm thầm rơi về giá trị mặc định thay vì báo lỗi.
- **Lệch múi giờ:** Nếu DB không đồng nhất `UTC+7` (`SE Asia Standard Time`), toàn bộ lịch hẹn, cảnh báo trễ giờ (10p/15p), mốc hủy 120p và báo cáo theo ngày sẽ lệch 7 tiếng.
- **Thiếu index nóng:** Truy vấn tính Capacity theo chi nhánh/khung giờ, kiểm tra lịch thợ, tra cứu `Guest` qua Cookie hoặc đối soát két/PayOS sẽ quét toàn bảng khi dữ liệu tăng.
- **Không có dữ liệu mẫu chuẩn:** Không thể kiểm thử ngay 5 vai trò (`ADMIN`, `BRANCH_MANAGER`, `STAFF`, `BARBER`, `CUSTOMER`), 2 chi nhánh, 2 ca làm tách nghỉ trưa, và dịch vụ bội số 20 phút ở Phase 1–3.

### 2.3. Hành vi mong muốn (Desired Behavior)
- Khi chạy khởi tạo trên một cơ sở dữ liệu trắng, hệ thống có đủ chính xác **28 bảng** với đầy đủ khóa chính, khóa ngoại, `CHECK` constraints, `UNIQUE` constraints và bộ **6 Composite Indexes + 3 Filtered Indexes** mà không phát sinh lỗi.
- Dữ liệu khởi tạo (Seed) nạp đủ chính xác **24 khóa `PolicySettings`** đúng tên và giá trị mặc định, danh mục **`CancelReasons`** gồm đủ hai nhóm `HasViolation = 0` và `HasViolation = 1`, cùng bộ dữ liệu mẫu tối thiểu để vận hành và kiểm thử ngay toàn bộ phân quyền.
- Không tồn tại bảng ngoài đặc tả (không có 7 bảng Lookup tĩnh, không có `AuditLogs`, `Promotions`, `Deposits`, `Refunds`, `Reviews`, `LoyaltyPoints`, `StaffMembers`, `BranchManagers`).

---

## 3. Domain Glossary & Entities / States

### 3.1. Domain Glossary (Thuật ngữ Nghiệp vụ Cốt lõi)
- **Soft Lock (`PENDING_CONFIRMATION`):** Giữ chỗ mềm chờ `Staff` gọi xác nhận (áp dụng cho `Guest`, `Customer` mới, hoặc toàn bộ `Customer` khi `REQUIRE_CONFIRM_FOR_CUSTOMERS = true`).
- **Hard Lock (`CONFIRMED`):** Lịch đã xác nhận chắc chắn; khách quen vào thẳng khi `REQUIRE_CONFIRM_FOR_CUSTOMERS = false`.
- **GroupCode:** Mã gom nhóm cho lượt đặt lịch nhóm 1–3 người (mỗi người là 1 dòng `Bookings` dùng chung `GroupCode`).
- **GuestAccessToken:** Mã định danh phiên lịch của `Guest` lưu trong `Bookings`, đối chiếu với HttpOnly Signed Cookie `pbs_guest_token`.
- **BarberNote:** Ghi chú chuyên môn nội bộ của thợ về kiểu tóc/thói quen khách (`NVARCHAR(500) NULL`), tuyệt đối ẩn khỏi `Guest` và `Customer`.
- **CommissionAmount:** Hoa hồng 10% trên thực thu dịch vụ, được snapshot cố định tại thời điểm `COMPLETED`.
- **Exclusive Arc (`Payments`):** Ràng buộc mỗi giao dịch thanh toán chỉ thuộc đúng một nguồn: hoặc `BookingId` (dịch vụ) hoặc `OrderId` (POS bán lẻ), không đồng thời cả hai và không đồng thời rỗng.
- **BlockedUntilAt:** Thời điểm hết hạn khóa quyền đặt lịch online toàn chuỗi của một `Customer` khi vi phạm vượt ngưỡng (`2` vi phạm chưa miễn trong `90` ngày -> khóa `30` ngày).
- **CancelReasons (`HasViolation`):** Danh mục lý do hủy động duy nhất trong hệ thống; cờ `HasViolation` quyết định hủy lịch có ghi nhận vi phạm cho khách hay không.

### 3.2. Danh mục 28 Bảng theo 6 Phân hệ
1. **Tổ chức & Con người (6):** `Branches`, `BranchClosures`, `Users`, `AuthTokens`, `Customers`, `Barbers`.
2. **Danh mục & Năng lực (4):** `Categories`, `Services`, `BarberServices`, `Products`.
3. **Đặt lịch, Hàng chờ & Vi phạm (4):** `CancelReasons`, `Bookings`, `BookingServices`, `Violations`.
4. **POS, Kho & Thanh toán (5):** `BranchInventories`, `InventoryTransactions`, `Orders`, `OrderItems`, `Payments`.
5. **Lịch ca & Nghỉ phép (6):** `Shifts`, `WeeklyRosters`, `RosterRequirements`, `ShiftRegistrations`, `WorkSchedules`, `LeaveRequests`.
6. **Nội dung & Cấu hình (3):** `BlogPosts`, `Notifications`, `PolicySettings`.

### 3.3. Bảy Trạng thái `Bookings.Status`
`PENDING_CONFIRMATION` -> `CONFIRMED` -> `CHECKED_IN` -> `IN_PROGRESS` (`BarberId NOT NULL`) -> `COMPLETED` (`BarberId NOT NULL`), cùng 2 trạng thái kết thúc `CANCELLED` và `NO_SHOW`.

---

## 4. Stakeholders, Decision Maker & Constraints

### 4.1. Stakeholders & Decision Maker
- **Decision Maker:** Human Director (chủ dự án Hallo Barber PBS — phê duyệt Context, Spec, Plan, Tasks).
- **Stakeholders trực tiếp:**
  - `ADMIN` (Chủ chuỗi): Cần dữ liệu cấu hình 24 khóa `PolicySettings`, danh mục chi nhánh/nhân sự/dịch vụ chuẩn và số liệu đối soát không lệch.
  - `BRANCH_MANAGER` & `STAFF` (Quầy lễ tân): Cần hiệu năng truy vấn màn `Reception`, hàng chờ, tồn kho chi nhánh và đối soát két/PayOS nhanh, không race condition.
  - `BARBER` (Thợ cắt): Cần lịch cá nhân không trùng ghế, lịch sử `BarberNote` 3–5 lần gần nhất và hoa hồng chính xác.
  - `CUSTOMER` & `GUEST`: Cần đặt lịch nhóm 1–3 người mượt, tra cứu qua Cookie ổn định, không lộ `BarberNote`.

### 4.2. Ràng buộc (Business, Technical, Time/Scope)
- **Business Constraints:**
  - Đúng 28 bảng (BCNF, bỏ 7 bảng Lookup Enum tĩnh, chuyển thành `VARCHAR(30) NOT NULL` + `CHECK`).
  - `Services.DurationMinutes > 0 AND DurationMinutes % 20 = 0`.
  - `Branches.CloseTime > OpenTime`.
  - `Users.BranchId IS NOT NULL` khi `Role IN ('BARBER', 'STAFF', 'BRANCH_MANAGER')`.
  - `Bookings`: `BarberId IS NOT NULL` khi `Status IN ('IN_PROGRESS', 'COMPLETED')`; ràng buộc `Discount*` hợp lệ.
  - `BranchInventories.StockQuantity >= 0`.
  - `Payments`: `BranchId NOT NULL`, `Purpose IN ('BOOKING', 'POS')`, Exclusive Arc `BookingId` XOR `OrderId`.
  - Đúng 24 khóa `PolicySettings` khớp chính xác từng ký tự theo `docs/BUSINESS_SPEC_V4.2.md` (§10).
- **Technical Constraints:**
  - Múi giờ thống nhất `UTC+7` (`SE Asia Standard Time`, dùng `SYSDATETIME()`, không đổi sang `SYSUTCDATETIME()`).
  - Đủ 6 Composite Indexes cốt lõi + 3 Filtered Indexes (`Customers(UserId)`, `Customers(GuestMobilePhone)`, `Bookings(GuestAccessToken)`) + 2 Filtered Unique Indexes trên `BranchClosures`.
  - Không tạo bất kỳ API, Entity C#, hay màn hình Frontend nào trong phạm vi Phase 0 (chỉ SQL Schema & Seed).
- **Time / Scope Constraints:**
  - Chỉ làm đúng phạm vi Phase 0 của `docs/IMPLEMENTATION_PLAN.md`; không lấn sang Phase 1 (`Pbs.Api`, `AppDbContext`, Auth).

---

## 5. Open Questions & Transparent Assumptions

1. **Môi trường SQL Server local để chạy kiểm thử:**
   - *Câu hỏi mở:* Máy local đang dùng SQL Server Express / Developer / LocalDB hay Docker container với tên instance và database cụ thể nào?
   - *Giả định tạm thời:* Script được viết chuẩn T-SQL tương thích SQL Server 2019+/2022+ & AWS RDS SQL Server, đặt tên database mặc định `HalloBarberDb` và có thể chạy idempotent hoặc trên DB trắng.
2. **Dữ liệu seed tài khoản mẫu (`Users`):**
   - *Câu hỏi mở:* Có cần quy định mật khẩu mẫu cụ thể cho 5 tài khoản dev/test hay dùng 1 mật khẩu chuẩn dev (ví dụ `Admin@123` được băm sẵn bằng BCrypt và ghi chú rõ chỉ dành cho môi trường dev)?
   - *Giả định tạm thời:* Dùng mật khẩu dev chuẩn băm sẵn BCrypt (không dùng cho Production) và ghi cảnh báo rõ trong đầu file `02_seed_v4_2.sql`.
3. **Chi tiết cột của từng bảng trong 28 bảng:**
   - *Giả định minh bạch:* `docs/BUSINESS_SPEC_V4.2.md` (§9) nêu rõ 28 bảng và các cột/ràng buộc trọng yếu; toàn bộ danh sách cột chi tiết, kiểu dữ liệu chính xác và giá trị Enum của từng `CHECK` constraint sẽ được đặc tả tường minh trong `SPEC.md` (Pha 1) đối chiếu chéo với mọi nghiệp vụ ở §1–§11 và `docs/API_REGISTRY.md`.

---

## 6. Definition of Done (Context DoD)

- [x] Hiểu đúng bài toán nghiệp vụ Phase 0, không nhầm sang thiết kế code ứng dụng Phase 1.
- [x] Domain glossary rõ nghĩa, đúng thuật ngữ `BUSINESS_SPEC_V4.2.md`.
- [x] Ràng buộc nghiệp vụ, kỹ thuật và phạm vi đã được ghi đầy đủ.
- [x] Có Decision Maker (`Human Director`) và danh sách Stakeholders rõ ràng.
- [x] Các câu hỏi mở đã có giả định minh bạch để chuyển sang `SPEC.md`.

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-001-db-schema-seed/CONTEXT.md` (Pha 0 SDD — Context Discovery cho Phase 0 Database Schema & Seed)
- Recommendation: Phê duyệt `CONTEXT.md` cho `feat-001-db-schema-seed` để chuyển sang pha `/sdd-spec --feature=feat-001-db-schema-seed` (đặc tả chi tiết từng bảng/cột/CHECK/Index/Seed theo chuẩn EARS & BDD). Đồng thời ghi nhận `APPROVED` cho `.sdd/architecture-profile.md` và `.sdd/reviews/init.md` để không bị chặn ở pha `/sdd-plan`.
- Evidence: `docs/BUSINESS_SPEC_V4.2.md` (§3.7, §9, §9.1, §10, §11), `docs/IMPLEMENTATION_PLAN.md` (Phase 0), `CONSTITUTION.md`, `.sdd/architecture-profile.md`, `.sdd/constraints/{global,business,safety}.md`.
- Risks and assumptions: (1) Chưa xác nhận thông tin SQL Server local instance để chạy test script ở Phase 0; (2) Một số cột phụ của 28 bảng cần tổng hợp đối chiếu chéo giữa `BUSINESS_SPEC_V4.2.md` và `API_REGISTRY.md` khi viết `SPEC.md`; (3) Dữ liệu tài khoản mẫu chỉ dùng cho môi trường dev/local.
- Alternatives considered: (1) Gộp Phase 0 (SQL) và Phase 1 (BE/FE Skeleton + Auth) vào chung một feature — loại bỏ vì phạm vi quá lớn, khó review và kiểm định từng tầng độc lập. (2) Viết thẳng SQL không qua `SPEC.md` — loại bỏ vì bỏ qua cổng kiểm định EARS/ràng buộc biên của SDD.
- Required human decision: Human Director xác nhận phạm vi Phase 0 (`feat-001-db-schema-seed`), các giả định mở ở Mục 5, và ghi nhận `APPROVED` qua `/sdd-review` (kèm tên Reviewer) trước khi chuyển sang `/sdd-spec --feature=feat-001-db-schema-seed`.

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt CONTEXT.md cho feat-001-db-schema-seed (Phase 0: 28 bảng MSSQL, 6 Composite Indexes + 3 Filtered Indexes, 24 PolicySettings, CancelReasons, seed dev). Xác nhận giả định DB local HalloBarberDb và tài khoản mẫu dev băm BCrypt.
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-09T00:33:13+07:00
- Follow-up: /sdd-spec --feature=feat-001-db-schema-seed
