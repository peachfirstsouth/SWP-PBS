# Architecture Profile — Hallo Barber (PBS)

> **Profile Version:** 1.0.0
> **Last Updated:** 2026-12-09
> **Status:** PENDING HUMAN REVIEW

Tài liệu này là nguồn sự thật cho mọi SDD/ADD skill khi sinh `PLAN.md`, `TASKS.md`, và thực thi code. Skill đọc profile này thay vì suy đoán từ văn bản tự do.

---

## 1. Repository Evidence (Bằng chứng Đã Quan sát)

| Nguồn | Quan sát thực tế |
| :--- | :--- |
| `AGENTS.md` (root) | Xác định dự án Hallo Barber (PBS), kiến trúc Modular Monolith 1 project `pbs-be/Pbs.Api` (Feature Slice, cấm MediatR/AutoMapper/Generic Repository), Frontend `pbs-fe` (React + TypeScript + Vite + CSS Modules + TanStack Query), MSSQL 28 bảng (`UTC+7`), triển khai AWS EC2 + Nginx + AWS RDS + Cloudflare. |
| `pbs-be/AGENTS.md` | Xác nhận ràng buộc Backend: 108 REST endpoints + 1 SignalR Hub trong `docs/API_REGISTRY.md`, 28 bảng MSSQL, gắn `// API_ID: <Mã>`. |
| `pbs-fe/AGENTS.md` | Xác nhận ràng buộc Frontend: React + TypeScript + TanStack Query, `withCredentials: true`, `/styles` offline, mọi HTTP call qua `src/api/*.api.ts`. |
| `docs/IMPLEMENTATION_PLAN.md` | Lộ trình 8 Phase (Phase 0 SQL -> Phase 8 Deploy AWS). Ghi nhận stack dự kiến: React 19 + TypeScript + Vite; ASP.NET Core Web API (.NET 8/10); EF Core SqlServer; JWTBearer; BCrypt.Net-Next; `@tanstack/react-query`, `react-router-dom`, `axios`, `@microsoft/signalr`, `lucide-react`, `@mediapipe/tasks-vision`. |
| `docs/BUSINESS_SPEC_V4.2.md`, `docs/API_REGISTRY.md`, `docs/FRONTEND_STANDARDS.md` | Có mặt đầy đủ trong `docs/`. |
| Build manifests & source code | **Chưa tồn tại** (`pbs-be/` chưa có `.sln`/`.csproj`/`sql/`; `pbs-fe/` chưa có `package.json`/`tsconfig.json`; chưa khởi tạo `.git`). |

---

## 2. Technology Bindings

### 2.1. Bindings Đã Chốt bởi Human Director (Chờ Stamp `APPROVED`)

| Hạng mục | Binding Đã Chọn | Trạng thái | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Architecture Style (BE)** | Modular Monolith — 1 project `pbs-be/Pbs.Api` theo Feature Slice | `CONFIRMED BY HUMAN` | Tuân thủ `AGENTS.md`, cấm tách nhiều project Clean Architecture. |
| **Architecture Style (FE)** | Feature-based + 3-file flat page (`<Page>.tsx`, `use<Page>.ts`, `<Page>.module.css`) | `CONFIRMED BY HUMAN` | Tuân thủ `docs/FRONTEND_STANDARDS.md`, cấm Tailwind & animation. |
| **Backend Runtime & Framework** | `.NET 8 LTS` (`net8.0`, SDK `8.0.100`) + ASP.NET Core Web API (`pbs-be/Pbs.Api`) | `CONFIRMED BY HUMAN` | Đã kiểm chứng có sẵn SDK `8.0.100` trên máy local. |
| **Backend Validation** | `DataAnnotations` + manual validation trong `<Module>Service` | `CONFIRMED BY HUMAN` | Lỗi nghiệp vụ ném `BusinessException`. |
| **Backend ORM / Database** | Entity Framework Core (`Microsoft.EntityFrameworkCore.SqlServer`) + Microsoft SQL Server (`UTC+7`) | `CONFIRMED BY HUMAN` | Khớp 1:1 `pbs-be/sql/01_schema_v4_2.sql` (28 bảng, 6 Composite Indexes, 3 Filtered Indexes). |
| **Backend Test & Build Commands** | `xUnit` (`pbs-be/Pbs.Tests`) — `dotnet build` & `dotnet test` (trong `pbs-be`) | `CONFIRMED BY HUMAN` | Áp dụng cho verification gate `ENG-03`. |
| **Realtime** | ASP.NET Core SignalR (`/hubs/reception`) + `@microsoft/signalr` | `CONFIRMED BY HUMAN` | In-memory trên 1 process EC2. |
| **Frontend Runtime & Framework** | Node.js `v24.20.0` / npm `11.19.0` + React 19 + TypeScript + Vite (`pbs-fe`) | `CONFIRMED BY HUMAN` | CSS Modules thuần, TanStack Query, Axios (`withCredentials: true`), React Router. |
| **Frontend Lint / Typecheck / Build** | `ESLint` + `npx tsc --noEmit` + `npm run build` (trong `pbs-fe`) | `CONFIRMED BY HUMAN` | Chưa cài unit test runner FE theo quyết định Human Director. |
| **Offline AI** | `@mediapipe/tasks-vision` (`.task` + `.wasm` trong `pbs-fe/public/mediapipe/`) | `CONFIRMED BY HUMAN` | Chạy 100% ở trình duyệt cho `/styles`. |
| **Version Control (Git)** | `Local-only` (không dùng Git) | `CONFIRMED BY HUMAN` | Làm việc trên máy local; bỏ qua `/git-commit` và `/git-pr`. |

### 2.2. Bindings Chưa Chọn / Chưa Xác nhận

*(Không còn `CONFIGURATION GAP` nào. Mọi binding đã được Human Director xác nhận, chỉ còn bước ghi nhận `Human Final Review: APPROVED` kèm danh tính reviewer.)*

---

## 3. Quy tắc Áp dụng theo Trạng thái Profile

- `/sdd-context` và `/sdd-spec` **được phép** chạy khi profile còn `PENDING HUMAN REVIEW` (giữ đặc tả framework-/ORM-neutral và ghi rõ binding liên quan).
- `/sdd-plan`, `/sdd-tasks`, `/add-execute` và `/sdd-layer-edit` **bị block** cho đến khi Human Director phê duyệt `.sdd/architecture-profile.md` (và điền các binding/verification command cần thiết cho feature).

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: .sdd/architecture-profile.md
- Recommendation: Phê duyệt stack đề xuất khớp với `AGENTS.md` và `docs/IMPLEMENTATION_PLAN.md` (Modular Monolith 1-project Feature Slice ASP.NET Core + EF Core + MSSQL; React 19 + TypeScript + Vite + CSS Modules + TanStack Query), đồng thời chốt các mục `CONFIGURATION GAP` (`.NET 8` vs `.NET 10`, test runner BE/FE, lint/build commands) để mở khóa pha `/sdd-plan` và `/sdd-tasks`.
- Evidence: `AGENTS.md`, `pbs-be/AGENTS.md`, `pbs-fe/AGENTS.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/API_REGISTRY.md`, `docs/BUSINESS_SPEC_V4.2.md`, `docs/FRONTEND_STANDARDS.md`; kiểm tra workspace cho thấy chưa có `.csproj`, `package.json`, hoặc `.git`.
- Risks and assumptions: Khung SDD/ADD mặc định giả định Clean Architecture (`src/{domain,usecase,interface,infra,shared}`) và Node.js/TypeScript, nhưng quy chuẩn Hallo Barber (`AGENTS.md`) cấm tách nhiều project BE và dùng layout `pbs-be/` + `pbs-fe/`. Nếu không chốt rõ trong profile này, các skill sau có thể sinh sai cấu trúc thư mục.
- Alternatives considered: (1) Giữ core-only baseline Node.js/TypeScript + Clean Architecture — loại bỏ vì trái trực tiếp với toàn bộ đặc tả dự án trong `AGENTS.md` và `docs/`. (2) Tự ý chọn `.NET 8`, `xUnit`, `Vitest` — loại bỏ vì vi phạm Architecture Profile Protocol (Agent không tự suy đoán binding chưa được Human xác nhận).
- Required human decision: Human Director xác nhận stack đề xuất, chọn phiên bản .NET SDK, chọn test/lint/build commands cho `pbs-be` và `pbs-fe`, và ghi kết quả bằng `/sdd-review` cho `.sdd/architecture-profile.md`.

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt Architecture Profile v1.0.0: .NET 8 LTS (8.0.100) + ASP.NET Core 1-project Feature Slice + EF Core + MSSQL (UTC+7) + DataAnnotations/manual validation + xUnit (dotnet build, dotnet test); React 19 + TS + Vite + CSS Modules + ESLint + tsc --noEmit + npm run build; Local-only (không dùng Git).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-09T00:33:13+07:00
- Follow-up: Sử dụng profile đã APPROVED này cho mọi pha /sdd-plan, /sdd-tasks và /add-execute.
