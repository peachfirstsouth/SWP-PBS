# SPEC.md — `feat-001-db-schema-seed` (Phase 0: Database Schema & Seed — V4.3)

> **Feature Slug:** `feat-001-db-schema-seed`
> **Version:** `1.2.0` (SemVer — Minor V4.3 Schema & Policy Extension)
> **Status:** `APPROVED & LOCKED`
> **Spec Depth:** `Detailed` (8 thành phần đầy đủ — Risk Cao × Complexity Cao: nền tảng 29 bảng cho tiền tệ, phân quyền 6 vai trò, ràng buộc toàn vẹn giao dịch đồng thời, Lounge pre-order, đổi ca chéo và bộ index nóng)
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED` ngày `2026-12-09T00:33:13+07:00`)
> **Context Reference:** `.sdd/features/feat-001-db-schema-seed/CONTEXT.md` (`APPROVED`)
> **Single Source of Truth:** `docs/BUSINESS_SPEC_V4.3.md` (§3.7–§3.14, §5–§11), `docs/API_REGISTRY.md` (`v2.1.0`), `docs/IMPLEMENTATION_PLAN.md` (Phase 0)

---

## Confirmed Assumptions (Đã Xác nhận tại Clarification-First)

1. **Kiểu tiền tệ VNĐ:** Sử dụng `DECIMAL(18, 0)` (VNĐ nguyên, không lẻ xu) cho mọi cột tiền (`UnitPrice`, `CostPrice`, `Subtotal`, `DiscountAmount`, `CommissionAmount`, `Payments.Amount`).
2. **Chuẩn chuỗi Enum (`CHECK`):** Toàn bộ cột trạng thái/loại/vai trò dùng `VARCHAR(20)`/`VARCHAR(30) NOT NULL` với giá trị `UPPER_SNAKE_CASE`.
3. **Chính sách chạy script:** `pbs-be/sql/01_schema_v4_3.sql` chạy trên DB trắng `PhantomBarberDb` (fail-fast nếu bảng đã tồn tại); `pbs-be/sql/02_seed_v4_3.sql` chạy idempotent (`IF NOT EXISTS` / `MERGE`) cho dữ liệu chuẩn và seed dev.
4. **Chính sách xóa (`ON DELETE`):** Không dùng `ON DELETE CASCADE` vào bảng giao dịch/lịch sử (`Bookings`, `Orders`, `Payments`, `InventoryTransactions`, `Violations`, `ShiftSwapRequests`); sử dụng `NO ACTION` và soft-disable qua cột `IsActive = 0`.
5. **Môi trường local & tài khoản mẫu:** DB local tên `PhantomBarberDb` trên `.\P1MAN`; 5 tài khoản mẫu (`ADMIN`, `BRANCH_MANAGER`, `STAFF`, `BARBER`, `CUSTOMER`) băm mật khẩu `Admin@123` bằng BCrypt và chỉ dùng cho môi trường dev/test.

---

## 1. Context & Goal

### 1.1. Mục tiêu
Khởi tạo tầng cơ sở dữ liệu nền tảng Microsoft SQL Server cho hệ thống Phantom Barber (PBS) theo đặc tả **V4.3** bằng 2 script quản lý phiên bản trong `pbs-be/sql/`:
- `pbs-be/sql/01_schema_v4_3.sql`: Tạo đúng **29 bảng** (28 bảng nghiệp vụ gồm bảng mới `ShiftSwapRequests` + 1 bảng danh mục động `CancelReasons`), toàn bộ cột bổ sung V4.3 (`Branches`, `Customers`, `Services`, `Products`, `Bookings`, `Orders`, `OrderItems`), toàn bộ `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK` constraints, **6 Composite Indexes cốt lõi**, **3 Filtered Indexes** bổ sung và **2 Filtered Unique Indexes** trên `BranchClosures`.
- `pbs-be/sql/02_seed_v4_3.sql`: Nạp chính xác **27 khóa `PolicySettings`** (bổ sung `MAX_COCKTAILS_PER_GUEST`, `MAX_LOUNGE_ITEMS_PER_BOOKING`, `SLOT_HOLD_MINUTES`), danh mục **`CancelReasons`** (đủ 2 nhóm `HasViolation = 0` và `HasViolation = 1`), và bộ dữ liệu mẫu dev (2 chi nhánh, 2 ca làm tách nghỉ trưa, dịch vụ bội số 20 phút kèm `HasChemical`, sản phẩm kèm `RequiresAge18`/`IsPreorderable` + tồn kho ban đầu, và 5 tài khoản mẫu cho 5 vai trò đăng nhập).

### 1.2. Giá trị nghiệp vụ
Khóa cứng toàn vẹn dữ liệu V4.3 ngay tại tầng SQL Server trước khi triển khai Backend/Frontend (Phase 1–7): ngăn sai lệch thời lượng 20 phút, âm tồn kho, trùng ghế thợ, lệch thanh toán Exclusive Arc, sai trạng thái pre-order Lounge và sai trạng thái đổi ca chéo.

---

## 2. Actors & Roles

| Actor / Role | Tương tác với Schema Phase 0 | Ràng buộc dữ liệu ở tầng DB |
| :--- | :--- | :--- |
| `ADMIN` | Tài khoản mẫu seed; quản trị toàn chuỗi (`BranchId IS NULL`). | `Users.Role = 'ADMIN'`, `Users.BranchId IS NULL`. |
| `BRANCH_MANAGER` | Tài khoản mẫu seed; quản trị 1 chi nhánh, duyệt đổi ca (`ShiftSwapRequests`), bật/tắt `WalkInPausedDate`. | `Users.Role = 'BRANCH_MANAGER'`, `Users.BranchId IS NOT NULL` (bắt buộc bởi `CHECK`). |
| `STAFF` | Tài khoản mẫu seed; điều phối quầy, bàn giao ca (`HandoverNote`), Lounge pre-order, POS. | `Users.Role = 'STAFF'`, `Users.BranchId IS NOT NULL` (bắt buộc bởi `CHECK`). |
| `BARBER` | Tài khoản mẫu seed; gắn `Barbers`, `BarberServices`, tạo/nhận `ShiftSwapRequests`. | `Users.Role = 'BARBER'`, `Users.BranchId IS NOT NULL`; `Barbers.BarberId` là PK kiêm FK tới `Users.UserId`. |
| `CUSTOMER` | Tài khoản mẫu seed; gắn `Customers (UserId NOT NULL)` kèm `AllergyTags`/`AllergyNote`. | `Customers.UserId` duy nhất khi `NOT NULL` (Filtered Unique Index). |
| `GUEST` | Được lưu trong `Customers (UserId IS NULL)` và `Bookings (GuestAccessToken)`. | Tra nhanh qua Filtered Index `Customers(GuestMobilePhone) WHERE UserId IS NULL` và `Bookings(GuestAccessToken) WHERE GuestAccessToken IS NOT NULL`. |
| Developer / DBA | Thực thi `01_schema_v4_3.sql`, `02_seed_v4_3.sql` và `scripts/verify-phase0-db.sql`. | Chạy 0 lỗi trên DB trắng `PhantomBarberDb` ở múi giờ `UTC+7`. |

---

## 3. Functional Requirements (EARS Notation)

### 3.1. Cấu trúc 29 Bảng & Ràng buộc Tổ chức / Nhân sự
- **REQ-001 (Ubiquitous):** The database schema script `01_schema_v4_3.sql` SHALL create exactly 29 user tables grouped into 6 subsystems (6 Organization & People, 4 Catalog & Capability, 4 Booking & Violation, 5 POS/Inventory/Payment, 7 Roster/Swap/Leave, 3 Content & Policy) without creating any static enum lookup tables.
- **REQ-002 (Event-driven):** WHEN a row is inserted or updated in `Branches`, the database SHALL enforce `CloseTime > OpenTime` via a `CHECK` constraint and support V4.3 operational columns (`WalkInPausedDate DATE NULL`, `HandoverNote NVARCHAR(500) NULL`, `HandoverDate DATE NULL`, `HandoverByUserId INT NULL FK -> Users`, `HandoverAckByUserId INT NULL FK -> Users`).
- **REQ-003 (Unwanted):** IF a row in `Branches` has `CloseTime <= OpenTime`, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.
- **REQ-004 (Event-driven):** WHEN a row is inserted or updated in `Users`, the database SHALL enforce `Role IN ('CUSTOMER', 'BARBER', 'STAFF', 'BRANCH_MANAGER', 'ADMIN')` and require `BranchId IS NOT NULL` whenever `Role IN ('BARBER', 'STAFF', 'BRANCH_MANAGER')`.
- **REQ-005 (Unwanted):** IF a row in `Users` has `Role IN ('BARBER', 'STAFF', 'BRANCH_MANAGER')` and `BranchId IS NULL`, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.
- **REQ-006 (Event-driven):** WHEN a row is inserted or updated in `BranchClosures`, the database SHALL enforce uniqueness per `(BranchId, ClosureDate)` for branch-specific closures (`BranchId IS NOT NULL`) and per `(ClosureDate)` for chain-wide closures (`BranchId IS NULL`) via two Filtered Unique Indexes.
- **REQ-007 (Unwanted):** IF a duplicate `BranchClosures` record is inserted for the same `(BranchId, ClosureDate)` or duplicate chain-wide `(ClosureDate)`, THEN the database SHALL reject the insert with a unique index violation error.

### 3.2. Danh mục Dịch vụ, Sản phẩm, Khách hàng & Đặt lịch (V4.3)
- **REQ-008 (Event-driven):** WHEN a row is inserted or updated in `Services`, the database SHALL enforce `DurationMinutes > 0 AND DurationMinutes % 20 = 0`, `Price >= 0`, and `HasChemical BIT NOT NULL DEFAULT 0`; `Products` SHALL include `RequiresAge18 BIT NOT NULL DEFAULT 0` and `IsPreorderable BIT NOT NULL DEFAULT 0`; `Customers` SHALL include `AllergyTags NVARCHAR(200) NULL` and `AllergyNote NVARCHAR(300) NULL`.
- **REQ-009 (Unwanted):** IF a row in `Services` has `DurationMinutes <= 0` or `DurationMinutes % 20 <> 0` (for example `45` minutes), THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.
- **REQ-010 (Event-driven):** WHEN a row is inserted or updated in `Bookings`, the database SHALL enforce `Status IN ('PENDING_CONFIRMATION', 'CONFIRMED', 'CHECKED_IN', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED', 'NO_SHOW')`, `EndAt > StartAt`, `BarberId IS NOT NULL` whenever `Status IN ('IN_PROGRESS', 'COMPLETED')`, and `ChemicalAlertAck BIT NOT NULL DEFAULT 0`.
- **REQ-011 (Unwanted):** IF a row in `Bookings` has `Status IN ('IN_PROGRESS', 'COMPLETED')` and `BarberId IS NULL`, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.
- **REQ-012 (Event-driven):** WHEN a row is inserted or updated in `Bookings` or `Orders` with `DiscountAmount > 0`, the database SHALL enforce `DiscountAmount <= Subtotal`, `DiscountReason IS NOT NULL AND LTRIM(RTRIM(DiscountReason)) <> ''`, and `DiscountByUserId IS NOT NULL`.
- **REQ-013 (Unwanted):** IF a row in `Bookings` or `Orders` has `DiscountAmount < 0`, `DiscountAmount > Subtotal`, or `DiscountAmount > 0` with missing `DiscountReason` or `DiscountByUserId`, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.

### 3.3. Kho, POS, Lounge Pre-Order & Thanh toán Exclusive Arc
- **REQ-014 (Event-driven):** WHEN a row is inserted or updated in `BranchInventories`, the database SHALL enforce `StockQuantity >= 0` via a `CHECK` constraint.
- **REQ-015 (Unwanted):** IF a write operation attempts to set `BranchInventories.StockQuantity < 0`, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.
- **REQ-016 (Event-driven):** WHEN a row is inserted or updated in `InventoryTransactions`, the database SHALL enforce `Type IN ('STOCK_IN', 'SALE', 'INTERNAL_USE', 'DAMAGED', 'ADJUSTMENT', 'TRANSFER_OUT', 'TRANSFER_IN')`, `QuantityDelta <> 0`, `Note IS NOT NULL`, and `PerformedByUserId IS NOT NULL`.
- **REQ-017 (Unwanted):** IF a row in `InventoryTransactions` has an invalid `Type`, `QuantityDelta = 0`, or `Note IS NULL`, THEN the database SHALL reject the write operation with a `CHECK` or `NOT NULL` constraint violation error.
- **REQ-018 (Event-driven):** WHEN a row is inserted or updated in `Orders`, the database SHALL support `BookingId INT NULL FK -> Bookings`, `Status VARCHAR(20) NOT NULL DEFAULT 'COMPLETED' CHECK IN ('PREORDER_PENDING','LOUNGE_SERVED','COMPLETED','CANCELLED')`, `Age18Confirmed BIT NOT NULL DEFAULT 0`, nullable `StaffUserId` when `Status IN ('PREORDER_PENDING','CANCELLED')` (`StaffUserId IS NOT NULL` when `Status = 'COMPLETED'`), and `OrderItems.PrepNote NVARCHAR(200) NULL`.
- **REQ-019 (Unwanted):** IF a row in `Orders` has an invalid `Status` or `Status = 'COMPLETED'` with `StaffUserId IS NULL`, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.
- **REQ-020 (Event-driven):** WHEN a row is inserted or updated in `Payments`, the database SHALL enforce `BranchId IS NOT NULL`, `Method IN ('CASH', 'PAYOS')`, `Purpose IN ('BOOKING', 'POS')`, `Status IN ('PENDING', 'PAID', 'FAILED', 'EXPIRED')`, `Amount > 0`, and the Exclusive Arc rule (`(BookingId IS NOT NULL AND OrderId IS NULL AND Purpose = 'BOOKING') OR (BookingId IS NULL AND OrderId IS NOT NULL AND Purpose = 'POS')`).
- **REQ-021 (Unwanted):** IF a row in `Payments` has both `BookingId` and `OrderId` populated, both `NULL`, or a `Purpose` mismatched with the populated foreign key, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.

### 3.4. Lịch ca, Đổi ca chéo (`ShiftSwapRequests`), Nghỉ phép & Bảo toàn Lịch sử
- **REQ-022 (Event-driven):** WHEN a row is inserted into `WorkSchedules`, the database SHALL enforce uniqueness on `(UserId, WorkDate, ShiftId)` via a `UNIQUE` constraint.
- **REQ-023 (Unwanted):** IF a duplicate `(UserId, WorkDate, ShiftId)` is inserted into `WorkSchedules`, THEN the database SHALL reject the insert with a unique constraint violation error.
- **REQ-024 (Event-driven):** WHEN a row is inserted or updated in `ShiftSwapRequests`, the database SHALL enforce `Status IN ('PENDING_PEER', 'PENDING_MANAGER', 'APPROVED', 'REJECTED', 'CANCELLED')`, `RequesterUserId <> TargetUserId`, `FromScheduleId <> ToScheduleId`, and valid foreign keys to `Branches`, `Users`, and `WorkSchedules`.
- **REQ-025 (Unwanted):** IF a row in `ShiftSwapRequests` has an invalid `Status`, `RequesterUserId = TargetUserId`, or `FromScheduleId = ToScheduleId`, THEN the database SHALL reject the write operation with a `CHECK` constraint violation error.
- **REQ-026 (Ubiquitous):** The database schema SHALL configure foreign keys referencing transactional/historical tables (`Bookings`, `Orders`, `Payments`, `InventoryTransactions`, `Violations`, `ShiftSwapRequests`) with `ON DELETE NO ACTION` so disabling master data never cascades deletes into operational or financial history.
- **REQ-027 (Unwanted):** IF a delete statement attempts to remove a `Branches`, `Users`, `Services`, or `Products` row that is referenced by existing transactional records, THEN the database SHALL reject the delete with a foreign key violation error.

### 3.5. Bộ Index Nóng & Dữ liệu Khởi tạo (Seed V4.3)
- **REQ-028 (Ubiquitous):** The database schema script `01_schema_v4_3.sql` SHALL create all 6 core Composite Indexes and all 3 additional Filtered Indexes specified in `docs/BUSINESS_SPEC_V4.3.md` (§9.1) plus 2 Filtered Unique Indexes on `BranchClosures`.
- **REQ-029 (Event-driven):** WHEN `02_seed_v4_3.sql` is executed on `PhantomBarberDb`, the script SHALL seed exactly 27 `PolicySettings` keys matching `docs/BUSINESS_SPEC_V4.3.md` (§10), `CancelReasons` covering both `HasViolation = 0` and `HasViolation = 1`, and dev sample records (2 branches, 2 shifts/day separated by lunch break, services `20`/`40`/`60`/`80` minutes with `HasChemical` flag on chemical services, sample products including Lounge items with `RequiresAge18`/`IsPreorderable` + initial `BranchInventories`, and 5 sample accounts for `ADMIN`, `BRANCH_MANAGER`, `STAFF`, `BARBER`, `CUSTOMER`).
- **REQ-030 (State-driven):** WHILE `02_seed_v4_3.sql` is re-executed on an already-seeded `PhantomBarberDb`, the script SHALL complete with zero errors and zero duplicate rows for `PolicySettings`, `CancelReasons`, and sample master records.
- **REQ-031 (Unwanted):** IF `01_schema_v4_3.sql` is executed when target tables already exist in `PhantomBarberDb`, THEN SQL Server SHALL fail-fast with an object-already-exists error instead of dropping existing tables or overwriting data.
- **REQ-032 (Unwanted):** IF `02_seed_v4_3.sql` is executed before `01_schema_v4_3.sql` has created the required tables or encounters a runtime constraint error, THEN SQL Server SHALL abort the batch with `SET XACT_ABORT ON` and roll back the transaction so no partial seed state is persisted.

---

## 4. Non-Functional Requirements (Measurable)

- **NFR-001 (Schema Accuracy):** `SELECT COUNT(*) FROM sys.tables WHERE is_ms_shipped = 0` after running `01_schema_v4_3.sql` MUST equal exactly `29`.
- **NFR-002 (Policy Completeness):** `SELECT COUNT(*) FROM PolicySettings` after running `02_seed_v4_3.sql` MUST equal exactly `27`, with 100% exact case-sensitive key match against `docs/BUSINESS_SPEC_V4.3.md` (§10).
- **NFR-003 (Index Completeness):** All `11` mandatory non-PK custom indexes (6 Composite + 3 Filtered + 2 `BranchClosures` Filtered Unique) MUST exist in `sys.indexes` after execution.
- **NFR-004 (Timezone Consistency):** All default timestamp columns in `01_schema_v4_3.sql` MUST use `DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()` (never `SYSUTCDATETIME()` or `GETUTCDATE()`), compatible with SQL Server `UTC+7` (`SE Asia Standard Time`).
- **NFR-005 (Zero-Error Execution):** Executing `01_schema_v4_3.sql` followed by `02_seed_v4_3.sql` on a fresh SQL Server 2019+/2022+ database MUST return exit code `0` and `0` SQL errors.
- **NFR-006 (Security — Zero Production Secrets):** `02_seed_v4_3.sql` MUST contain zero production passwords, zero API keys, and zero PayOS/Turnstile secrets; dev sample user passwords MUST be stored as BCrypt hashes (`$2a$`/`$2b$`) with a clear header warning that seed accounts are for local/dev only.

---

## 5. Data Model (29 Bảng, 11 Indexes & 27 PolicySettings)

### 5.1. Danh sách 29 Bảng theo 6 Phân hệ

#### Phân hệ 1: Tổ chức & Con người (6 bảng)
1. **`Branches`**: `BranchId (PK IDENTITY)`, `Code (UNIQUE)`, `Name`, `Address`, `Phone`, `OpenTime (TIME)`, `CloseTime (TIME)`, `WalkInPausedDate (DATE NULL)`, `HandoverNote (NVARCHAR(500) NULL)`, `HandoverDate (DATE NULL)`, `HandoverByUserId (FK -> Users NULL)`, `HandoverAckByUserId (FK -> Users NULL)`, `IsActive (BIT DEFAULT 1)`, `CreatedAt`, `UpdatedAt`. `CHECK (CloseTime > OpenTime)`.
2. **`BranchClosures`**: `ClosureId (PK IDENTITY)`, `BranchId (FK -> Branches, NULL = toàn chuỗi)`, `ClosureDate (DATE — Từ ngày)`, `ClosureEndDate (DATE NOT NULL — Đến ngày)`, `Reason`, `CreatedByUserId (FK -> Users)`, `CreatedAt`. `CHECK (ClosureEndDate >= ClosureDate)`. 2 Filtered Unique Indexes: `(BranchId, ClosureDate) WHERE BranchId IS NOT NULL` và `(ClosureDate) WHERE BranchId IS NULL` (kết hợp kiểm tra chồng lấn khoảng ngày tại tầng Service).
3. **`Users`**: `UserId (PK IDENTITY)`, `Role (VARCHAR(30))`, `BranchId (FK -> Branches, NULL)`, `FullName`, `MobilePhone (UNIQUE)`, `Email (NULL, Filtered Unique WHERE Email IS NOT NULL)`, `PasswordHash`, `AvatarUrl (NULL)`, `FailedLoginCount (INT DEFAULT 0)`, `LockoutEndAt (DATETIME2(0) NULL)`, `IsActive (BIT DEFAULT 1)`, `CreatedAt`, `UpdatedAt`. `CHECK (Role IN ('CUSTOMER','BARBER','STAFF','BRANCH_MANAGER','ADMIN'))`, `CHECK (Role NOT IN ('BARBER','STAFF','BRANCH_MANAGER') OR BranchId IS NOT NULL)`.
4. **`AuthTokens`**: `AuthTokenId (PK IDENTITY)`, `UserId (FK -> Users)`, `TokenHash (UNIQUE)`, `TokenType (VARCHAR(30) CHECK IN ('REFRESH','OTP_REGISTER','OTP_RESET'))`, `TargetPhone (NULL)`, `ExpiresAt`, `RevokedAt (NULL)`, `CreatedAt`.
5. **`Customers`**: `CustomerId (PK IDENTITY)`, `UserId (FK -> Users, NULL cho Walk-in/Guest)`, `GuestFullName (NULL)`, `GuestMobilePhone (NULL)`, `AllergyTags (NVARCHAR(200) NULL)`, `AllergyNote (NVARCHAR(300) NULL)`, `CompletedBookingCount (INT DEFAULT 0)`, `BlockedUntilAt (DATETIME2(0) NULL)`, `CreatedAt`, `UpdatedAt`. Filtered Unique Index `(UserId) WHERE UserId IS NOT NULL`; Filtered Index `(GuestMobilePhone) WHERE UserId IS NULL`.
6. **`Barbers`**: `BarberId (PK & FK -> Users.UserId)`, `TierLevel (VARCHAR(30) CHECK IN ('JUNIOR','SENIOR','MASTER'))`, `Bio (NULL)`, `IsWorking (BIT DEFAULT 1)`, `CreatedAt`, `UpdatedAt`.

#### Phân hệ 2: Danh mục & Năng lực (4 bảng)
7. **`Categories`**: `CategoryId (PK IDENTITY)`, `Type (VARCHAR(30) CHECK IN ('SERVICE','PRODUCT'))`, `Name`, `DisplayOrder (INT DEFAULT 0)`, `IsActive (BIT DEFAULT 1)`, `CreatedAt`, `UpdatedAt`.
8. **`Services`**: `ServiceId (PK IDENTITY)`, `CategoryId (FK -> Categories)`, `Name`, `Description (NULL)`, `ImageUrl (NULL)`, `DurationMinutes (INT)`, `Price (DECIMAL(18,0))`, `HasChemical (BIT NOT NULL DEFAULT 0)`, `IsActive (BIT DEFAULT 1)`, `CreatedAt`, `UpdatedAt`. `CHECK (DurationMinutes > 0 AND DurationMinutes % 20 = 0)`, `CHECK (Price >= 0)`.
9. **`BarberServices`**: `BarberId (FK -> Barbers)`, `ServiceId (FK -> Services)`, `PK (BarberId, ServiceId)`.
10. **`Products`**: `ProductId (PK IDENTITY)`, `CategoryId (FK -> Categories)`, `Sku (UNIQUE)`, `Name`, `Description (NULL)`, `ImageUrl (NULL)`, `UnitPrice (DECIMAL(18,0) CHECK >= 0)`, `CostPrice (DECIMAL(18,0) CHECK >= 0)`, `RequiresAge18 (BIT NOT NULL DEFAULT 0)`, `IsPreorderable (BIT NOT NULL DEFAULT 0)`, `IsActive (BIT DEFAULT 1)`, `CreatedAt`, `UpdatedAt`.

#### Phân hệ 3: Đặt lịch, Hàng chờ & Vi phạm (4 bảng)
11. **`CancelReasons`**: `CancelReasonId (PK IDENTITY)`, `Code (UNIQUE)`, `Label`, `ApplicableTo (VARCHAR(30) CHECK IN ('CUSTOMER','SHOP','BOTH'))`, `HasViolation (BIT NOT NULL)`, `IsActive (BIT DEFAULT 1)`.
12. **`Bookings`**: `BookingId (PK IDENTITY)`, `BookingCode (UNIQUE)`, `GroupCode (NULL)`, `BranchId (FK -> Branches)`, `CustomerId (FK -> Customers)`, `BarberId (FK -> Barbers, NULL)`, `BookingSource (VARCHAR(30) CHECK IN ('ONLINE_GUEST','ONLINE_CUSTOMER','WALK_IN'))`, `Status (VARCHAR(30) CHECK IN ('PENDING_CONFIRMATION','CONFIRMED','CHECKED_IN','IN_PROGRESS','COMPLETED','CANCELLED','NO_SHOW'))`, `StartAt`, `EndAt`, `TotalDurationMinutes (INT CHECK > 0 AND % 20 = 0)`, `Subtotal (DECIMAL(18,0) CHECK >= 0)`, `DiscountAmount (DECIMAL(18,0) DEFAULT 0)`, `DiscountReason (NULL)`, `DiscountByUserId (FK -> Users, NULL)`, `FinalAmount (DECIMAL(18,0) CHECK >= 0)`, `CommissionPercentSnapshot (INT DEFAULT 0)`, `CommissionAmount (DECIMAL(18,0) DEFAULT 0)`, `GuestAccessToken (NULL)`, `RescheduleCount (INT DEFAULT 0 CHECK >= 0)`, `RescheduledByUserId (FK -> Users, NULL)`, `RescheduledAt (DATETIME2(0) NULL)`, `RescheduleReason (NULL)`, `CancelReasonId (FK -> CancelReasons, NULL)`, `CustomerNote (NULL)`, `BarberNote (NVARCHAR(500) NULL)`, `ChemicalAlertAck (BIT NOT NULL DEFAULT 0)`, `ConfirmedAt (NULL)`, `CheckedInAt (NULL)`, `CompletedAt (NULL)`, `CancelledAt (NULL)`, `CreatedByUserId (FK -> Users, NULL)`, `CreatedAt`, `UpdatedAt`.
    - `CHECK (EndAt > StartAt)`
    - `CHECK (Status NOT IN ('IN_PROGRESS','COMPLETED') OR BarberId IS NOT NULL)`
    - `CHECK (DiscountAmount >= 0 AND DiscountAmount <= Subtotal AND (DiscountAmount = 0 OR (DiscountReason IS NOT NULL AND LTRIM(RTRIM(DiscountReason)) <> '' AND DiscountByUserId IS NOT NULL)))`
13. **`BookingServices`**: `BookingServiceId (PK IDENTITY)`, `BookingId (FK -> Bookings)`, `ServiceId (FK -> Services)`, `ServiceNameSnapshot`, `DurationMinutesSnapshot (INT CHECK > 0 AND % 20 = 0)`, `UnitPrice (DECIMAL(18,0) CHECK >= 0)`.
14. **`Violations`**: `ViolationId (PK IDENTITY)`, `CustomerId (FK -> Customers)`, `BookingId (FK -> Bookings, NULL)`, `ViolationType (VARCHAR(30) CHECK IN ('NO_SHOW','LATE_CANCEL','ABUSE_CANCEL'))`, `IsExcused (BIT DEFAULT 0)`, `ExcusedByUserId (FK -> Users, NULL)`, `ExcusedReason (NULL)`, `ExcusedAt (NULL)`, `CreatedAt`.

#### Phân hệ 4: POS, Kho & Thanh toán (5 bảng)
15. **`BranchInventories`**: `BranchId (FK -> Branches)`, `ProductId (FK -> Products)`, `StockQuantity (INT NOT NULL DEFAULT 0 CHECK >= 0)`, `UpdatedAt`, `PK (BranchId, ProductId)`.
16. **`InventoryTransactions`**: `TransactionId (PK IDENTITY)`, `BranchId (FK -> Branches)`, `ProductId (FK -> Products)`, `Type (VARCHAR(30) CHECK IN ('STOCK_IN','SALE','INTERNAL_USE','DAMAGED','ADJUSTMENT','TRANSFER_OUT','TRANSFER_IN'))`, `QuantityDelta (INT NOT NULL CHECK <> 0)`, `ReferenceCode (NULL)`, `Note (NVARCHAR(500) NOT NULL)`, `PerformedByUserId (FK -> Users NOT NULL)`, `CreatedAt`. *(Không có cột `UnitCost` theo §6.1).*
17. **`Orders`**: `OrderId (PK IDENTITY)`, `OrderCode (UNIQUE)`, `BranchId (FK -> Branches)`, `BookingId (FK -> Bookings, NULL)`, `StaffUserId (FK -> Users, NULL khi PREORDER_PENDING)`, `CustomerId (FK -> Customers, NULL)`, `Status (VARCHAR(20) NOT NULL DEFAULT 'COMPLETED' CHECK IN ('PREORDER_PENDING','LOUNGE_SERVED','COMPLETED','CANCELLED'))`, `Age18Confirmed (BIT NOT NULL DEFAULT 0)`, `Subtotal (DECIMAL(18,0) CHECK >= 0)`, `DiscountAmount (DECIMAL(18,0) DEFAULT 0)`, `DiscountReason (NULL)`, `DiscountByUserId (FK -> Users, NULL)`, `FinalAmount (DECIMAL(18,0) CHECK >= 0)`, `CreatedAt`.
    - `CHECK (Status <> 'COMPLETED' OR StaffUserId IS NOT NULL)`
    - `CHECK (DiscountAmount >= 0 AND DiscountAmount <= Subtotal AND (DiscountAmount = 0 OR (DiscountReason IS NOT NULL AND LTRIM(RTRIM(DiscountReason)) <> '' AND DiscountByUserId IS NOT NULL)))`
18. **`OrderItems`**: `OrderItemId (PK IDENTITY)`, `OrderId (FK -> Orders)`, `ProductId (FK -> Products)`, `ProductNameSnapshot`, `Quantity (INT CHECK > 0)`, `UnitPrice (DECIMAL(18,0) CHECK >= 0)`, `UnitCost (DECIMAL(18,0) CHECK >= 0)`, `PrepNote (NVARCHAR(200) NULL)`.
19. **`Payments`**: `PaymentId (PK IDENTITY)`, `BranchId (FK -> Branches NOT NULL)`, `BookingId (FK -> Bookings, NULL)`, `OrderId (FK -> Orders, NULL)`, `Purpose (VARCHAR(30) CHECK IN ('BOOKING','POS'))`, `Method (VARCHAR(30) CHECK IN ('CASH','PAYOS'))`, `Status (VARCHAR(30) CHECK IN ('PENDING','PAID','FAILED','EXPIRED'))`, `Amount (DECIMAL(18,0) CHECK > 0)`, `PayosOrderCode (BIGINT NULL, Filtered Unique WHERE PayosOrderCode IS NOT NULL)`, `PaidAt (DATETIME2(0) NULL)`, `CreatedByUserId (FK -> Users, NULL)`, `CreatedAt`.
    - `CHECK ((BookingId IS NOT NULL AND OrderId IS NULL AND Purpose = 'BOOKING') OR (BookingId IS NULL AND OrderId IS NOT NULL AND Purpose = 'POS'))`.

#### Phân hệ 5: Lịch ca, Đổi ca chéo & Nghỉ phép (7 bảng)
20. **`Shifts`**: `ShiftId (PK IDENTITY)`, `Name`, `StartTime (TIME)`, `EndTime (TIME)`, `IsActive (BIT DEFAULT 1)`. `CHECK (EndTime > StartTime)`.
21. **`WeeklyRosters`**: `RosterId (PK IDENTITY)`, `BranchId (FK -> Branches)`, `WeekStartDate (DATE)`, `RegistrationDeadline (DATETIME2(0))`, `MinShiftsPerStaff (INT CHECK >= 0)`, `Status (VARCHAR(30) CHECK IN ('OPEN','PUBLISHED'))`, `PublishedByUserId (FK -> Users, NULL)`, `PublishedAt (NULL)`, `CreatedAt`, `UNIQUE (BranchId, WeekStartDate)`.
22. **`RosterRequirements`**: `RequirementId (PK IDENTITY)`, `RosterId (FK -> WeeklyRosters)`, `WorkDate (DATE)`, `ShiftId (FK -> Shifts)`, `RequiredBarbers (INT CHECK >= 0)`, `RequiredStaff (INT CHECK >= 0)`, `UNIQUE (RosterId, WorkDate, ShiftId)`.
23. **`ShiftRegistrations`**: `RegistrationId (PK IDENTITY)`, `RosterId (FK -> WeeklyRosters)`, `UserId (FK -> Users)`, `WorkDate (DATE)`, `ShiftId (FK -> Shifts)`, `CreatedAt`, `UNIQUE (RosterId, UserId, WorkDate, ShiftId)`.
24. **`WorkSchedules`**: `ScheduleId (PK IDENTITY)`, `BranchId (FK -> Branches)`, `RosterId (FK -> WeeklyRosters, NULL)`, `UserId (FK -> Users)`, `WorkDate (DATE)`, `ShiftId (FK -> Shifts)`, `CreatedAt`, `UNIQUE (UserId, WorkDate, ShiftId)`.
25. **`ShiftSwapRequests`**: `SwapId (PK IDENTITY)`, `BranchId (FK -> Branches NOT NULL)`, `RequesterUserId (FK -> Users NOT NULL)`, `TargetUserId (FK -> Users NOT NULL)`, `FromScheduleId (FK -> WorkSchedules NOT NULL)`, `ToScheduleId (FK -> WorkSchedules NOT NULL)`, `Status (VARCHAR(30) NOT NULL DEFAULT 'PENDING_PEER' CHECK IN ('PENDING_PEER','PENDING_MANAGER','APPROVED','REJECTED','CANCELLED'))`, `Reason (NVARCHAR(300) NULL)`, `ReviewedByUserId (FK -> Users NULL)`, `CreatedAt (DATETIME2(0) NOT NULL DEFAULT SYSDATETIME())`.
    - `CHECK (RequesterUserId <> TargetUserId)`
    - `CHECK (FromScheduleId <> ToScheduleId)`
26. **`LeaveRequests`**: `LeaveRequestId (PK IDENTITY)`, `BranchId (FK -> Branches)`, `UserId (FK -> Users)`, `StartDate (DATE)`, `EndDate (DATE)`, `Reason`, `Status (VARCHAR(30) CHECK IN ('PENDING','APPROVED','REJECTED','WITHDRAWN'))`, `ReviewedByUserId (FK -> Users, NULL)`, `ReviewNote (NULL)`, `ReviewedAt (NULL)`, `CreatedAt`, `CHECK (EndDate >= StartDate)`.

#### Phân hệ 6: Nội dung & Cấu hình (3 bảng)
27. **`BlogPosts`**: `PostId (PK IDENTITY)`, `Slug (UNIQUE)`, `Title`, `Summary (NULL)`, `Content (NVARCHAR(MAX))`, `ThumbnailUrl (NULL)`, `Status (VARCHAR(30) CHECK IN ('DRAFT','PENDING','PUBLISHED','REJECTED'))`, `AuthorUserId (FK -> Users)`, `ReviewedByUserId (FK -> Users, NULL)`, `RejectReason (NULL)`, `PublishedAt (NULL)`, `CreatedAt`, `UpdatedAt`.
28. **`Notifications`**: `NotificationId (PK IDENTITY)`, `UserId (FK -> Users)`, `Type (VARCHAR(50))`, `Title`, `Body`, `ReferenceId (INT NULL)`, `IsRead (BIT DEFAULT 0)`, `CreatedAt`.
29. **`PolicySettings`**: `PolicyKey (VARCHAR(64) PK)`, `PolicyValue (NVARCHAR(100) NOT NULL)`, `Description (NVARCHAR(300) NULL)`, `UpdatedByUserId (FK -> Users, NULL)`, `UpdatedAt`.

### 5.2. Bộ 11 Indexes Bắt buộc
1. `IX_Bookings_Branch_Status_Time`: `Bookings (BranchId, Status, StartAt, EndAt) INCLUDE (BarberId, GroupCode)`
2. `IX_Bookings_Branch_Barber_ActiveTime`: `Bookings (BranchId, BarberId, StartAt, EndAt) WHERE BarberId IS NOT NULL AND Status IN ('CONFIRMED','CHECKED_IN','IN_PROGRESS')`
3. `IX_Bookings_Customer_Status_Completed`: `Bookings (CustomerId, Status, CompletedAt DESC) INCLUDE (BarberId, BarberNote)`
4. `IX_Violations_Customer_Excused_Created`: `Violations (CustomerId, IsExcused, CreatedAt DESC)`
5. `IX_Bookings_Branch_Status_Completed_Revenue`: `Bookings (BranchId, Status, CompletedAt) INCLUDE (BarberId, CommissionAmount)`
6. `IX_Payments_Branch_PaidAt`: `Payments (BranchId, PaidAt) INCLUDE (Method, Purpose, Amount)`
7. `UX_Customers_UserId`: `UNIQUE Customers (UserId) WHERE UserId IS NOT NULL`
8. `IX_Customers_GuestMobilePhone`: `Customers (GuestMobilePhone) WHERE UserId IS NULL`
9. `IX_Bookings_GuestAccessToken`: `Bookings (GuestAccessToken) WHERE GuestAccessToken IS NOT NULL`
10. `UX_BranchClosures_Branch_Date`: `UNIQUE BranchClosures (BranchId, ClosureDate) WHERE BranchId IS NOT NULL`
11. `UX_BranchClosures_Chain_Date`: `UNIQUE BranchClosures (ClosureDate) WHERE BranchId IS NULL`

### 5.3. Danh mục 27 Khóa `PolicySettings` (Khớp 100% V4.3 §10)
`SLOT_BASE_UNIT_MINUTES=20`, `MIN_SLOT_GAP_MINUTES=40`, `MIN_BOOKING_LEAD_MINS=30`, `MAX_ADVANCE_BOOKING_DAYS=14`, `MAX_GROUP_SIZE=3`, `GUEST_MAX_DURATION_MINUTES=60`, `GUEST_CONFIRM_EXPIRE_MINUTES=30`, `REQUIRE_CONFIRM_FOR_CUSTOMERS=false`, `MAX_OPEN_BOOKINGS_PER_DAY=2`, `MAX_TOTAL_OPEN_BOOKINGS=3`, `NEW_CUSTOMER_MAX_OPEN=1`, `MAX_RESCHEDULES_PER_BOOKING=2`, `FREE_CANCEL_MINUTES=120`, `MAX_FREE_CANCELS_30D=3`, `NOSHOW_ALERT_MINUTES=10`, `GRACE_PERIOD_CUSTOMER_MINUTES=15`, `VIOLATION_WINDOW_DAYS=90`, `BLOCK_VIOLATION_THRESHOLD=2`, `BLOCK_DURATION_DAYS=30`, `BARBER_COMMISSION_PERCENT=10`, `MAX_DISCOUNT_PERCENT=30`, `MAX_DISCOUNT_AMOUNT=100000`, `LOW_STOCK_THRESHOLD=5`, `BARBER_MONTHLY_KPI_BOOKINGS=60`, `MAX_COCKTAILS_PER_GUEST=2`, `MAX_LOUNGE_ITEMS_PER_BOOKING=5`, `SLOT_HOLD_MINUTES=5`.

---

## 6. Error Handling (SQL Constraint Violation Contract)

Mọi `CHECK`, `UNIQUE`, và `FOREIGN KEY` constraint phải đặt tên rõ ràng (`CK_<Table>_<Rule>`, `UQ_<Table>_<Columns>`, `FK_<Child>_<Parent>`):

| Tình huống lỗi | Constraint chặn | Hành vi SQL Server |
| :--- | :--- | :--- |
| Dịch vụ thời lượng không chia hết 20 (vd `45p`) | `CK_Services_DurationMultiple20` | Reject (Error 547) |
| Giờ đóng cửa `<=` giờ mở cửa | `CK_Branches_OpenCloseTime` | Reject (Error 547) |
| Nhân sự `BARBER`/`STAFF`/`BRANCH_MANAGER` thiếu `BranchId` | `CK_Users_StaffBranchRequired` | Reject (Error 547) |
| Booking `IN_PROGRESS`/`COMPLETED` có `BarberId IS NULL` | `CK_Bookings_BarberRequiredOnActive` | Reject (Error 547) |
| Giảm giá `> 0` thiếu `DiscountReason`/`DiscountByUserId` hoặc `> Subtotal` | `CK_Bookings_DiscountValid`, `CK_Orders_DiscountValid` | Reject (Error 547) |
| Tồn kho âm (`StockQuantity < 0`) | `CK_BranchInventories_NonNegative` | Reject (Error 547) |
| `Orders.Status` ngoài tập hợp lệ hoặc `COMPLETED` thiếu `StaffUserId` | `CK_Orders_Status`, `CK_Orders_StaffRequiredOnCompleted` | Reject (Error 547) |
| Payment vi phạm Exclusive Arc (`BookingId` XOR `OrderId`) | `CK_Payments_ExclusiveArc` | Reject (Error 547) |
| `ShiftSwapRequests` sai `Status`, tự đổi với chính mình hoặc trùng ca | `CK_ShiftSwapRequests_Status`, `CK_ShiftSwapRequests_DiffUsers`, `CK_ShiftSwapRequests_DiffSchedules` | Reject (Error 547) |
| Trùng ca làm `(UserId, WorkDate, ShiftId)` | `UQ_WorkSchedules_UserDateShift` | Reject (Error 2627) |
| Xóa chi nhánh/dịch vụ/sản phẩm đã có lịch sử giao dịch | `FK_*` (`NO ACTION`) | Reject (Error 547) |
| Chạy lại `01_schema_v4_3.sql` trên DB đã có bảng | SQL Server object check | Fail-fast (Error 2714) |

---

## 7. Acceptance Criteria (BDD)

### Scenario 1: Khởi tạo đủ 29 bảng và 11 indexes trên DB trắng
- **Given** một database SQL Server trắng `PhantomBarberDb` (múi giờ `UTC+7`)
- **When** thực thi `pbs-be/sql/01_schema_v4_3.sql`
- **Then** script hoàn tất với `0` lỗi, có chính xác `29` bảng trong `sys.tables` (gồm `ShiftSwapRequests`), đủ các cột V4.3 trên 7 bảng hiện có, và đầy đủ `11` custom indexes trong `sys.indexes`.

### Scenario 2: Chặn dữ liệu vi phạm ràng buộc nghiệp vụ ngay tại DB
- **Given** `PhantomBarberDb` đã chạy xong `01_schema_v4_3.sql`
- **When** thử chèn: (a) `Services` với `DurationMinutes = 45`; (b) `Bookings` với `Status = 'IN_PROGRESS'` và `BarberId = NULL`; (c) `BranchInventories` với `StockQuantity = -1`; (d) `Payments` với cả `BookingId` và `OrderId` đều `NOT NULL`; (e) `Users` với `Role = 'STAFF'` và `BranchId = NULL`; (f) `Orders` với `Status = 'COMPLETED'` và `StaffUserId = NULL`; (g) `ShiftSwapRequests` với `Status = 'INVALID'` hoặc `RequesterUserId = TargetUserId`
- **Then** tất cả 7 lệnh `INSERT` đều bị SQL Server từ chối bởi đúng `CHECK` constraint tương ứng (Error 547).

### Scenario 3: Seed đủ 27 khóa `PolicySettings`, `CancelReasons` và dữ liệu mẫu dev
- **Given** `PhantomBarberDb` đã có 29 bảng
- **When** thực thi `pbs-be/sql/02_seed_v4_3.sql`
- **Then** `PolicySettings` có đúng `27` dòng khớp tên & giá trị V4.3 §10 (gồm `MAX_COCKTAILS_PER_GUEST=2`, `MAX_LOUNGE_ITEMS_PER_BOOKING=5`, `SLOT_HOLD_MINUTES=5`), `CancelReasons` có cả 2 nhóm `HasViolation = 0` và `HasViolation = 1`, có `2` chi nhánh, `2` ca làm/ngày, dịch vụ chuẩn `20/40/60/80` phút (kèm cờ `HasChemical`), sản phẩm kèm cờ `RequiresAge18`/`IsPreorderable` + tồn kho ban đầu, và `5` tài khoản mẫu băm BCrypt.

### Scenario 4: Chạy lại `02_seed_v4_3.sql` an toàn (Idempotent)
- **Given** `PhantomBarberDb` đã chạy `02_seed_v4_3.sql` lần 1
- **When** thực thi `02_seed_v4_3.sql` lần 2
- **Then** script hoàn tất với `0` lỗi và số lượng dòng trong `PolicySettings` vẫn bằng `27`, không phát sinh bản ghi trùng lặp.

---

## 8. Out of Scope

- Không tạo 7 bảng Lookup Enum tĩnh (`Roles`, `BookingStatuses`, `PaymentPurposes`, `PaymentStatuses`, `InventoryTransactionTypes`, `LeaveStatuses`, `BlogStatuses`).
- Không tạo các bảng ngoài đặc tả 29 bảng: `AuditLogs`, `Promotions`, `Deposits`, `Refunds`, `Reviews`, `LoyaltyPoints`, `StaffMembers`, `BranchManagers`.
- Không tạo Stored Procedure hay Trigger nghiệp vụ phức tạp (logic nghiệp vụ nằm ở tầng Service C# theo `AGENTS.md`).
- Không sửa mã nguồn C# `pbs-be/Pbs.Api` hay Frontend `pbs-fe` (thuộc Phase 1+).

---

## Changelog
- `1.2.0` (2026-12-13): Nâng cấp theo `docs/BUSINESS_SPEC_V4.3.md` — mở rộng 28 → **29 bảng** (thêm `ShiftSwapRequests`), bổ sung cột V4.3 trên `Branches`, `Customers`, `Services`, `Products`, `Bookings`, `Orders`, `OrderItems`, mở rộng 24 → **27 khóa `PolicySettings`** (`MAX_COCKTAILS_PER_GUEST`, `MAX_LOUNGE_ITEMS_PER_BOOKING`, `SLOT_HOLD_MINUTES`), đổi tên script sang `01_schema_v4_3.sql` và `02_seed_v4_3.sql`. Unlock về `DRAFT` để Human duyệt.
- `1.1.0` (2026-12-09): Đồng bộ theo `docs/BUSINESS_SPEC_V4.2.md` — bổ sung `Bookings.RescheduledByUserId` & `Bookings.RescheduledAt`, đổi `Bookings.Source` -> `Bookings.BookingSource`, chuẩn hóa seed `Phantom Barber`.
- `1.0.0` (2026-12-09): Khởi tạo `SPEC.md` đầy đủ 8 thành phần cho `feat-001-db-schema-seed` (Phase 0).

---

## Definition of Done (Spec DoD)
- [x] Khớp 100% `docs/BUSINESS_SPEC_V4.3.md` (29 bảng, 11 indexes, 27 `PolicySettings`).
- [x] Đủ 8 thành phần bắt buộc (Context, Actors, Functional EARS, NFR, Data Model, Error Handling, Acceptance Criteria BDD, Out of Scope).
- [x] Mọi Functional Requirement (`REQ-001`..`REQ-032`) dùng đúng EARS pattern; mỗi `WHEN` có ít nhất 1 `IF ... THEN ...` tương ứng.
- [x] SemVer `1.2.0` và Changelog hợp lệ.
- [ ] `Human Final Review` đạt `APPROVED` để khóa `v1.2.0`.

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-001-db-schema-seed/SPEC.md` (`v1.2.0` — Phase 0 Database Schema & Seed V4.3)
- Recommendation: Human Director duyệt và khóa `SPEC.md` `v1.2.0` cùng `PLAN.md` & `TASKS.md` `v1.2.0` để triển khai `01_schema_v4_3.sql`, `02_seed_v4_3.sql` và cập nhật `scripts/verify-phase0-db.sql`.
- Evidence: `docs/BUSINESS_SPEC_V4.3.md` (§3.7–§3.14, §5–§11), `docs/API_REGISTRY.md` (`v2.1.0`), `.sdd/architecture-profile.md` (`v1.0.0 APPROVED`).
- Risks and assumptions: `Branches` có FK `HandoverByUserId`/`HandoverAckByUserId` trỏ tới `Users` trong khi `Users.BranchId` trỏ tới `Branches` — phải tách 2 FK trên `Branches` thành `ALTER TABLE Branches ADD CONSTRAINT ...` sau khi tạo bảng `Users` để giữ DAG không vòng lặp khi `CREATE TABLE`.
- Required human decision: Human Director xác nhận 29 bảng, 11 indexes, 27 khóa `PolicySettings`, 32 yêu cầu EARS (`REQ-001`..`REQ-032`) và ghi nhận `APPROVED` cho `v1.2.0`.

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt và khóa SPEC.md v1.2.0 (Phase 0: 29 bảng, 11 indexes, 27 PolicySettings, PhantomBarberDb trên .\P1MAN).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T16:18:11+07:00
- Follow-up: Duyệt PLAN.md và TASKS.md v1.2.0 để chạy /add-execute --feature=feat-001-db-schema-seed.