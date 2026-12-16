# CONTEXT.md — `feat-004-online-booking` (Phase 3: Online Booking, 20m Pre-slotting & Guest/Customer Tiers)

> **Feature Slug:** `feat-004-online-booking`
> **Phase Reference:** Phase 3 — `docs/IMPLEMENTATION_PLAN.md`
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED` on `2026-12-09T00:33:13+07:00`)
> **API Scope:** `BOOK-01..10` (`docs/API_REGISTRY.md`)
> **Status:** `APPROVED`
> **Created At:** 2026-12-09

---

## 1. Architecture Profile Preflight

- **Governance & Constraints reviewed:** `CONSTITUTION.md`, `AGENTS.md`, `.sdd/architecture-profile.md` (`v1.0.0 APPROVED`), `.sdd/constraints/{global,business,safety}.md`, `docs/BUSINESS_SPEC_V4.2.md` (§3.1–§3.3, §3.7, §4.1, §10, §11), `docs/API_REGISTRY.md` (`BOOK-01..10`), `docs/FRONTEND_STANDARDS.md`.
- **Approved bindings applied:**
  - Backend: `.NET 8 LTS` (`net8.0`), single-project Modular Monolith Feature Slice (`pbs-be/Pbs.Api`), EF Core (`Microsoft.EntityFrameworkCore.SqlServer`), `IMemoryCache`, `GuestCookieHelper` (ASP.NET Core Data Protection HttpOnly cookie `pbs_guest_token`), `PolicyService` (24 cached keys), `xUnit` (`pbs-be/Pbs.Tests`).
  - Frontend: React 19 + TypeScript + Vite (`pbs-fe`), pure CSS Modules ("The Dark Room"), TanStack Query, Axios (`withCredentials: true`), `ponytail` (~400 lines/file).
  - Database: Existing `HalloBarberDb` (28 tables; `Bookings`, `BookingServices`, `Customers`, `Violations`, `CancelReasons`, `Branches`, `BranchClosures`, `Shifts`, `WorkSchedules`, `Barbers`, `BarberServices`, `Services`).

---

## 2. Problem Statement & Desired Behavior

### 2.1. Business Problem
- Customers and guests currently can browse branches, services, barbers, and `/styles`, but cannot calculate available 20-minute slots, book appointments online (solo or 1–3 person group), look up or cancel guest bookings via HttpOnly Cookie / `/lookup`, or manage their own bookings (re-book, reschedule, cancel) in `/account/bookings`.
- Because Hallo Barber charges **zero booking deposits**, the online booking core must simultaneously prevent schedule fragmentation (dead 20-minute gaps), prevent bot/DDoS spam on guest bookings, enforce tiered privileges (`Guest` vs new `Customer` vs regular `Customer`), and deter no-shows/late cancels via the 90-day violation & 30-day online-booking lockout policy.

### 2.2. Business / User Pain if Implemented Incorrectly
- Exposing every 20-minute grid mark freely creates unbookable 20-minute dead gaps around 40-minute standard haircuts, destroying barber utilization.
- Allowing `Guest` to hard-lock `MASTER` barbers or >60-minute chemical combos without login enables zero-cost competitor sabotage.
- Failing to isolate `Bookings.BarberNote` on `BOOK-03`, `BOOK-04`, `BOOK-07`, `BOOK-08` leaks internal barber notes to customers.
- Failing to check overlap & capacity inside a DB Transaction allows double-booking the same barber or exceeding branch chair capacity under concurrent requests.

### 2.3. Desired Behavior
- **20-Minute Pre-slotting & Anti-Fragmentation (`BOOK-01`):** Computes `:00 / :20 / :40` availability intersecting `[OpenTime, CloseTime]`, `BranchClosures`, `Shifts`/`WorkSchedules`, `BarberServices`, active bookings (`CONFIRMED`/`CHECKED_IN`/`IN_PROGRESS`), and `MIN_SLOT_GAP_MINUTES = 40` (with 20-minute single-service exception), dynamically recalculating when services or group size (`1–3`) change.
- **Guest Flow (`BOOK-02..05`):** Turnstile + Honeypot + Rate Limit (`3/15m`, `5/day` per IP/Fingerprint) + `<= 60m` + no `MASTER` + max `1` open booking/group per phone → creates `N` `Bookings` rows sharing `GroupCode` in `PENDING_CONFIRMATION` (Soft Lock), sets `pbs_guest_token` HttpOnly cookie, supports F5 banner (`BOOK-03`), `/lookup` (`BOOK-04`), and self-cancel (`BOOK-05`).
- **Customer Flow (`BOOK-06..10`):** Full access to `MASTER` and `> 60m` services; enforces `BlockedUntilAt`, no overlapping `CustomerId` bookings, open limits (`1` new customer; `2/day` & `3/chain` regular customer); regular customers enter `CONFIRMED` (Hard Lock) directly when `REQUIRE_CONFIRM_FOR_CUSTOMERS = false`; supports `MyBookings` + 1-tap `Re-book` (`BOOK-07..08`), reschedule (`>= 120m`, `<= 2` times, same branch, `BOOK-09`), and self-cancel with automatic `LateCancel`/`AbuseCancel` violation recording and 30-day lockout (`BOOK-10`).

---

## 3. Domain Glossary & Scope

- **API Scope (10 registered endpoints in `docs/API_REGISTRY.md`):** `BOOK-01`..`BOOK-10`.
- **Key Terms:**
  - `Pre-slotting`: Locking intermediate 20m ticks so neither leading nor trailing gap around `[StartAt, EndAt)` is `< MIN_SLOT_GAP_MINUTES (40m)` unless `0` (exception: `D = 20m` may fill an existing exact 20m gap).
  - `Soft Lock` (`PENDING_CONFIRMATION`) vs `Hard Lock` (`CONFIRMED`): Soft Lock awaits Reception confirmation and does not exclusively block Hard Lock capacity until confirmed; Hard Lock occupies capacity immediately.
  - `GroupCode`: Shared group code (`GRP-YYYYMMDD-XXXX`) linking `N` (`1–3`) independent `Bookings` rows.
  - `Regular Customer`: `Customers.CompletedBookingCount >= 1` and `0` unexcused violations in `VIOLATION_WINDOW_DAYS (90d)`.

---

## 4. Stakeholders, Decision Maker & Constraints

- **Decision Maker:** `Nam, Human Director`.
- **Stakeholders:** `GUEST`, `CUSTOMER` (new & regular), and downstream `STAFF`/`BARBER` (Phase 4 Reception).
- **Hard Constraints:**
  - Zero unregistered APIs; every BE action & FE API function annotated with `// API_ID: BOOK-01..10`.
  - Zero new SQL tables or columns; `Bookings.BarberNote` MUST NEVER appear in any `BOOK-*` DTO.
  - `SlotCalculator.cs` separated cleanly inside `Features/Bookings/` so no service exceeds ~400 lines.
  - Booking creation (`BOOK-02`, `BOOK-06`), reschedule (`BOOK-09`), and cancel (`BOOK-05`, `BOOK-10`) execute inside DB Transactions.

---

## 5. Open Questions & Transparent Assumptions

1. **Schedule Fallback Before Phase 6 (`WorkSchedules`):** If a branch has published `WorkSchedules` on the requested `date`, use `WorkSchedules` strictly; if the branch has `0` `WorkSchedules` rows on that `date`, fall back to all active `Shifts` (clipped to `[Branch.OpenTime, Branch.CloseTime]`) for all active working barbers in that branch.
2. **Guest Rate Limit & Turnstile in Dev (`BOOK-02`, `BOOK-04`):** Store sliding-window counters (`3/15m`, `5/day` per IP and per `X-Device-Fingerprint`) in `IMemoryCache`; reject non-empty honeypot field; validate Turnstile (dev bypass only when `Turnstile:SecretKey` is empty in `Development`).
3. **SignalR Hookup (`BOOK-02`):** Phase 3 completes `BOOK-02` cleanly without `ReceptionHub`; Phase 4 (`HUB-01`) adds `PendingBookingCreated` broadcast.
4. **Per-Seat Reschedule/Cancel (`BOOK-05`, `BOOK-09`, `BOOK-10`):** Operate independently on the specified `bookingId`; `BOOK-03` and `BOOK-04` return all bookings sharing the matched `GuestAccessToken` / `GroupCode`.

---

## 6. Definition of Done (Context DoD)

- [x] Core booking, pre-slotting, anti-spam, and violation-lockout problems clearly stated.
- [x] Domain glossary and 10-endpoint API scope match `docs/API_REGISTRY.md` 100%.
- [x] Security, concurrency, and `BarberNote` isolation constraints documented.
- [x] Decision Maker (`Nam, Human Director`) identified and 4 open assumptions surfaced.

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-004-online-booking/CONTEXT.md` (SDD Phase 0 for Phase 3 — Online Booking)
- Recommendation: Approve `CONTEXT.md` together with `SPEC.md` (`v1.0.0`) and the 4 transparent assumptions in Section 5 to proceed to `/sdd-plan --feature=feat-004-online-booking`.
- Evidence: `docs/BUSINESS_SPEC_V4.2.md` (§3.1–§3.3, §3.7, §4.1, §10), `docs/API_REGISTRY.md` (`BOOK-01..10`), `docs/FRONTEND_STANDARDS.md`, `.sdd/architecture-profile.md` (`v1.0.0 APPROVED`).
- Risks and assumptions: WorkSchedules fallback ensures `/book` is immediately testable in Phase 3 while automatically yielding to published rosters in Phase 6.
- Alternatives considered: Seeding fake `WorkSchedules` rows for 14 rolling days — rejected because static seed dates expire quickly.
- Required human decision: Confirm the 4 assumptions and approve `CONTEXT.md` + `SPEC.md` to unlock `/sdd-plan --feature=feat-004-online-booking`.

## Human Final Review
- Status: APPROVED
- Decision: Approved CONTEXT.md for Phase 3 (feat-004-online-booking) including all 4 assumptions (WorkSchedules fallback before Phase 6, IMemoryCache guest rate limit + Dev Turnstile bypass, Phase 4 SignalR hookup, per-seat reschedule/cancel).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-09T02:33:45+07:00
- Follow-up: Lock SPEC.md and generate PLAN.md (/sdd-plan --feature=feat-004-online-booking).
