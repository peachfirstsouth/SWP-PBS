# SOFTWARE TEST PLAN — PHANTOM BARBER SHOP (PBS)

- **Project Name:** Phantom Barber Shop (PBS)
- **Project Code:** SWP391
- **Document Code:** SWP391_TP_v2.0
- **Version:** 2.0
- **Issue Date:** 05/12/2026
- **Scope:** Integration Testing (`PBS_Integration_Test.xlsx` — 60 TCs) & System Testing (`PBS_System_Test.xlsx` — 200 TCs)
- **Prepared by:** Phantom Barber Team (ManhNT, BinhTXG, MinhNT, NamDN, ThanhDT)
- **Reviewer / Approver:** NamDN (Team Lead)

---

## 1. Introduction

### 1.1 Purpose
This Test Plan defines the test strategy, scope, traceability, environment, test levels (Integration Test and System Test), entry/exit criteria, schedule, roles, and risk mitigations for **Phantom Barber Shop (PBS V4.3)** — a multi-branch barbershop booking, lounge pre-order, realtime reception dispatch, retail POS, inventory, workforce scheduling, payroll, and client-side AI hairstyle recommendation platform.

### 1.2 Reference Documents (Single Source of Truth)
| Document | Path / Version | Role in Testing |
|---|---|---|
| Software Requirements Specification (SRS) | `docs/srs/SRS_PBS.docx` & `00-baseline-traceability.md` | Locks 11 Business Flows (`BF-01..11`), 50 Use Cases (`UC-01..50`), 49 Screens (`SCR-01..49`), 32 Entities, 3 Jobs (`JOB-01..03`), 4 External APIs (`EXT-01..04`), 46 DBR, 28 GBR, 40 MSG. |
| Software Design Specification (SDS) | `docs/sds/PBS_SDS_Final.docx` | Defines Feature Slice Modular Monolith (`Pbs.Api`), 6 ERD Zones A–F (32 tables, 13 custom indexes), SignalR Hub (`HUB-01`), `IMemoryCache`, `MinuteCronWorker`. |
| Business Specification V4.3 | `docs/BUSINESS_SPEC_V4.3.md` | Authoritative business rules, 6 roles, 7 booking states, 21 `PolicySettings`. |
| API Registry | `docs/API_REGISTRY.md` (`v2.4.0`) | Strict whitelist of **73 REST Endpoints + 1 SignalR Hub (`/hubs/reception`)**. |
| Team Linear Script & Split | `docs/team-roadmap/PBS_Team_Work_Split_5_Members_NEW.xlsx` | 5-Act, 36-step end-to-end operational script assigned across 5 members. |
| Integration Test Workbook | `PBS_Integration.xlsx` | 60 Integration & Security Test Cases (45 IT + 15 Security). |
| System Test Workbook | `PBS_System_Test.xlsx` | 200 System Test Cases (40 per Act across 5 Acts). |

---

## 2. Test Scope

### 2.1 In-Scope
1. **Functional End-to-End Flows (11 Business Flows, 50 Use Cases, 49 Screens):**
   - **MOD-01 — Chain Config, Catalog & Blog (`M1 · ManhNT`):** Login/RBAC, branches & holiday closures, 21 `PolicySettings` & cancel reasons, categories/services (20-min grid)/products, blog draft-approval-publish, public storefront.
   - **MOD-02 — Workforce, Roster, Attendance & Payroll (`M2 · BinhDG`):** Team accounts, barber tiers & skill matrix, shift templates, weekly roster open/register/publish, leave requests & 3-step shift swap, daily shift & manager attendance, monthly payroll Excel export.
   - **MOD-03 — Auth, Discovery, Online Booking & AI (`M3 · MinhNT`):** Offline MediaPipe AI face-scan recommender (`/styles`), branch retail shop, 3-step booking wizard (1–3 seats, named barber vs. unassigned, Lounge 18+ pre-order, chemical allergy safety), guest cookie/lookup, registration with guest-history merge, my bookings reschedule/cancel, profile & notifications.
   - **MOD-04 — Reception, Chair Ops, Payment & POS (`M4 · NamDN`):** Realtime SignalR reception board, pending approval & conflict detection, staff phone booking (`PHONE`), walk-in & early pull-up, check-in & lounge prep, chair updates & `BarberNote` (24h lock), staff customer violation report (`REC-08`), booking settlement & POS (Cash / PayOS QR), barber schedule/commissions/leaderboard, pause walk-in & shift handover.
   - **MOD-05 — EOD Reconciliation, Inventory, Violations & Reports (`M5 · ThanhDT`):** End-of-day unclosed booking monitor, orders & payments reconciliation, branch inventory stocks/batch stock-in/adjustments/2-line transfers, violation audit & staff report approval (`ADM-19..20`) & chain-wide online block, dashboard & 3-timestamp reports (Cashflow/Revenue/Productivity + Excel export).
2. **Cross-Layer Integration Points (from SDS):**
   - Frontend (`pbs-fe` TanStack Query + Axios `withCredentials: true` + SignalR client) ↔ Backend (`Pbs.Api` 73 REST + `HUB-01`) ↔ SQL Server (`AppDbContext` 32 tables, DB Transactions, CHECK/UNIQUE constraints).
   - Background Jobs (`MinuteCronWorker`: `JOB-01..03`) & Caching (`IMemoryCache` eviction on `ADM-*`/`CNT-03..04`).
   - External Integrations: PayOS (`EXT-01..02` HMAC signature, amount verification, `PayosPendingOrders`), Cloudflare Turnstile (`EXT-03`), OTP Delivery (`EXT-04`).
3. **Security, Isolation & Non-Functional Requirements:**
   - 6-role RBAC enforcement (401/403), strict `BranchId` isolation for `BARBER`/`STAFF`/`BRANCH_MANAGER`, `BarberNote` hidden from Guest/Customer, `CommissionAmount` masked on Barber Leaderboard, Admin self-modification guard, Admin read-only attendance, Rate Limiting (`429 RATE_LIMITED`), 100% client-side AI face analysis (0 image uploads).

### 2.2 Out-of-Scope (Explicitly Excluded per SRS/Business Spec V4.3)
- Online shipping/e-commerce cart/COD/returns; online booking deposits and refund workflows (`Deposit`/`Refund`).
- Loyalty points, customer reviews, automated IVR/call recording, tips, electronic vouchers, split payments, and 2-step transfer approval workflows.
- Large-scale load/stress testing beyond rate-limit verification.

---

## 3. Test Strategy (2-Tier Plan: Integration + System)

### 3.1 Level 1 — Integration Testing (`docs/Integration_Test.xlsx` — 60 TCs)
- **Objective:** Verify data flow, transactional integrity, cache eviction, realtime SignalR broadcasts, external webhook contracts, and security boundaries across `pbs-fe`, `Pbs.Api`, `AppDbContext`, `SQL Server`, `MinuteCronWorker`, and external gateways.
- **Test Design Techniques:** Cross-module state transitions, Database transaction & concurrency verification (`xUnit` + SQL), Decision Table (auth lockout, booking fast-track vs. pending), Permission Matrix (RBAC 6 roles), Data Masking & Error Guessing.
- **Breakdown:** 45 Functional Integration Cases (`MOD-01`–`MOD-05`, 9 per module) + 15 `MOD-06` Security & Access Control Cases (`TC-SEC-001..015`, 3 per member) = **60 TCs** (12 per member).
- **Automated Support:** `Pbs.Tests` (49 xUnit integration/business-logic tests + 4 SQL Server concurrency tests via `PBS_TEST_SQL`).

### 3.2 Level 2 — System Testing (`docs/System_Test.xlsx` — 200 TCs)
- **Objective:** Validate the complete deployed system end-to-end against SRS functional requirements (`UC-01..50`, `SCR-01..49`, `BF-01..11`) following the 36-step linear monthly operational story.
- **Test Design Techniques:** Equivalence Partitioning, Boundary Value Analysis (20-min grid, 1–3 seats, 120-min cancel window, 18+ cocktail cap, 14-day booking horizon, 365-day report range), State Transition Testing (7 booking states, 3-step shift swap, blog lifecycle), End-to-End Linear Scenario Testing.
- **Breakdown:** 5 Modules (`MOD-01`–`MOD-05`) × 40 System Test Cases = **200 TCs** (40 per member).
- **Automated Support:** Live REST API smoke/system verification script (41 endpoints across all 5 roles & Acts) + Frontend build/typecheck (`tsc --noEmit`, `vite build`, `eslint`).

---

## 4. SRS & SDS Traceability Matrix

| Module Code & Owner | SRS Business Flows & Use Cases | SRS Screens | SDS ERD Zone & Tables | API Registry `v2.4.0` | IT Cases | ST Cases |
|---|---|---|---|---|---|---|
| **MOD-01 · ManhNT** | `BF-01`, `BF-02` · `UC-01..15` | `SCR-01..08`, `SCR-35..44` | Zone A (`Branches`, `BranchClosures`), Zone B (`Categories`, `Services`, `Products`, `CancelReasons`), Zone F (`BlogPosts`, `PolicySettings`) | `AUTH-03..05`, `CAT-01..06`, `ADM-01..11, 14..16`, `CNT-01..05` | 9 IT + 3 SEC | 40 |
| **MOD-02 · BinhDG** | `BF-09`, `BF-10` · `UC-40..46` | `SCR-29..34`, `SCR-46..48` | Zone A (`Users`, `Barbers`), Zone B (`BarberServices`), Zone E (8 HR/Roster/Attendance/Leave tables) | `ADM-12..13`, `HR-01..11`, `RPT-01 (payroll)` | 9 IT + 3 SEC | 40 |
| **MOD-03 · MinhNT** | `BF-03`, `BF-04` · `UC-16..22` | `SCR-04..06`, `SCR-09..16` | Zone A (`AuthTokens`, `Customers`), Zone C (`Bookings`, `BookingServices`), Zone F (`Notifications`) | `AUTH-01..07`, `CAT-03..04`, `BOOK-01..05`, `CNT-06..07` | 9 IT + 3 SEC | 40 |
| **MOD-04 · NamDN** | `BF-05`, `BF-06`, `BF-07` · `UC-23..35` | `SCR-17..26` | Zone C (`Bookings`, `CustomerReports`), Zone D (`Orders`, `OrderItems`, `Payments`, `PayosPendingOrders`), `HUB-01`, `JOB-01..03` | `REC-01, 03..08`, `HUB-01`, `PAY-01..02`, `RPT-02` | 9 IT + 3 SEC | 40 |
| **MOD-05 · ThanhDT** | `BF-08`, `BF-11` · `UC-36..39, 47..50` | `SCR-27..28`, `SCR-45`, `SCR-49` | Zone C (`Violations`, `CustomerReports`), Zone D (`BranchInventories`, `InventoryTransactions`, `Orders`, `Payments`) | `REC-02`, `PAY-03..04`, `INV-01..03`, `ADM-17..20`, `RPT-01` | 9 IT + 3 SEC | 40 |
| **TOTAL** | **11 BF · 50 UC** | **49 Screens** | **32 Tables (6 Zones) · 13 Indexes** | **73 REST + 1 Hub** | **60 TCs** | **200 TCs** |

---

## 5. Test Environment & Test Data

### 5.1 Environment Configuration
- **Backend:** ASP.NET Core 8 (`pbs-be/Pbs.Api`), `http://localhost:5000`, `UTC+7` (`SE Asia Standard Time`), `IMemoryCache`, SignalR `/hubs/reception`, `MinuteCronWorker` (60s interval).
- **Frontend:** React 19 + TypeScript + Vite (`pbs-fe`), `http://localhost:5173`, Chrome/Edge (2 independent/incognito profiles for concurrent & Guest cookie testing).
- **Database:** Microsoft SQL Server (`PhantomBarberDb`), initialized cleanly via `pbs-be/sql/run_init.ps1` (`01_schema_v4_3.sql` + `02_seed_reference_v4_3.sql` + migrations `06`–`14` + `03_seed_sample_data.sql`).
- **CI Pipeline:** GitHub Actions (`.github/workflows/ci.yml`) running `dotnet build`, `dotnet test`, `npm ci`, `npx tsc --noEmit`, `npm run build` on PRs to `dev`/`main`.

### 5.2 Seed Accounts (Password: `Admin@123`)
- **Admin:** `0900000001`
- **Branch Managers:** `0900000011` (Quận 1), `0900000012` (Thảo Điền)
- **Staff:** `0900000021` – `0900000024` (2 per branch)
- **Barbers:** `0900000101` – `0900000110` (5 per branch; `101`, `106` are `MASTER`)
- **Customers:** `0900100001` – `0900102000` (clean returning & new accounts; `CustomerId` 7, 15, 23 pre-blocked online for violation testing)

---

## 6. Entry, Suspension & Exit Criteria

### 6.1 Entry Criteria
- `dotnet build pbs-be/Pbs.sln` passes with **0 errors**.
- `npx tsc --noEmit` and `npm run build` in `pbs-fe` pass with **0 errors**.
- `dotnet test pbs-be/Pbs.Tests/Pbs.Tests.csproj` passes with **0 failures**.
- Fresh SQL Server database seeded with `01_schema_v4_3.sql`, `02_seed_reference_v4_3.sql`, migrations `06`–`14`, and `03_seed_sample_data.sql`.

### 6.2 Suspension & Resumption Criteria
- **Suspend** testing if Backend fails to start, SQL Server connection drops, or a Severity-1 blocker (login failure, booking transaction crash, data corruption) prevents executing >20% of an Act.
- **Resume** after root cause is fixed, unit test added/verified, and smoke check passes.

### 6.3 Exit Criteria (Release Sign-Off)
- **100% Execution Coverage** on both Integration Test (60/60 TCs) and System Test (200/200 TCs) in Round 2.
- **0 Open Critical/High/Medium Defects** (`0 Failed` across both reports).
- **100% Security & RBAC Tests Passed** (`15/15` in `SecurityTest`), including branch isolation, `BarberNote` masking, `CommissionAmount` masking, and offline AI privacy.
- All automated checks (`49/49` xUnit tests, `41/41` live API verification, frontend build/typecheck) **PASS**.

---

## 7. Schedule, Rounds & Team Responsibilities

| Phase / Round | Dates | Scope | Responsible | Status |
|---|---|---|---|---|
| **Round 1 — Initial Execution** | 16/12 – 17/12/2026 | IT Round 1 (`24 Passed, 36 Pending`) & ST Round 1 (`136 Passed, 64 Pending`, defect logging & fixes) | All 5 members (1 Act each) | Completed |
| **Defect Fixing & Sync** | 17/12 – 18/12/2026 | Resolve Round 1 defects (violation codes, staff customer report, payroll Excel, PayOS amount check, API/SRS/SDS sync) | NamDN, ThanhDT, BinhDG, MinhNT, ManhNT | Completed |
| **Round 2 — Final Retest & Sign-off** | 18/12/2026 | Full retest: IT (`60/60 Passed`) + ST (`200/200 Passed`) + xUnit (`49/49`) + Live API (`41/41`) | All 5 members · Sign-off: NamDN | **PASSED (100%)** |

### Member Ownership
- **M1 · ManhNT (`Only1CM`):** MOD-01 — 9 IT + 3 SEC + 40 ST (52 TCs)
- **M2 · BinhDG (`binhtayphai`):** MOD-02 — 9 IT + 3 SEC + 40 ST (52 TCs)
- **M3 · MinhNT (`Penguin336`):** MOD-03 — 9 IT + 3 SEC + 40 ST (52 TCs)
- **M4 · NamDN (`P1MAN` — Lead/Reviewer):** MOD-04 — 9 IT + 3 SEC + 40 ST (52 TCs) + Final Sign-off
- **M5 · ThanhDT (`thanhdt1808`):** MOD-05 — 9 IT + 3 SEC + 40 ST (52 TCs) + Test Report Consolidation

---

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| SQL Server concurrency tests skipped when `PBS_TEST_SQL` env var is unset | Race conditions in POS stock deduction or double payment could go untested | Run `Phase5SqlConcurrencyTests` explicitly against local SQL Server before production release; verify DB transactions + `InventoryLock`. |
| Date-sensitive seed data (today's bookings, attendance, open rosters) | Test cases fail when run on a different calendar day | Regenerate seed with `python pbs-be/sql/tools/gen_sample_data.py --today <YYYY-MM-DD>` before execution. |
| External PayOS & Turnstile sandbox availability | Cannot test live external callbacks offline | Use deterministic HMAC webhook payload tests (`PAY-02`) and test keys in development; enforce 15s `HttpClient` hard timeout outside DB transactions. |
| Shared files / cross-act data handoffs | Act 4/5 tests blocked if Act 1–3 data is missing | Follow the 36-step linear script (`Kich_Ban_Tuyen_Tinh`) and pre-seed complete 5-act baseline data. |

---

## 9. Deliverables & Final Verification Summary

1. **Software Test Plan:** `docs/TEST_PLAN.md` & `PBS_Test_Plan_v2.0.docx`
2. **Integration Test Report:** `docs/Integration_Test.xlsx` — **60/60 Passed (100% coverage, 0 Failed)**
3. **System Test Report:** `docs/System_Test.xlsx` — **200/200 Passed (100% coverage, 0 Failed)**
4. **Automated Test Suites:** `pbs-be/Pbs.Tests` (`49/49` unit/integration tests PASS) + Live API verification (`41/41` PASS) + Frontend CI (`tsc --noEmit` & `vite build` PASS).
