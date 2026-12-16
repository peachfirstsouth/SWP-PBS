# Context — `feat-008-reports-leaderboard` (Phase 7)

## Scope
Implement 2-tier reporting (Branch Manager vs Admin) and Barber Leaderboard (`RPT-01..06`) per `docs/BUSINESS_SPEC_V4.2.md` §8.1–§8.2, `docs/API_REGISTRY.md` §10, and `docs/FRONTEND_STANDARDS.md` §6.3 & §7.

## Key Constraints
- **0 new SQL tables, 0 new columns** (uses existing `Payments`, `Bookings`, `Orders`, `OrderItems`, `Barbers`, `Users`, `Branches`, `PolicySettings`).
- **3 fixed time-basis rules:**
  - `RPT-02` Cashflow: `Payments.PaidAt` + `Payments.BranchId` (0 JOIN to `Bookings`/`Orders`).
  - `RPT-03` Revenue/COGS: `Bookings.CompletedAt` + `Orders.CreatedAt`.
  - `RPT-04` Barber Productivity & `RPT-06` Leaderboard: `Bookings.StartAt`.
- **Snapshot Commission:** Always sum `Bookings.CommissionAmount` snapshot; never re-multiply percentage.
- **Security:** `RPT-06` Leaderboard MUST omit/null `CommissionAmount` when caller role is `BARBER`; `BRANCH_MANAGER` is strictly scoped to own `BranchId`.
