# Shared Context — Hallo Barber (PBS)

## 1. Nguồn Sự Thật Duy Nhất (Thứ tự Ưu tiên)

1. `docs/BUSINESS_SPEC_V4.3.md` — Đặc tả nghiệp vụ đầy đủ (nâng cấp từ V4.2).
2. `docs/API_REGISTRY.md` — Danh mục khóa cứng **v2.1.0: 68 REST Endpoints + 1 SignalR Hub (`/hubs/reception`)**.
3. `docs/FRONTEND_STANDARDS.md` — Quy chuẩn CSS Modules thuần ("The Dark Room", `ponytail` ~400 dòng/file), bản đồ route <-> `API_ID` v2.1.0.
4. `docs/IMPLEMENTATION_PLAN.md` — Lộ trình 8 Phase (Phase 0 -> Phase 8).

## 2. Hợp đồng Nghiệp vụ & Hiệu năng Cốt lõi (v2.1.0 — V4.3)

- **Database (Phase 0 `v1.2.0`):** **29 bảng SQL Server** (28 bảng V4.2 + 1 bảng mới `ShiftSwapRequests` + mở rộng cột trên `Branches`, `Customers`, `Services`, `Products`, `Bookings`, `Orders`/`OrderItems`), 6 Composite Indexes, 3 Filtered Indexes, múi giờ `UTC+7` (`SE Asia Standard Time`).
- **Cấu hình động:** **27 khóa `PolicySettings`** (24 khóa V4.2 + `MAX_COCKTAILS_PER_GUEST`, `MAX_LOUNGE_ITEMS_PER_BOOKING`, `SLOT_HOLD_MINUTES`; cache bằng `IMemoryCache`).
- **6 vai trò:** `GUEST`, `CUSTOMER`, `BARBER`, `STAFF`, `BRANCH_MANAGER`, `ADMIN`.
- **7 trạng thái `Bookings.Status`:** Chỉ sử dụng đúng 7 trạng thái trong `docs/BUSINESS_SPEC_V4.3.md`; cấm tự thêm trạng thái mới.
- **Chuẩn JSON Response:**
  - Thành công: `{ "success": true, "data": ..., "meta"?: { "page", "pageSize", "total" } }`
  - Thất bại: `{ "success": false, "error": { "code": "UPPER_SNAKE_CASE", "message": "Thông báo tiếng Việt" } }`
- **Thuật ngữ bắt buộc dùng nhất quán:** `GroupCode`, `GuestAccessToken`, `BarberNote`, `CommissionAmount`, `StockQuantity`, `BlockedUntilAt`.
- **4 Chuẩn Hiệu năng & Resilience bắt buộc (API v2.1.0):**
  1. **Rate Limiting (`AddRateLimiter` + Nginx `limit_req`):** Chặn spam trên `BOOK-01`, `BOOK-02` (Guest), `BOOK-04`, `BOOK-06`, `AUTH-01`, `AUTH-03` và public APIs (`429 RATE_LIMITED`).
  2. **Response Compression (Brotli/Gzip):** Bật nén JSON cho `/api/v1/*` trên ASP.NET Core và Nginx.
  3. **Public Catalog Caching:** `CAT-01..02` & `CAT-05..06` dùng `IMemoryCache` + HTTP `Cache-Control`, evict ngay khi cập nhật qua `ADM-*` hoặc `CNT-03`/`CNT-04`.
  4. **HttpClient Hard Timeout (`15s`):** Named `HttpClient` (`"Turnstile"`, `"PayOS"`) timeout `15s`, cấm gọi HTTP ngoài bên trong DB Transaction.

## 3. Liên kết Governance

- `CONSTITUTION.md` — Hiến pháp kỹ thuật 3 tầng (sửa qua `/sdd-rfc`).
- `AGENTS.md` — Quy chuẩn Hallo Barber + Quản trị SDD/ADD 8 mục.
- `CLAUDE.md` — Tóm tắt ngữ cảnh, kiến trúc và bài học kinh nghiệm.
- `.sdd/architecture-profile.md` — Binding công nghệ (`v1.0.0`, `APPROVED`) và verification commands.
