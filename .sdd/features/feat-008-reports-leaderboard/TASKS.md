# TASKS.md — `feat-008-reports-leaderboard` (Phase 7: 2-Tier Reports, Barber Retention Rate & Leaderboard)

> **Feature Slug:** `feat-008-reports-leaderboard`
> **Version:** `2.1.0` (Regenerated for V4.3 & API v2.1.0)
> **Spec & Plan Reference:** `SPEC.md` (`v2.1.0 APPROVED & LOCKED`), `PLAN.md` (`v2.1.0 APPROVED`)
> **Status:** `APPROVED`
> **Updated At:** 2026-12-13
> **Maintainability Standard:** Ponytail lite-code (~400 lines/file, smallest complete change, zero unnecessary wrappers, explicit validation/error codes, 1 focused test per non-trivial rule)

---

## Task Breakdown

| Task ID | Title | Owner / Scope | Dependencies | Verification Command | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TASK-001` | Implement BE `Features/Reports/{ReportDtos,ReportService,ReportsController}.cs` (`RPT-01` with 365-day guard, 3 fixed time axes, `Orders.Status == 'COMPLETED'` revenue filter, and `productivity.retentionRate`; `RPT-02` with commission-free `BarberLeaderboardRowDto`) + DI in `Program.cs` | `pbs-be/Pbs.Api/Features/Reports/*`, `Program.cs` | `[]` | `dotnet build pbs-be/Pbs.sln` | `DONE` |
| `TASK-002` | Write focused xUnit tests in `pbs-be/Pbs.Tests/Phase7Tests.cs` (1 small test per non-trivial rule: 366-day guard `400`, 0-JOIN `cashflow` on `PaidAt`, `revenue` `GrossProfit` excluding non-`COMPLETED` orders, `productivity` `StartAt` + `retentionRate` calculation, `RPT-02` commission privacy) | `pbs-be/Pbs.Tests/Phase7Tests.cs` | `[TASK-001]` | `dotnet test pbs-be/Pbs.sln` | `DONE` |
| `TASK-003` | Implement FE `src/types/reports.ts`, `src/api/reports.api.ts` (`// API_ID: RPT-01`, `RPT-02`), and report pages (`/console/dashboard`, `/reports/cashflow`, `/reports/revenue`, `/reports/productivity` with `retentionRate` `%` column + time-axis captions, `/leaderboard`, `/barber/commissions`) + wire `router.tsx` & `Layouts.tsx` (~400 lines/file) | `pbs-fe/src/{types/reports.ts,api/reports.api.ts,features/reports/*,router.tsx,layouts/Layouts.tsx}` | `[TASK-001]` | `npx tsc --noEmit` | `DONE` |
| `TASK-004` | Run full BE + FE verification gate (`dotnet test`, `npm run lint`, `npx tsc --noEmit`, `npm run build`) and record execution evidence in `.sdd/reviews/exec-feat-008-reports-leaderboard.md` | `pbs-be`, `pbs-fe` | `[TASK-002, TASK-003]` | `dotnet test pbs-be/Pbs.sln`; `npm run lint`; `npx tsc --noEmit`; `npm run build` | `DONE` |

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-008-reports-leaderboard/TASKS.md` (`v2.1.0`, `DRAFT`)
- Recommendation: Approve `TASKS.md` `v2.1.0` after locking `SPEC.md` `v2.1.0` and `PLAN.md` `v2.1.0`.
- Evidence: Traces 1:1 to `SPEC.md` (`REQ-001..009`, `AC-01..04`) and `PLAN.md` (`v2.1.0`).
- Risks and assumptions: `ReportService.cs` stays concise (~350–400 lines) with direct EF Core `AsNoTracking()` projections and zero repository wrappers.
- Required human decision: Approve `TASKS.md` (`v2.1.0`) via `/sdd-review` to authorize `/add-execute`.

## Human Final Review
- Status: APPROVED
- Decision: Đã duyệt `TASKS.md` `v2.1.0` (`TASK-001..TASK-004`) cho Phase 7 (`feat-008-reports-leaderboard`).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T23:00:26+07:00
- Follow-up: Thực thi `TASK-001..TASK-004` và ghi biên bản tại `.sdd/reviews/exec-feat-008-reports-leaderboard.md`.
