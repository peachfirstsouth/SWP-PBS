# CONTEXT.md — `feat-002-be-fe-skeleton-auth` (Phase 1: Khung xương BE & FE + Xác thực)

> **Feature Slug:** `feat-002-be-fe-skeleton-auth`
> **Phase Reference:** Phase 1 — `docs/IMPLEMENTATION_PLAN.md`
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED` ngày `2026-12-09T00:33:13+07:00`)
> **API Scope:** `AUTH-01..08`, `ADM-23..24` (`docs/API_REGISTRY.md`)
> **Status:** `DRAFT` (`PENDING HUMAN REVIEW`)
> **Created At:** 2026-12-09

---

## 1. Architecture Profile Preflight

- **Governance & Constraints đã đọc:** `CONSTITUTION.md`, `CLAUDE.md`, `AGENTS.md`, `.sdd/architecture-profile.md` (`v1.0.0 APPROVED`), `.sdd/constraints/{global,business,safety}.md`, `docs/API_REGISTRY.md`, `docs/FRONTEND_STANDARDS.md`.
- **Bindings đã `APPROVED` liên quan feature:**
  - Backend: `.NET 8 LTS` (`net8.0`, SDK `8.0.100`), ASP.NET Core Web API 1-project Feature Slice (`pbs-be/Pbs.Api`), EF Core (`Microsoft.EntityFrameworkCore.SqlServer`), `JwtBearer`, `BCrypt.Net-Next`, `DataAnnotations` + manual validation, `xUnit` (`pbs-be/Pbs.Tests`, `dotnet build`, `dotnet test`).
  - Frontend: Node `v24.20.0`, React 19 + TypeScript + Vite (`pbs-fe`), CSS Modules thuần (cấm Tailwind & animation), TanStack Query, Axios (`withCredentials: true`), React Router, `@microsoft/signalr`, `lucide-react`, `ESLint` + `npx tsc --noEmit` + `npm run build`.
  - Database: `HalloBarberDb` trên SQL Server local `.\P1MAN` (28 bảng đã xác minh `PASS` ở Phase 0).
- **Unknowns / Gaps liên quan trực tiếp feature này:**
  - **Cơ chế gửi OTP ở môi trường local/dev (`AUTH-01`):** Chưa có cấu hình SMS/Email provider (như SpeedSMS/eSMS/SMTP); cần chốt hành vi OTP ở môi trường Development (ví dụ log mã OTP ra console/dev response và bỏ qua/dùng test key cho Cloudflare Turnstile khi `ASPNETCORE_ENVIRONMENT=Development`).
  - **Cổng chạy local (`pbs-be` & `pbs-fe`):** Cần chốt port dev (ví dụ BE `http://localhost:5000`, FE Vite `http://localhost:5173` với proxy `/api/v1` và `/hubs` sang `http://localhost:5000` để Cookie hoạt động cùng origin).

---

## 2. Problem Statement & Desired Behavior

### 2.1. Bài toán nghiệp vụ (Problem)
- Hệ thống đã có Database 28 bảng (`HalloBarberDb` — Phase 0) nhưng chưa có ứng dụng Backend (`pbs-be/Pbs.Api`) và Frontend (`pbs-fe`) để người dùng đăng nhập, đăng ký, quản lý hồ sơ, điều hướng theo phân quyền 6 vai trò và quản trị 24 khóa `PolicySettings`.
- Một bài toán nghiệp vụ quan trọng của Hallo Barber là **khách từng đặt lịch `Guest` hoặc `Walk-in`** (đã có bản ghi `Customers` với `UserId = NULL`, lịch sử cắt, `BarberNote`, hoặc vi phạm `Violations`/`BlockedUntilAt`). Khi số điện thoại đó đăng ký tài khoản `CUSTOMER` mới, hệ thống **bắt buộc phải gộp** vào bản ghi `Customers` cũ (`UserId = NULL -> NewUserId`) để kế thừa toàn bộ lịch sử và không cho phép "tạo tài khoản mới để né khóa vi phạm".

### 2.2. Nỗi đau nếu làm sai (User / Business Pain)
- Không gộp `CustomerId` theo SĐT khi đăng ký → khách né được `BlockedUntilAt`, mất lịch sử cắt & `BarberNote`, mất trạng thái "Khách quen".
- Không chuẩn hóa JSON Response, `CurrentUser.EnsureBranchAccess()`, `PolicyService` (cache 24 khóa) và `GuestCookieHelper` ngay ở Phase 1 → các Phase 2–7 sẽ lặp code, dễ rò rỉ dữ liệu liên chi nhánh hoặc sai cấu hình.
- Frontend không bật `withCredentials: true` hoặc thiếu auto-refresh JWT trên `401` → `Guest` mất phiên khi F5 và nhân sự bị văng khỏi màn `Reception` khi token hết hạn.

### 2.3. Hành vi mong muốn (Desired Behavior)
- Backend `pbs-be/Pbs.Api` khởi chạy sạch trên `.NET 8`, ánh xạ 1:1 28 Entity tới `HalloBarberDb`, cung cấp đầy đủ `AUTH-01..08` và `ADM-23..24` đúng chuẩn `{ success, data, error }` và comment `// API_ID:`.
- Hỗ trợ đăng nhập cả 5 tài khoản mẫu (`ADMIN`, `BRANCH_MANAGER`, `STAFF`, `BARBER`, `CUSTOMER`), khóa tạm 5 phút sau 5 lần sai mật khẩu, làm mới `accessToken` bằng `refreshToken` trong `AuthTokens`, thu hồi khi logout, và đăng ký có OTP + gộp `Customers` theo SĐT trong DB Transaction.
- `ADMIN` xem và cập nhật giá trị 24 khóa `PolicySettings` (`ADM-23..24`), tự động xóa cache `IMemoryCache` ngay khi lưu.
- Frontend `pbs-fe` khởi chạy bằng Vite, tách 3 tầng phẳng (`*.tsx`, `use*.ts`, `*.module.css`), không Tailwind/animation, có đủ 3 layout (`PublicLayout`, `AccountLayout`, `ConsoleLayout` menu động theo role) và màn hình Auth, Profile, Admin Policies.

---

## 3. Domain Glossary & Entities / Scope

- **API Scope (10 endpoints khóa cứng trong `docs/API_REGISTRY.md`):**
  - `AUTH-01`: `POST /api/v1/auth/otp/send` (`Public`) — Gửi OTP đăng ký / quên mật khẩu (Turnstile + cooldown 60s + tối đa 5 OTP/ngày/SĐT & IP).
  - `AUTH-02`: `POST /api/v1/auth/register` (`Public`) — Đăng ký `CUSTOMER` (xác thực OTP) + gộp `Customers (UserId = NULL -> NewUserId)` theo SĐT.
  - `AUTH-03`: `POST /api/v1/auth/login` (`Public`) — Đăng nhập SĐT/Email + mật khẩu (sai 5 lần khóa 5 phút) → `accessToken`, `refreshToken`, user info.
  - `AUTH-04`: `POST /api/v1/auth/refresh` (`Public`) — Cấp lại `accessToken` mới từ `refreshToken` hợp lệ trong `AuthTokens`.
  - `AUTH-05`: `POST /api/v1/auth/logout` (`Auth`) — Thu hồi `refreshToken` trong `AuthTokens`.
  - `AUTH-06`: `POST /api/v1/auth/password/reset` (`Public`) — Đặt lại mật khẩu mới bằng OTP hợp lệ.
  - `AUTH-07`: `GET /api/v1/auth/me` (`Auth`) — Hồ sơ cá nhân (với `CUSTOMER`: kèm số vi phạm chưa miễn 90 ngày, `BlockedUntilAt`, cờ `isRegularCustomer`).
  - `AUTH-08`: `PUT /api/v1/auth/me` (`Auth`) — Cập nhật họ tên, ảnh đại diện hoặc đổi mật khẩu của chính mình.
  - `ADM-23`: `GET /api/v1/admin/policies` (`ADMIN`) — Lấy 24 khóa `PolicySettings` kèm mô tả.
  - `ADM-24`: `PUT /api/v1/admin/policies` (`ADMIN`) — Cập nhật giá trị trong 24 khóa chuẩn, xóa `IMemoryCache` ngay lập tức.
- **Thuật ngữ nghiệp vụ:**
  - `isRegularCustomer`: Khách quen (`CompletedBookingCount >= 1`).
  - `AccessToken` / `RefreshToken`: JWT Bearer (chứa `UserId`, `Role`, `BranchId`) + refresh token hash lưu bảng `AuthTokens`.
  - `GuestAccessToken` (`pbs_guest_token`): HttpOnly Signed Cookie ký bằng ASP.NET Core Data Protection (dùng từ Phase 3, xây sẵn `GuestCookieHelper.cs` ở Phase 1).

---

## 4. Stakeholders, Decision Maker & Constraints

- **Decision Maker:** `Nam, Human Director`.
- **Stakeholders:** Tất cả 6 vai trò (`GUEST`, `CUSTOMER`, `BARBER`, `STAFF`, `BRANCH_MANAGER`, `ADMIN`).
- **Constraints bắt buộc:**
  - Backend: 1 project `pbs-be/Pbs.Api` + 1 test project `pbs-be/Pbs.Tests` (`xUnit`); không MediatR, không AutoMapper, không Generic Repository; Controller mỏng; map DTO tường minh; mỗi Action gắn `// API_ID:`.
  - Frontend: CSS Modules thuần (`tokens.css` + `*.module.css`), không Tailwind, không inline `style={{...}}`, không `transition`/`@keyframes`/animation; mọi HTTP call đi qua `src/api/*.api.ts` gắn `// API_ID:`; `withCredentials: true`.
  - Security: Không hardcode JWT secret production trong code (dùng `appsettings.Development.json` cho dev); mật khẩu băm BCrypt; ép lọc `BranchId` từ JWT claims.
  - Scope: Chỉ làm đúng Phase 1 (`AUTH-01..08`, `ADM-23..24`, khung BE/FE, 3 layouts); không làm CRUD chi nhánh/dịch vụ/sản phẩm (`/styles`, `CAT-*`, `ADM-01..22` thuộc Phase 2).

---

## 5. Open Questions & Transparent Assumptions

1. **OTP & Cloudflare Turnstile ở môi trường local/dev (`AUTH-01`, `AUTH-02`, `AUTH-06`):**
   - *Assumption đề xuất:* Khi chạy ở môi trường `Development`, hệ thống vẫn lưu OTP hash + kiểm tra cooldown 60s & giới hạn 5 OTP/ngày vào `AuthTokens` đầy đủ như thật, đồng thời ghi mã OTP ra log server (và chấp nhận bypass Turnstile khi chưa cấu hình `Turnstile:SecretKey` ở dev) để test end-to-end dễ dàng trên máy local.
2. **Port chạy local & Vite proxy:**
   - *Assumption đề xuất:* Backend `Pbs.Api` chạy tại `http://localhost:5000`, Frontend Vite chạy tại `http://localhost:5173` và proxy `/api/v1` + `/hubs` sang `http://localhost:5000` (giúp Cookie `SameSite=Lax` chạy cùng origin không lỗi CORS).
3. **Đồng bộ BCrypt hash tài khoản seed Phase 0:**
   - *Assumption đề xuất:* Sau khi cài `BCrypt.Net-Next` trong `Pbs.Api`, cập nhật lại `@DevPasswordHash` chuẩn cho `Admin@123` trong `02_seed_v4_2.sql` và DB `HalloBarberDb` để 5 tài khoản mẫu đăng nhập thành công ngay qua `AUTH-03`.

---

## 6. Definition of Done (Context DoD)

- [x] Hiểu đúng bài toán Phase 1 (khung xương BE/FE, Auth 8 API + Policies 2 API, 3 layouts).
- [x] Domain glossary & API Scope khớp 100% `docs/API_REGISTRY.md` và `docs/FRONTEND_STANDARDS.md`.
- [x] Ràng buộc kỹ thuật, bảo mật và phạm vi đã ghi rõ.
- [x] Decision Maker (`Nam, Human Director`) và Stakeholders rõ ràng.
- [x] 3 câu hỏi mở đã có assumption minh bạch.

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-002-be-fe-skeleton-auth/CONTEXT.md` (Pha 0 SDD cho Phase 1 — BE/FE Skeleton + Auth + Policies)
- Recommendation: Human Director xác nhận 3 giả định ở Mục 5 (OTP dev log + Turnstile dev bypass, port BE `5000` / FE `5173` có Vite proxy, và cập nhật BCrypt hash chuẩn cho 5 tài khoản mẫu `Admin@123`) và phê duyệt `CONTEXT.md` để chuyển sang `/sdd-spec --feature=feat-002-be-fe-skeleton-auth`. (Đồng thời có thể duyệt luôn nghiệm thu Phase 0 tại `.sdd/reviews/exec-feat-001-db-schema-seed.md`.)
- Evidence: `docs/IMPLEMENTATION_PLAN.md` (Phase 1), `docs/API_REGISTRY.md` (`AUTH-01..08`, `ADM-23..24`), `docs/FRONTEND_STANDARDS.md`, `.sdd/architecture-profile.md` (`v1.0.0 APPROVED`), `pbs-be/sql/01_schema_v4_2.sql`.
- Risks and assumptions: Bypass Turnstile và log OTP chỉ bật khi `ASPNETCORE_ENVIRONMENT=Development`; Production bắt buộc cấu hình secret thật và SMS/Email provider.
- Alternatives considered: (1) Tách Phase 1 thành 2 feature riêng (BE Skeleton + FE Skeleton) — loại bỏ vì `AUTH-01..08` và 3 layouts cần kiểm thử đồng bộ BE-FE ngay trong Phase 1 theo `docs/IMPLEMENTATION_PLAN.md`.
- Required human decision: Human Director xác nhận 3 assumption ở Mục 5 và ghi nhận `APPROVED` cho `CONTEXT.md` (và tùy chọn nghiệm thu Phase 0 `exec-feat-001-db-schema-seed.md`) để chuyển sang `/sdd-spec --feature=feat-002-be-fe-skeleton-auth`.

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt CONTEXT.md cho Phase 1 (feat-002-be-fe-skeleton-auth) cùng 3 giả định dev (OTP log + Turnstile dev bypass, BE port 5000 / FE Vite port 5173 có proxy, đồng bộ BCrypt hash Admin@123).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-09T00:56:13+07:00
- Follow-up: /sdd-spec --feature=feat-002-be-fe-skeleton-auth
