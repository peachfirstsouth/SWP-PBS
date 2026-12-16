# PLAN.md — `feat-008-reports-leaderboard` (Phase 7: 2-Tier Reports, Barber Retention Rate & Leaderboard)

> **Feature Slug:** `feat-008-reports-leaderboard`
> **Spec Reference:** `.sdd/features/feat-008-reports-leaderboard/SPEC.md` (`v2.1.0` — `APPROVED & LOCKED`)
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED`)
> **Status:** `APPROVED`
> **Updated At:** 2026-12-13
> **Downstream Impact:** `TASKS.md` has been regenerated as `v2.1.0 DRAFT (PENDING HUMAN REVIEW)` aligned with `BUSINESS_SPEC_V4.3.md`, `API_REGISTRY.md` `v2.1.0`, and Ponytail lite-code maintainability.

---

## 1. Architecture Profile, Ponytail Standards & Verified Commands

- **BE:** `.NET 8 LTS` (`pbs-be/Pbs.Api`), EF Core (`AsNoTracking()`, server-side SQL aggregation, 0-JOIN `Payments` query for `cashflow`), Response Compression (Gzip/Brotli), `PolicyService`, `xUnit` (`Pbs.Tests/Phase7Tests.cs` — 1 focused test per non-trivial rule).
- **FE:** React 19 + TypeScript + Vite (`pbs-fe`), pure CSS Modules ("The Dark Room", `lining-nums tabular-nums`), TanStack Query, **Ponytail** (~400 lines/file, smallest complete change, zero unnecessary wrappers/abstractions, explicit validation & error handling).
- **DB:** Existing `HalloBarberDb` (Phase 0 `feat-001` v2.1.0 — 29 tables, 27 `PolicySettings`, zero schema changes in Phase 7).
- **Verified Commands (`ENG-03`):** `dotnet build pbs-be/Pbs.sln`, `dotnet test pbs-be/Pbs.sln`, `npm run lint`, `npx tsc --noEmit`, `npm run build` (`pbs-fe`).

---

## 2. Components & Exact File Paths (API v2.1.0 — Ponytail ~400 lines/file)

| Component | Layer / Role | Responsibility | File Path |
| :--- | :--- | :--- | :--- |
| Reports DTOs | BE Feature Slice | Flat DTO records for `RPT-01` (`dashboard`, `cashflow`, `revenue`, `productivity` with `retentionRate`/`uniqueCustomers`/`returningCustomers`, `ManagementLeaderboardRowDto`) & `RPT-02` (`BarberCommissionsDto`, commission-free `BarberLeaderboardRowDto`) | `pbs-be/Pbs.Api/Features/Reports/ReportDtos.cs` |
| Reports Service | BE Feature Slice | `GetManagementReportAsync` (`RPT-01`) & `GetBarberReportAsync` (`RPT-02`), 365-day date range guard, 3 fixed time axes, `Orders.Status == 'COMPLETED'` revenue filter, `retentionRate` aggregation, branch isolation | `pbs-be/Pbs.Api/Features/Reports/ReportService.cs` |
| Reports Controller | BE Feature Slice | Thin controller with `// API_ID: RPT-01` (`[Authorize(Roles = "BRANCH_MANAGER,ADMIN")]`) & `// API_ID: RPT-02` (`[Authorize(Roles = "BARBER")]`) | `pbs-be/Pbs.Api/Features/Reports/ReportsController.cs` |
| Host DI & Tests | BE Host + xUnit | Register `ReportService` in `Program.cs`; `Phase7Tests.cs` (`AC-01..AC-04`) | `pbs-be/Pbs.Api/Program.cs`<br>`pbs-be/Pbs.Tests/Phase7Tests.cs` |
| FE API Layer | FE API Boundary | Types + `reportsApi` (`// API_ID: RPT-01`, `RPT-02`) | `pbs-fe/src/types/reports.ts`<br>`pbs-fe/src/api/reports.api.ts` |
| FE Report Pages | FE Feature UI + Nav | `/console/dashboard`, `/console/reports/cashflow`, `/console/reports/revenue`, `/console/reports/productivity` (with `retentionRate` `%` column + time-axis caption), `/console/leaderboard`, `/console/barber/commissions` (~400 lines/file) | `pbs-fe/src/features/reports/DashboardPage.tsx`<br>`pbs-fe/src/features/reports/ReportsPages.tsx`<br>`pbs-fe/src/features/reports/LeaderboardAndCommissionsPages.tsx`<br>`pbs-fe/src/features/reports/ReportsPages.module.css`<br>`pbs-fe/src/router.tsx`<br>`pbs-fe/src/layouts/Layouts.tsx` |

---

## 3. Data Flows (API v2.1.0)

```text
BM / ADMIN -> GET /api/v1/reports/management?type=...&from=&to=&branchId= (RPT-01)
  ├── Validate from <= to & (to - from) <= 365 days & BranchId scope (BM forced to JWT BranchId)
  ├── dashboard    -> Today/Week/Month KPIs (AsNoTracking)
  ├── cashflow     -> Payments filtered by PaidAt & BranchId (0 JOIN)
  ├── revenue      -> Bookings(CompletedAt) + Orders(CreatedAt, Status=COMPLETED) + COGS(OrderItems.UnitCost) + Vouchers
  ├── productivity -> Bookings(StartAt, COMPLETED) + snapshot CommissionAmount + retentionRate (% distinct customers booking same Barber >= 2 times)
  └── leaderboard  -> Bookings(StartAt, COMPLETED) vs BARBER_MONTHLY_KPI_BOOKINGS + CommissionAmount

BARBER -> GET /api/v1/reports/barber?type=...&from=&to= (RPT-02)
  ├── Validate from <= to & (to - from) <= 365 days
  ├── commissions -> Own COMPLETED Bookings + snapshot CommissionAmount
  └── leaderboard -> COMPLETED count & % KPI via commission-free BarberLeaderboardRowDto
```

---

## 4. Risks & Mitigations

| # | Risk Category | Risk Description | Mitigation |
| :--- | :--- | :--- | :--- |
| 1 | **Commission Leakage** | Barber leaderboard accidentally exposes peers' `CommissionAmount`. | Use dedicated `BarberLeaderboardRowDto` with zero commission properties on `RPT-02`; assert in `Phase7Tests.cs`. |
| 2 | **Unbounded Report Query** | Multi-year date range causes full-table scan / high memory usage. | Enforce `<= 365` days validation at the start of `ReportService` (`400 VALIDATION_ERROR`) and aggregate in SQL (`AsNoTracking()`). |
| 3 | **Time-Axis & Pre-Order Drift** | Cashflow/productivity filters on wrong timestamp, or `PREORDER_PENDING`/`CANCELLED` `Orders` inflate POS revenue. | Pin 3 distinct query helpers to `Payments.PaidAt`, `Bookings.CompletedAt`/`Orders.CreatedAt` (`Orders.Status == 'COMPLETED'`), and `Bookings.StartAt`; assert `retentionRate` math in `Phase7Tests.cs`. |

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-008-reports-leaderboard/PLAN.md` (`v2.1.0`, `DRAFT`)
- Recommendation: Approve `PLAN.md` `v2.1.0` alongside `SPEC.md` `v2.1.0` and `TASKS.md` `v2.1.0`.
- Evidence: `.sdd/features/feat-008-reports-leaderboard/SPEC.md` (`v2.1.0 DRAFT`), `docs/API_REGISTRY.md` (`v2.1.0` — `RPT-01..02`).
- Risks and assumptions: Separate DTOs + 365-day guard + `Orders.Status == 'COMPLETED'` filter prevent leakage, runaway queries, and revenue inflation.
- Required human decision: Approve `PLAN.md` (`v2.1.0`) via `/sdd-review`.

## Human Final Review
- Status: APPROVED
- Decision: Đã duyệt `PLAN.md` `v2.1.0` cho Phase 7 (`feat-008-reports-leaderboard`).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T23:00:26+07:00
- Follow-up: Duyệt `TASKS.md` `v2.1.0` và thực thi `TASK-001..TASK-004`.
