# TASKS.md — `feat-007-rosters-leaves-blog` (Phase 6: Rosters, Cross-Shift Swaps, Leaves, Blog & Notifications)

> **Feature Slug:** `feat-007-rosters-leaves-blog`
> **Version:** `2.1.0` (Regenerated for V4.3 & API v2.1.0)
> **Spec & Plan Reference:** `SPEC.md` (`v2.1.0 APPROVED & LOCKED`), `PLAN.md` (`v2.1.0 APPROVED`)
> **Status:** `APPROVED`
> **Updated At:** 2026-12-13
> **Maintainability Standard:** Ponytail lite-code (~400 lines/file, smallest complete change, zero unnecessary wrappers, explicit validation/error codes, 1 focused test per non-trivial rule)

---

## Task Breakdown

| Task ID | Title | Owner / Scope | Dependencies | Verification Command | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TASK-001` | Implement BE Rosters (`HR-01` `?view=shifts\|weekly\|schedules`, `HR-02`, `HR-03` `REGISTER\|PUBLISH`) & Cross-Shift Swaps (`HR-01?view=swaps`, `HR-07`, `HR-08` with 3 safety guards + atomic DB Tx) in `Features/Rosters/` (`RosterDtos.cs`, `RosterService.cs`, `ShiftSwapService.cs`, `RostersController.cs`) + DI in `Program.cs` | `pbs-be/Pbs.Api/Features/Rosters/*` | `[]` | `dotnet build pbs-be/Pbs.sln` | `DONE` |
| `TASK-002` | Implement BE Leaves (`HR-04..06` with assigned-booking & capacity guard in DB Tx), 2-Step Blog (`CNT-01..04` with `CAT-05..06` `IMemoryCache` eviction), and Notifications (`CNT-06..07`) + DI in `Program.cs` | `pbs-be/Pbs.Api/Features/{Leaves,Blog,Notifications}/*` | `[TASK-001]` | `dotnet build pbs-be/Pbs.sln` | `DONE` |
| `TASK-003` | Write focused xUnit tests in `pbs-be/Pbs.Tests/Phase6Tests.cs` (1 small test per non-trivial rule: `HR-03` under-min/publish, `HR-07..08` cross-role reject + overlap/lunch/assigned-booking guards + atomic swap, `HR-06` assigned-booking & capacity blocker, `CNT-03..04` cache eviction, `CNT-06..07` isolation) | `pbs-be/Pbs.Tests/Phase6Tests.cs` | `[TASK-001, TASK-002]` | `dotnet test pbs-be/Pbs.sln` | `DONE` |
| `TASK-004` | Implement FE API layer (`types/hr.ts`, `api/hr.api.ts` `HR-01..08`, `api/content.api.ts` `CNT-01..04, CNT-06..07`) & Rosters/Swaps/Leaves pages (`/console/my-shifts`, `/console/rosters`, `/console/my-leaves`, `/console/leaves`) keeping ~400 lines/file | `pbs-fe/src/{types,api,features/rosters,features/leaves}/*` | `[TASK-001, TASK-002]` | `npx tsc --noEmit` | `DONE` |
| `TASK-005` | Implement FE Blog & Notifications pages (`/console/blog/write`, `/console/blog/approval`, `/console/notifications`), wire `router.tsx` & `Layouts.tsx`, and run full BE + FE verification gate | `pbs-fe/src/{features/blog-console,features/notifications,router.tsx,layouts/Layouts.tsx}` | `[TASK-003, TASK-004]` | `dotnet test pbs-be/Pbs.sln`; `npm run lint`; `npx tsc --noEmit`; `npm run build` | `DONE` |

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-007-rosters-leaves-blog/TASKS.md` (`v2.1.0`, `DRAFT`)
- Recommendation: Approve `TASKS.md` `v2.1.0` after locking `SPEC.md` `v2.1.0` and `PLAN.md` `v2.1.0`.
- Evidence: Traces 1:1 to `SPEC.md` (`REQ-001..016`, `AC-01..04`) and `PLAN.md` (`v2.1.0`).
- Risks and assumptions: Each file stays under ~400 lines by separating `ShiftSwapService.cs` from `RosterService.cs` and separating FE hook/JSX/CSS files.
- Required human decision: Approve `TASKS.md` (`v2.1.0`) via `/sdd-review` to authorize `/add-execute`.

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt TASKS.md v2.1.0 và ủy quyền thực thi TASK-001..TASK-005 cho Phase 6.
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T21:41:14+07:00
- Follow-up: Chạy TASK-001..TASK-005 và ghi nhận biên bản nghiệm thu `.sdd/reviews/exec-feat-007-rosters-leaves-blog.md`.
