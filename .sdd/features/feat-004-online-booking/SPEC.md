# SPEC.md — `feat-004-online-booking` (Phase 3: Online Booking, 20m Pre-slotting, Slot Hold, Lounge Pre-order & Chemical Safety — API v2.1)

> **Feature Slug:** `feat-004-online-booking`
> **Version:** `2.1.0` (SemVer — Minor Feature Upgrade over `v2.0.0`)
> **Status:** `APPROVED & LOCKED`
> **Spec Depth:** `Formal` (All 8 mandatory sections + State Diagram — Risk High × Complexity High: single-query-per-day RAM 20-minute Pre-slotting with `IMemoryCache` 5m temporary slot holds `BOOK-06`, merged Guest/Customer endpoints `BOOK-01..06`, Lounge Pre-order `Orders(PREORDER_PENDING)` with 18+ age gate & caps, Chemical Safety Alert & Customer allergy persistence, Fast-Track Returning Customer, strict rate limiting + Turnstile 15s timeout outside DB Tx + HttpOnly Cookie, and automatic 90-day violation / 30-day lockout)
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED` on `2026-12-09T00:33:13+07:00`)
> **Context Reference:** `.sdd/features/feat-004-online-booking/CONTEXT.md` (`APPROVED`)
> **Single Source of Truth:** `docs/BUSINESS_SPEC_V4.3.md` (29 tables, 27 `PolicySettings`, §3.1–§3.3, §3.7–§3.9, §3.13–§3.14, §4.1, §10, §11), `docs/API_REGISTRY.md` (`v2.1.0` — `68` REST + `1` Hub; `BOOK-01..06`), `docs/FRONTEND_STANDARDS.md` (§6.1, §7.5), `docs/IMPLEMENTATION_PLAN.md` (Phase 3)

---

## Confirmed Assumptions (Carried & Updated for API v2.1)

1. **`WorkSchedules` Fallback Before Phase 6:** If `WorkSchedules` rows exist for `(branchId, date)`, use them strictly; otherwise fall back to all active `Shifts` (clipped to `[Branch.OpenTime, Branch.CloseTime]`) for all active working barbers in `branchId`.
2. **Guest Rate Limit & Turnstile (`BOOK-01`, `BOOK-02`, `BOOK-04`, `BOOK-06`):** Enforce ASP.NET Core `AddRateLimiter` (`"booking-strict"` -> `429 RATE_LIMITED`) on `BOOK-01`, `BOOK-02` (Guest), `BOOK-04`, and `BOOK-06`, plus Guest sliding-window limits (`3/15m` and `5/day` per IP and `X-Device-Fingerprint`) in `IMemoryCache`; reject non-empty honeypot; verify Turnstile via named `HttpClient("Turnstile")` (`15s` hard timeout) **strictly outside any DB Transaction** (bypassed only in `Development` when `Turnstile:SecretKey` is empty).
3. **SignalR Broadcast Timing (`BOOK-02`):** `HUB-01` (`/hubs/reception`) is built in Phase 4; `BOOK-02` persists and returns cleanly in Phase 3, and Phase 4 hooks up `PendingBookingCreated` / `ReceptionBoardChanged` broadcast after DB commit.
4. **Per-Seat Self-Service (`BOOK-05`) & Code Format:** Cancel and reschedule act on the target `bookingId` independently; `BOOK-03` (GuestCookie) and `BOOK-04` (lookup) return all bookings sharing the matched `GuestAccessToken` / `GroupCode` along with any attached `preOrder`. Code format: `BK-YYYYMMDD-XXXXXX`, `GRP-YYYYMMDD-XXXXXX` (`N >= 2`), and `ORD-YYYYMMDD-XXXXXX` for pre-order Lounge.
5. **Pre-order Lounge Attachment:** When `seats.Count >= 2` (`GroupCode`) and `refreshments[]` is provided on `BOOK-02`, the `Orders(Status='PREORDER_PENDING')` attaches to the primary booking (`bookings[0].BookingId`) and its cocktail cap scales by `seats.Count * MAX_COCKTAILS_PER_GUEST`.

---

## 1. Context & Goal

### 1.1. Objective
Implement the complete Phase 3 Online Booking engine on **API v2.1** (`BOOK-01..06` — **6 endpoints**) across `pbs-be/Pbs.Api` (`Features/Bookings/`) and `pbs-fe` (`/book`, `/lookup`, `/account/bookings`, `/account/bookings/:id`), including:
- Single-query-per-day RAM 20-minute Pre-slotting anti-fragmentation deducting active 5-minute `IMemoryCache` slot holds (`BOOK-01`, `BOOK-06`).
- 1–3 seat group booking with optional Lounge Pre-order (Cocktail 18+ / Mocktail & Coffee / Bánh nhẹ) without early stock deduction (`BOOK-02`).
- Chemical Safety Alert & Customer allergy persistence (`Customers.AllergyTags`/`AllergyNote`, `Bookings.ChemicalAlertAck`) (`BOOK-02`).
- Fast-Track Returning Customer auto-fill from `AUTH-06` and category-panel `←` / `→` browsing on `/book` (`FRONTEND_STANDARDS.md` §6.1, §7.5).
- Merged Guest/Customer retrieval (`BOOK-03`, `BOOK-04`) and self-service `CANCEL`/`RESCHEDULE` (`BOOK-05`) with pre-order lifecycle sync and automatic 90-day violation / 30-day lockout enforcement.

### 1.2. State Diagram (Phase 3 Online Booking + Pre-order + Slot Hold Subset)

```mermaid
stateDiagram-v2
    [*] --> SLOT_HELD_5M: BOOK-06 HOLD (IMemoryCache TTL=5m)
    SLOT_HELD_5M --> [*]: BOOK-06 RELEASE or TTL 5m expired
    SLOT_HELD_5M --> PENDING_CONFIRMATION: BOOK-02 Guest/New Customer (consumes holdToken, optional Order PREORDER_PENDING)
    SLOT_HELD_5M --> CONFIRMED: BOOK-02 Regular Customer, REQUIRE_CONFIRM=false (Hard Lock, optional Order PREORDER_PENDING)
    PENDING_CONFIRMATION --> CANCELLED: BOOK-05 CANCEL (0 violation; auto-cancels preOrder, 0 stock deduct)
    CONFIRMED --> CONFIRMED: BOOK-05 Customer RESCHEDULE >= 120m, <= 2x (preserves preOrder)
    CONFIRMED --> CANCELLED: BOOK-05 CANCEL >= 120m (free <=3/30d; 4th+=AbuseCancel; auto-cancels preOrder)
    CONFIRMED --> CANCELLED: BOOK-05 CANCEL < 120m (LateCancel; >=2 in 90d -> 30d lockout; auto-cancels preOrder)
```

---

## 2. Actors & Roles

| Actor / Role | Permitted Endpoints (API v2.1) | Key Rules |
| :--- | :--- | :--- |
| `GUEST` (Anonymous + `pbs_guest_token` Cookie) | `BOOK-01..06` (`BOOK-05` `action: "CANCEL"` only) | Max `GUEST_MAX_DURATION_MINUTES` (`60m`), cannot pick `MASTER`, max `1` open booking/group per phone, always `PENDING_CONFIRMATION` (Soft Lock), 4-layer anti-spam, optional Lounge pre-order & allergy declaration. `BarberNote` hidden. |
| `CUSTOMER` (New: `CompletedBookingCount == 0`) | `BOOK-01..03`, `BOOK-05` (`CANCEL` \| `RESCHEDULE`), `BOOK-06` | Can pick `MASTER` & `> 60m`; max `NEW_CUSTOMER_MAX_OPEN` (`1`) open booking/group; enters `PENDING_CONFIRMATION`. `BarberNote` hidden. |
| `CUSTOMER` (Regular: `CompletedBookingCount >= 1` & `0` active violations) | `BOOK-01..03`, `BOOK-05` (`CANCEL` \| `RESCHEDULE`), `BOOK-06` | Can pick `MASTER` & `> 60m`; max `2/day` & `3/chain` open; enters `CONFIRMED` directly when `REQUIRE_CONFIRM_FOR_CUSTOMERS = false`; Fast-Track auto-fill from `AUTH-06`; 1-tap `Re-book`. `BarberNote` hidden. |

---

## 3. Functional Requirements (EARS Notation)

### 3.1. Single-Query-Per-Day 20-Minute Pre-slotting & 5m Temporary Slot Hold (`BOOK-01`, `BOOK-06`)
- **REQ-001 (Event-driven):** WHEN a client calls `POST /api/v1/bookings/slots` (`BOOK-01`, `"booking-strict"` rate limiter) with `branchId`, `date`, `seats[]` (`1..MAX_GROUP_SIZE`, each having `serviceIds[]` and optional `barberId`), and optional `excludeHoldToken`, the system SHALL load the branch, closures, shifts/schedules, eligible working barbers, `BarberServices`, and that day's hard-locked bookings (`CONFIRMED`, `CHECKED_IN`, `IN_PROGRESS`) in **a single batch query per day (zero N+1 queries per tick)** using `AsNoTracking()`, merge active `IMemoryCache` slot holds for `(branchId, date)` (excluding `excludeHoldToken` if caller is refreshing their own hold), and compute on RAM all 20-minute grid timestamps (`:00`, `:20`, `:40`) within `[Branch.OpenTime, Branch.CloseTime]` marked `available` or `disabled` (with reason), enforcing `BranchClosures` date ranges (`ClosureDate <= date <= ClosureEndDate`), `MIN_BOOKING_LEAD_MINS` (`30m`), `MAX_ADVANCE_BOOKING_DAYS` (`14d`), and shift windows (never crossing lunch breaks).
- **REQ-002 (Ubiquitous):** `SlotCalculator` SHALL enforce Pre-slotting anti-fragmentation on RAM: for any candidate `[T_start, T_start + D)` on a barber's shift segment, both leading gap (from previous hard-locked booking/hold end or shift start) and trailing gap (to next hard-locked booking/hold start or shift end) SHALL be `0` OR `>= MIN_SLOT_GAP_MINUTES` (`40m`), EXCEPT when `D == SLOT_BASE_UNIT_MINUTES` (`20m`), which may fill an exact `20m` gap.
- **REQ-003 (Event-driven):** WHEN `seats` includes `barberId = NULL` (*"Để tiệm sắp xếp"*), `BOOK-01` SHALL mark `T_start` available only if every 20-minute block in `[T_start, T_start + D)` has enough eligible working barbers (matching `BarberServices`, excluding barbers occupied by hard-locked bookings, active `IMemoryCache` holds, or other seats in the same request) and at least `N_unassigned` eligible barbers satisfy anti-fragmentation at `T_start`.
- **REQ-004 (Event-driven — `BOOK-06`):** WHEN a `Guest` or `CUSTOMER` calls `POST /api/v1/bookings/slot-holds` (`BOOK-06`, `"booking-strict"` rate limiter):
  - **`action == "HOLD"`:** validate `branchId`, `startAt`, `seats[]` (same rules as `BOOK-01`, including Guest `<= 60m` / no `MASTER`), verify availability via `SlotCalculator` (accounting for other active holds), store a hold entry in `IMemoryCache` keyed by `holdToken` with absolute TTL = `SLOT_HOLD_MINUTES` (`5` minutes from `PolicySettings`) plus a branch-date index, and return `{ holdToken, expiresAt }`. (If caller passes a prior `holdToken`, release it first so 1 session holds at most 1 slot.)
  - **`action == "RELEASE"`:** remove the matching `holdToken` from `IMemoryCache` immediately (idempotent `200` if already expired/missing).
- **REQ-005 (Unwanted):** IF `BOOK-01` or `BOOK-06` exceeds rate limits, receives an inactive/unknown `branchId`, closed date, out-of-range date, invalid `seats.Count` (`< 1` or `> MAX_GROUP_SIZE`), duplicate `barberId`, unknown `action` on `BOOK-06`, unavailable slot on `BOOK-06 HOLD`, or Guest `D > 60m` / `MASTER` barber, THEN return HTTP `429` (`RATE_LIMITED`), `400` (`VALIDATION_ERROR` / `GUEST_DURATION_EXCEEDED` / `GUEST_MASTER_BARBER_FORBIDDEN` / `BRANCH_CLOSED`), `404` (`BRANCH_NOT_FOUND`), or `409` (`SLOT_UNAVAILABLE`).

### 3.2. Merged Booking Creation with Lounge Pre-order & Chemical Safety (`BOOK-02`)
- **REQ-006 (Event-driven — Guest & Customer Core):** WHEN an unauthenticated `Guest` or authenticated `CUSTOMER` calls `POST /api/v1/bookings` (`BOOK-02`, `"booking-strict"` for Guest) with `branchId`, `startAt`, `seats[]` (`1..3`), optional `holdToken`, optional `refreshments[]`, `confirmAge18`, `allergyTags`, `allergyNote`, `chemicalAlertAck`:
  1. **Guest Pre-Tx Gate (strictly outside DB Tx):** verify empty `honeypot`, sliding-window caps (`<= 3/15m` and `<= 5/day` per IP and `X-Device-Fingerprint`), and Turnstile via named `HttpClient("Turnstile")` (`15s` hard timeout).
  2. **Inside 1 EF Core DB Transaction:**
     - **Guest:** verify existing `pbs_guest_token` cookie has no open booking; resolve/create `Customers (UserId = NULL)` by phone; verify not blocked (`BlockedUntilAt > NOW`) and `0` open bookings/groups chain-wide; verify Guest `<= 60m` & no `MASTER`.
     - **Customer:** verify `Role == "CUSTOMER"`, `BlockedUntilAt <= NOW` or null, no time overlap chain-wide, and open booking/group caps (`NEW_CUSTOMER_MAX_OPEN = 1` or `MAX_OPEN_BOOKINGS_PER_DAY = 2` & `MAX_TOTAL_OPEN_BOOKINGS = 3`).
     - **Slot Verification:** run `SlotCalculator` (excluding caller's valid `holdToken` from other holds) to confirm slot & capacity availability.
     - **Chemical Safety (§3.9):** if `allergyTags` or `allergyNote` is provided, persist `Customers.AllergyTags` (`<= 200` chars) and `Customers.AllergyNote` (`<= 300` chars). Determine effective allergies (from request or existing `Customers` record). IF any selected service has `Services.HasChemical == true` AND customer has non-empty `AllergyTags` or `AllergyNote`, THEN require `chemicalAlertAck == true` (otherwise reject `400 CHEMICAL_ALERT_ACK_REQUIRED`) and persist `Bookings.ChemicalAlertAck = true`.
     - **Lounge Pre-order (§3.8):** IF `refreshments` is non-empty:
       - Validate every `productId` has `Products.IsActive == true`, `Products.IsPreorderable == true`, and `BranchInventories.StockQuantity >= quantity` at `branchId` (read check only — **MUST NOT deduct `BranchInventories.StockQuantity`**).
       - Validate total item count `SUM(quantity) <= MAX_LOUNGE_ITEMS_PER_BOOKING` (`5`).
       - Validate total items with `Products.RequiresAge18 == true` satisfy `SUM(cocktailQty) <= seats.Count * MAX_COCKTAILS_PER_GUEST` (`2` per guest); IF `cocktailQty > 0`, require `confirmAge18 == true` (otherwise reject `400 AGE_18_CONFIRMATION_REQUIRED`).
       - Create 1 `Orders` row (`BookingId = primaryBooking.BookingId`, `BranchId`, `CustomerId`, `StaffUserId = NULL`, `Status = 'PREORDER_PENDING'`, `Age18Confirmed = confirmAge18`, `Subtotal`, `DiscountAmount = 0`, `FinalAmount = Subtotal`) + `OrderItems` (`UnitPrice = Products.UnitPrice`, `UnitCost = Products.CostPrice`, `PrepNote <= 200` chars).
     - **Booking Persistence:** assign `Status = 'CONFIRMED'` (`ConfirmedAt = NOW`) only for regular `CUSTOMER` (`CompletedBookingCount >= 1` & `0` active violations in 90d) when `REQUIRE_CONFIRM_FOR_CUSTOMERS == false`, else `PENDING_CONFIRMATION`. Persist `N` `Bookings` + `BookingServices` snapshots, commit, release `holdToken` from `IMemoryCache`, set `pbs_guest_token` cookie for Guest, and return bookings + `preOrder` summary **omitting `BarberNote`**.
- **REQ-007 (Unwanted):** IF `BOOK-02` fails honeypot/Turnstile, exceeds rate limits, is called by non-`CUSTOMER` JWT, finds `BlockedUntilAt > NOW`, fails chemical ack or 18+ age confirmation, exceeds `MAX_COCKTAILS_PER_GUEST` or `MAX_LOUNGE_ITEMS_PER_BOOKING`, picks non-preorderable/out-of-stock Lounge item, finds time overlap / open-booking cap / unavailable slot, THEN roll back and return HTTP `400` (`CAPTCHA_INVALID` / `GUEST_DURATION_EXCEEDED` / `GUEST_MASTER_BARBER_FORBIDDEN` / `CHEMICAL_ALERT_ACK_REQUIRED` / `AGE_18_CONFIRMATION_REQUIRED` / `LOUNGE_LIMIT_EXCEEDED` / `PRODUCT_NOT_PREORDERABLE`), `403` (`CUSTOMER_BLOCKED` / `FORBIDDEN`), `409` (`BOOKING_TIME_OVERLAP` / `OPEN_BOOKING_LIMIT_EXCEEDED` / `SLOT_UNAVAILABLE` / `INSUFFICIENT_STOCK`), `429` (`RATE_LIMITED` / `RATE_LIMIT_EXCEEDED`), or `504` (`EXTERNAL_SERVICE_TIMEOUT`).

### 3.3. Merged Self-Retrieval & Guest Lookup (`BOOK-03`, `BOOK-04`)
- **REQ-008 (Event-driven):** WHEN a client calls `GET /api/v1/bookings/me` (`BOOK-03`):
  - **WHERE caller has `CUSTOMER` JWT:** return paginated open & historical bookings for `CustomerId` (including branch/barber/service IDs for 1-tap `Re-book`, `canReschedule`, `canCancel`, `isLateCancelWarning`, `chemicalAlertAck`, and attached `preOrder` details if present); WHERE `?bookingId={id}`, return that single booking detail (`404` if not owned).
  - **WHERE caller has no JWT (GuestCookie):** read `pbs_guest_token` cookie and return current booking(s) matching `GuestAccessToken` with attached `preOrder` (or `data: []` if missing/invalid/expired).
  **`BOOK-03` SHALL NEVER serialize `BarberNote`.**
- **REQ-009 (Event-driven):** WHEN a `Guest` calls `POST /api/v1/bookings/lookup` (`BOOK-04`, `"booking-strict"` rate limiter) with `mobilePhone`, `code` (`BookingCode` or `GroupCode`), and valid Turnstile (verified via `HttpClient("Turnstile")` `15s` timeout outside DB Tx), return matching booking(s) with attached `preOrder` (omitting `BarberNote`) and re-issue `pbs_guest_token` HttpOnly cookie.
- **REQ-010 (Unwanted):** IF `BOOK-04` fails Turnstile, exceeds rate limits, or matches no booking, THEN return HTTP `400` (`CAPTCHA_INVALID`), `404` (`BOOKING_NOT_FOUND`), or `429` (`RATE_LIMITED` / `RATE_LIMIT_EXCEEDED`).

### 3.4. Unified Self-Service `CANCEL` & `RESCHEDULE` with Pre-order Sync (`BOOK-05`)
- **REQ-011 (Event-driven):** WHEN a `Guest` (valid `pbs_guest_token` cookie) or `CUSTOMER` calls `PATCH /api/v1/bookings/me/{bookingId}` (`BOOK-05`) with `action == "CANCEL"` and optional `cancelReasonId`, verify ownership and `Status IN ('PENDING_CONFIRMATION', 'CONFIRMED')` inside 1 DB Transaction, set `Status = 'CANCELLED'`, `CancelledAt = NOW`, `CancelReasonId`, AND **if an attached `Orders` row exists with `Status IN ('PREORDER_PENDING', 'LOUNGE_SERVED')`, automatically set `Orders.Status = 'CANCELLED'` without touching `BranchInventories`**:
  - `PENDING_CONFIRMATION`: `0` violations.
  - `CONFIRMED` and `StartAt - NOW >= FREE_CANCEL_MINUTES (120m)`: if free cancellations from `CONFIRMED` in last 30d `< MAX_FREE_CANCELS_30D (3)`, `0` violations; else insert `Violations (ViolationType = 'AbuseCancel')`.
  - `CONFIRMED` and `StartAt - NOW < FREE_CANCEL_MINUTES (120m)`: insert `Violations (ViolationType = 'LateCancel')`.
  - Recount unexcused violations within `VIOLATION_WINDOW_DAYS (90d)`; IF `>= BLOCK_VIOLATION_THRESHOLD (2)`, set `Customers.BlockedUntilAt = NOW + BLOCK_DURATION_DAYS (30d)`.
- **REQ-012 (Event-driven):** WHEN an authenticated `CUSTOMER` calls `PATCH /api/v1/bookings/me/{bookingId}` (`BOOK-05`) with `action == "RESCHEDULE"`, `startAt`, and optional `barberId`, verify inside 1 DB Transaction: owned by `CustomerId`, `Status IN ('PENDING_CONFIRMATION', 'CONFIRMED')`, `StartAt - NOW >= FREE_CANCEL_MINUTES (120m)`, `RescheduleCount < MAX_RESCHEDULES_PER_BOOKING (2)`, no time overlap, and `SlotCalculator` confirms the new slot in the same `BranchId`. Update `StartAt`, `EndAt`, `BarberId`, increment `RescheduleCount`, preserve `BookingServices.UnitPrice`, record `RescheduledByUserId`/`RescheduledAt`, and **preserve any attached `Orders` pre-order unchanged**.
- **REQ-013 (Unwanted):** IF `BOOK-05` receives unknown `action`, Guest sends `RESCHEDULE`, missing/mismatched cookie/JWT, `< 120m` reschedule, `>= 2` reschedules, invalid status, or unavailable slot, THEN return HTTP `400` (`VALIDATION_ERROR` / `RESCHEDULE_TOO_LATE`), `401` (`GUEST_COOKIE_REQUIRED` / `UNAUTHORIZED`), `403` (`FORBIDDEN`), `404` (`BOOKING_NOT_FOUND`), or `409` (`RESCHEDULE_LIMIT_EXCEEDED` / `SLOT_UNAVAILABLE` / `BOOKING_TIME_OVERLAP` / `BOOKING_CANNOT_BE_CANCELLED`).

### 3.5. Frontend `/book`, `/lookup` & `/account/bookings` (`pbs-fe` — `FRONTEND_STANDARDS.md` §6.1 & §7.5)
- **REQ-014 (Ubiquitous):** `pbs-fe` SHALL implement `src/api/bookings.api.ts` (`// API_ID: BOOK-01..06`), `/book`, `/lookup`, and `/account/bookings` + `/account/bookings/:id` following CSS Modules ("The Dark Room", zero animations/transitions, `ponytail` ~400 lines/file):
  1. **Category Panel Carousel on `/book` (§6.1 & §7.5):** Each **Service category** (from `CAT-01`) and each **Lounge category** (`Cocktail 18+`, `Mocktail & Coffee`, `Bánh nhẹ` from `CAT-03?preorderable=true&branchId=...`) SHALL render as a separate **panel** navigated by **Left / Right (`←` / `→`) buttons** with an explicit `index / total` indicator, preserving all selected services/items when switching panels.
  2. **5-Minute Slot Hold Countdown (`BOOK-06`):** Selecting a slot calls `BOOK-06 (HOLD)` and shows a live `05:00` countdown; changing slot or unmounting calls `BOOK-06 (RELEASE)`.
  3. **Lounge Pre-order & Chemical Safety:** Show 18+ alcohol warning + mandatory checkbox when any `requiresAge18` item is selected; enforce client-side hints for `2` cocktails/guest & `5` items/booking; show separated subtotal breakdown (`Tạm tính dịch vụ` + `Tạm tính Cocktail/Đồ uống/Bánh` = `Tổng dự kiến`); show allergy declaration tags/note and mandatory Chemical Safety Alert ack when a `hasChemical` service is selected with allergies.
  4. **Fast-Track Returning Customer (§3.14):** When authenticated `CUSTOMER` opens `/book`, auto-fill personal info and `allergyTags`/`allergyNote` from `AUTH-06` (with *"Chỉnh sửa"* toggle), streamlining the flow to 2 primary steps (*Chọn dịch vụ/Lounge → Chọn giờ & Chốt*).
  5. **Privacy & Parity:** Support `?serviceId=...` (from `/styles`), `?rebook=<bookingId>`, Guest F5 status banner (`BOOK-03`), pre-order display in `/lookup` & `/account/bookings/:id`, and **never render `BarberNote`**.

---

## 4. Non-Functional Requirements (Measurable)

- **NFR-001 (Single-Query RAM Performance):** `BOOK-01` MUST issue at most `1` DB query per entity set for the target day (`0` queries inside the 20-minute tick loop), merging `IMemoryCache` slot holds on RAM in `< 150ms` p95.
- **NFR-002 (Strict Rate Limiting & Compression):** `BOOK-01`, `BOOK-02` (Guest), `BOOK-04`, and `BOOK-06` MUST enforce `"booking-strict"` `AddRateLimiter` (`429 RATE_LIMITED`) plus Guest sliding-window caps (`3/15m`, `5/day`); all responses support Gzip/Brotli compression.
- **NFR-003 (External Timeout Isolation):** Turnstile calls in `BOOK-02` (Guest) and `BOOK-04` MUST use named `HttpClient("Turnstile")` (`Timeout = 15s`) and MUST complete before any DB Transaction is opened.
- **NFR-004 (Concurrency, Privacy & Ponytail):** `BOOK-02` and `BOOK-05` execute inside explicit EF Core DB Transactions; `pbs_guest_token` is `HttpOnly`, `SameSite=Lax`, Data-Protection signed; `BarberNote` is absent from 100% of `BOOK-01..06` payloads; `0` unregistered routes beyond the **6 Phase 3 endpoints**; every BE/FE source file stays ~400 lines with zero unnecessary wrappers.

---

## 5. Data & API Contract Summary (API v2.1.0)

- **Database Tables Used (29-Table V4.3 Schema — 0 New Tables):** `Branches`, `BranchClosures`, `Shifts`, `WorkSchedules`, `Users`, `Barbers`, `BarberServices`, `Services` (`HasChemical`), `Products` (`RequiresAge18`, `IsPreorderable`), `BranchInventories`, `Customers` (`AllergyTags`, `AllergyNote`), `Bookings` (`ChemicalAlertAck`), `BookingServices`, `Orders` (`BookingId`, `Status`, `Age18Confirmed`, nullable `StaffUserId`), `OrderItems` (`PrepNote`), `Violations`, `CancelReasons`, `PolicySettings` (27 keys, including `MAX_COCKTAILS_PER_GUEST`, `MAX_LOUNGE_ITEMS_PER_BOOKING`, `SLOT_HOLD_MINUTES`).
- **Registered Endpoints (6):**
  - `BOOK-01` `POST /api/v1/bookings/slots` (`Public` / `Auth`, `"booking-strict"`, RAM pre-slotting minus active `BOOK-06` holds)
  - `BOOK-02` `POST /api/v1/bookings` (`Public` + `GuestCookie` or `CUSTOMER`, `"booking-strict"` for Guest; `holdToken`, `refreshments[]` + `confirmAge18`, `allergyTags`/`allergyNote`/`chemicalAlertAck`)
  - `BOOK-03` `GET /api/v1/bookings/me` (`Public` + `GuestCookie` or `CUSTOMER`, optional `?bookingId={id}`, includes `preOrder`, omits `BarberNote`)
  - `BOOK-04` `POST /api/v1/bookings/lookup` (`Public`, `"booking-strict"`, includes `preOrder`, omits `BarberNote`)
  - `BOOK-05` `PATCH /api/v1/bookings/me/{bookingId}` (`Public` + `GuestCookie` or `CUSTOMER`, `CANCEL` auto-cancels `preOrder`; `RESCHEDULE` preserves `preOrder`)
  - `BOOK-06` `POST /api/v1/bookings/slot-holds` (`Public` / `CUSTOMER`, `"booking-strict"`, `action: "HOLD" | "RELEASE"`, `IMemoryCache` TTL `SLOT_HOLD_MINUTES = 5`)

---

## 6. Error Handling Contract

| HTTP | Error Code | Trigger |
| :--- | :--- | :--- |
| `400` | `VALIDATION_ERROR`, `BRANCH_CLOSED`, `GUEST_DURATION_EXCEEDED`, `GUEST_MASTER_BARBER_FORBIDDEN`, `CAPTCHA_INVALID`, `RESCHEDULE_TOO_LATE`, `AGE_18_CONFIRMATION_REQUIRED`, `LOUNGE_LIMIT_EXCEEDED`, `PRODUCT_NOT_PREORDERABLE`, `CHEMICAL_ALERT_ACK_REQUIRED` | Invalid input/action, Guest > 60m or MASTER, closed date, reschedule `< 120m`, missing 18+ or chemical ack, Lounge cap exceeded, non-preorderable product. |
| `401` | `UNAUTHORIZED`, `GUEST_COOKIE_REQUIRED` | Missing JWT or missing/invalid `pbs_guest_token`. |
| `403` | `CUSTOMER_BLOCKED`, `FORBIDDEN` | `Customers.BlockedUntilAt > NOW`, Guest attempting `RESCHEDULE`, non-`CUSTOMER` role calling `BOOK-02`. |
| `404` | `BRANCH_NOT_FOUND`, `BOOKING_NOT_FOUND`, `PRODUCT_NOT_FOUND` | Missing branch, product, or booking not owned/matched. |
| `409` | `SLOT_UNAVAILABLE`, `BOOKING_TIME_OVERLAP`, `OPEN_BOOKING_LIMIT_EXCEEDED`, `RESCHEDULE_LIMIT_EXCEEDED`, `BOOKING_CANNOT_BE_CANCELLED`, `INSUFFICIENT_STOCK` | Slot/hold/capacity taken, overlapping customer booking, open/reschedule cap reached, invalid status, Lounge item out of stock. |
| `429` | `RATE_LIMITED`, `RATE_LIMIT_EXCEEDED` | ASP.NET Core RateLimiter (`"booking-strict"`) or Guest `3/15m` / `5/day` cap exceeded. |
| `504` | `EXTERNAL_SERVICE_TIMEOUT` | Turnstile verification exceeded `15s` hard timeout. |

---

## 7. Acceptance Criteria (BDD)

- **AC-01 (RAM Pre-slotting + `BOOK-06` 5m Slot Hold Deduction):**
  - *Given* an empty barber shift `09:00–12:00`, *When* User A calls `BOOK-06 (HOLD)` at `09:00` for `40m`, *Then* `BOOK-01` for User B marks `09:00` unavailable while User A passing `excludeHoldToken` still sees `09:00`; *When* User A calls `BOOK-06 (RELEASE)` (or TTL `5m` expires), *Then* `09:00` returns to available.
- **AC-02 (`BOOK-02` Lounge Pre-order 18+ Gate, Caps & Zero Stock Deduction):**
  - *Given* a 1-seat booking with `2` Cocktails (`RequiresAge18 = 1`) and `1` Bánh nhẹ (all `IsPreorderable = 1`, `StockQuantity = 5`), *When* `confirmAge18 == false`, *Then* `400 AGE_18_CONFIRMATION_REQUIRED`; *When* requesting `3` Cocktails for 1 guest or `6` total Lounge items, *Then* `400 LOUNGE_LIMIT_EXCEEDED`; *When* `confirmAge18 == true` with valid quantities, *Then* `Orders(Status='PREORDER_PENDING', StaffUserId=NULL)` is created, `BranchInventories.StockQuantity` remains `5`, and `BOOK-03` returns `preOrder` without `barberNote`.
- **AC-03 (`BOOK-02` Chemical Safety Alert & Allergy Persistence):**
  - *Given* a customer declaring `allergyTags = "Thuốc nhuộm"` selecting a `HasChemical = 1` service, *When* `chemicalAlertAck == false`, *Then* `400 CHEMICAL_ALERT_ACK_REQUIRED`; *When* `chemicalAlertAck == true`, *Then* `Customers.AllergyTags` and `Bookings.ChemicalAlertAck = 1` are persisted.
- **AC-04 (`BOOK-05` Pre-order Lifecycle on Cancel & Reschedule + Lockout):**
  - *Given* a `CONFIRMED` booking with an attached `PREORDER_PENDING` Lounge order, *When* `CUSTOMER` calls `BOOK-05 (RESCHEDULE)` `>= 120m` ahead, *Then* booking moves and `Orders.Status` remains `PREORDER_PENDING`; *When* `BOOK-05 (CANCEL)` is called, *Then* `Bookings.Status = 'CANCELLED'` AND `Orders.Status = 'CANCELLED'` with `0` stock deduction (and `< 120m` records `LateCancel` / triggers 30d lockout at 2nd violation in 90d).
- **AC-05 (`/book` Category Panel `←`/`→` Navigation & Fast-Track Returning Customer):**
  - *Given* `/book` loaded with multiple Service and Lounge categories, *When* user clicks `←` / `→` between category panels, *Then* `index / total` updates and previously selected services/Lounge items stay preserved; *When* an authenticated `CUSTOMER` opens `/book`, *Then* personal info and `allergyTags`/`allergyNote` auto-fill from `AUTH-06`.

---

## 8. Out of Scope

- Reception console, Lounge Prep Queue (`MARK_LOUNGE_SERVED`/`UPDATE_PREORDER`), Walk-in Pause, Handover, SignalR `HUB-01`, MinuteCronWorker (`REC-01..07`, `ADM-17..18` — Phase 4).
- Cash/PayOS payment collection & combined Booking+PreOrder checkout (`PAY-01..04`, `INV-01..03` — Phase 5).
- Weekly roster registration/publish, shift swaps & leave approval (`HR-01..08` — Phase 6).

---

## Changelog

### v2.1.0 (2026-12-13)
- **V4.3 / API v2.1 Alignment:** Added `BOOK-06` (`POST /api/v1/bookings/slot-holds`, `HOLD`/`RELEASE`, `IMemoryCache` TTL `SLOT_HOLD_MINUTES = 5`, `"booking-strict"` rate limit) and deducted active holds in `BOOK-01`.
- **Lounge Pre-order & Chemical Safety:** Extended `BOOK-02` with `holdToken`, `refreshments[]` + `confirmAge18` (`MAX_COCKTAILS_PER_GUEST = 2`, `MAX_LOUNGE_ITEMS_PER_BOOKING = 5`, `Orders(PREORDER_PENDING)` without stock deduction), `allergyTags`/`allergyNote`/`chemicalAlertAck`; returned `preOrder` in `BOOK-03`/`04`; synced `preOrder` cancellation/preservation in `BOOK-05`.
- **Frontend `/book` UX (§6.1, §7.5, §3.14):** Added Fast-Track Returning Customer auto-fill (`AUTH-06`) and mandatory per-category panel layout with `←`/`→` navigation (`index / total`, preserving selections).

### v2.0.0 (2026-12-10)
- Consolidated Phase 3 to `BOOK-01..05` with single-query RAM pre-slotting, `"booking-strict"` rate limiting, and Turnstile `15s` timeout outside DB Tx.

### v1.0.0 (2026-12-09)
- Initial Phase 3 specification (`BOOK-01..10`).

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-004-online-booking/SPEC.md` (`v2.1.0` — Phase 3 Online Booking)
- Recommendation: Human Director duyệt và khóa `SPEC.md` `v2.1.0` cùng `PLAN.md` và `TASKS.md` `v2.1.0` để sẵn sàng triển khai Phase 3.
- Evidence: `docs/BUSINESS_SPEC_V4.3.md` (29 tables, 27 `PolicySettings`), `docs/API_REGISTRY.md` (`v2.1.0`: `BOOK-01..06`), `docs/FRONTEND_STANDARDS.md` (§6.1, §7.5).
- Required human decision: Phê duyệt `SPEC.md` `v2.1.0` (`APPROVED & LOCKED`).

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt và khóa SPEC.md v2.1.0 (`feat-004-online-booking`: BOOK-01..06, Pre-slotting 20p RAM, Slot Hold 5p, Lounge Pre-order 18+, Chemical Safety Alert & Allergy Profile, Fast-Track, Cancel/Reschedule + vi phạm 90d/30d, FE /book panel ←/→, /lookup, /account/bookings*).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T18:07:54+07:00
- Follow-up: `/add-execute --feature=feat-004-online-booking`
