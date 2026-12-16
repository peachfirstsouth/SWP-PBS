# PLAN.md — `feat-004-online-booking` (Phase 3: Online Booking, 20m Pre-slotting, Slot Hold, Lounge Pre-order & Chemical Safety — API v2.1)

> **Feature Slug:** `feat-004-online-booking`
> **Spec Reference:** `.sdd/features/feat-004-online-booking/SPEC.md` (`v2.1.0` — `DRAFT — PENDING HUMAN REVIEW`)
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED` on `2026-12-09T00:33:13+07:00`)
> **Status:** `DRAFT (PENDING HUMAN REVIEW)`
> **Updated At:** 2026-12-13

---

## 1. Architecture Profile Reference & Verified Commands

- **Profile:** `.sdd/architecture-profile.md` (`v1.0.0`, `APPROVED`).
- **Approved Bindings Used:**
  - **BE:** `.NET 8 LTS` (`net8.0`), 1-project Feature Slice (`pbs-be/Pbs.Api`), EF Core (`Microsoft.EntityFrameworkCore.SqlServer`), `AddRateLimiter` (`"booking-strict"`), `AddResponseCompression`, named `HttpClient("Turnstile")` (`15s` timeout), `IMemoryCache` (5m slot holds + guest rate window), `GuestCookieHelper`, `PolicyService` (27 keys), `xUnit` (`pbs-be/Pbs.Tests`).
  - **FE:** React 19 + TypeScript + Vite (`pbs-fe`), pure CSS Modules ("The Dark Room", zero transitions/animations), TanStack Query, Axios (`withCredentials: true`), Ponytail lite-code (~400 lines/file, smallest complete change, zero unnecessary wrappers).
  - **DB:** Existing `HalloBarberDb` V4.3 (29 tables, 27 `PolicySettings`, zero new schema changes in Phase 3).
- **Verified Commands (`ENG-03`):** `dotnet build pbs-be/Pbs.sln`, `dotnet test pbs-be/Pbs.sln`, `npm run lint`, `npx tsc --noEmit`, `npm run build` (`pbs-fe`).

---

## 2. Architectural Approach (API v2.1 + Ponytail Lite-Code)

### 2.1. Backend (`pbs-be/Pbs.Api/Features/Bookings/`) — 6 Endpoints + Pure RAM Engine
- **`SlotCalculator.cs` (~250 lines, Pure RAM):**
  - Accepts day snapshot (shifts/schedules, barbers, `BarberServices`, hard-locked bookings) PLUS active `SlotHoldRecord[]` from `IMemoryCache` (excluding caller's `excludeHoldToken`) and treats active holds identically to hard-locked intervals during 20m Pre-slotting (`MIN_SLOT_GAP_MINUTES = 40`, exact `20m` gap exception, 1–3 seat matching).
  - Includes a compact in-process `SlotHoldStore` (singleton backed by `IMemoryCache` + lock-protected token set per `(branchId, date)`) for `BOOK-06` (`HOLD` with TTL `SLOT_HOLD_MINUTES = 5`, `RELEASE`, and `GetActiveHolds(branchId, date, excludeToken)`). Zero extra abstractions or repositories.
- **`BookingService.cs` (~380 lines) + `BookingPreOrderHelper.cs` (~150 lines, if needed to stay <=400 lines):**
  - `BOOK-01` `POST /api/v1/bookings/slots`: single `AsNoTracking()` day load -> merge `SlotHoldStore.GetActiveHolds` -> `SlotCalculator.ComputeSlots`.
  - `BOOK-06` `POST /api/v1/bookings/slot-holds`: `[EnableRateLimiting("booking-strict")]`; `HOLD` validates inputs + runs `SlotCalculator` -> registers `IMemoryCache` hold (TTL `SLOT_HOLD_MINUTES`); `RELEASE` removes `holdToken`.
  - `BOOK-02` `POST /api/v1/bookings`: Guest anti-spam & Turnstile (`HttpClient("Turnstile")` `15s` timeout) **outside DB Tx** -> DB Tx: validate Guest/Customer caps, re-check `SlotCalculator` (excluding caller's `holdToken`), persist `Customers.AllergyTags`/`AllergyNote` & enforce `ChemicalAlertAck` if `HasChemical == 1`, validate & insert `Orders(Status='PREORDER_PENDING', StaffUserId=NULL)` + `OrderItems(PrepNote)` (check `IsPreorderable`, `StockQuantity >= qty` read-only, `confirmAge18`, `MAX_COCKTAILS_PER_GUEST`, `MAX_LOUNGE_ITEMS_PER_BOOKING`, **zero stock deduction**), persist `Bookings` + `BookingServices`, commit, release `holdToken`, set `pbs_guest_token` cookie.
  - `BOOK-03` `GET /api/v1/bookings/me` & `BOOK-04` `POST /api/v1/bookings/lookup`: project attached `Orders` + `OrderItems` into `preOrder` DTO; strictly omit `BarberNote`.
  - `BOOK-05` `PATCH /api/v1/bookings/me/{bookingId}`: `CANCEL` transitions booking to `CANCELLED`, auto-cancels attached `Orders(Status='CANCELLED')` without touching inventory, and applies 120m/3-in-30d/90d-lockout rules; `RESCHEDULE` (`CUSTOMER` only) preserves attached `preOrder`.
- **`BookingsController.cs` (~120 lines):** Thin controller with `// API_ID: BOOK-01..06` and `[EnableRateLimiting("booking-strict")]` on `BOOK-01`, `BOOK-02` (Guest), `BOOK-04`, `BOOK-06`.

### 2.2. Frontend (`pbs-fe`) — Ponytail (~400 Lines/File) + CSS Modules
- `src/types/bookings.ts` + `src/api/bookings.api.ts` (`// API_ID: BOOK-01..06`): 6 typed functions (`getSlots`, `createBooking`, `getMyBookings`, `lookupGuestBooking`, `patchMyBooking`, `manageSlotHold`).
- `src/features/booking/`:
  - `useBookingPage.ts` (~300 lines): TanStack Query (`CAT-01`, `CAT-02`, `CAT-03?preorderable=true`, `AUTH-06` Fast-Track auto-fill, `BOOK-01`, `BOOK-03` Guest F5 banner), `BOOK-06` 5m hold countdown + auto-release on change/unmount, category panel index state (`serviceCatIdx`, `loungeCatIdx`) preserving selections across panels, `BOOK-02` submission.
  - `BookingPanels.tsx` (~250 lines): reusable category panel renderer with `←` / `→` buttons and `index / total` badge for Service categories and Lounge categories (`Cocktail 18+`, `Mocktail & Coffee`, `Bánh nhẹ`), plus 18+ checkbox, allergy tags/note, and Chemical Safety Alert ack.
  - `BookingPage.tsx` (~280 lines) + `BookingPage.module.css`: pure JSX + pure CSS Modules ("The Dark Room", zero transitions/animations), 2-step Fast-Track layout for returning `CUSTOMER`, full flow for `Guest`/new customer, separated Service + Lounge subtotal breakdown.
- `src/features/booking-lookup/LookupPage.tsx` & `src/features/my-bookings/MyBookingsPages.tsx`: display attached `preOrder` summary, support `BOOK-05 CANCEL`/`RESCHEDULE`, omit `BarberNote`.

---

## 3. Components, Ownership & Exact File Paths

| Component | Layer / Role | Responsibility | File Path |
| :--- | :--- | :--- | :--- |
| Booking DTOs | BE Contract | Request/response DTOs for `BOOK-01..06` (`SlotHoldRequest/Response`, `PreOrderDto`, `RefreshmentInput`, `Allergy*`, `ChemicalAlertAck`, zero `BarberNote`) | `pbs-be/Pbs.Api/Features/Bookings/BookingDtos.cs` |
| Pre-slotting & Hold Store | BE Pure Domain | RAM 20m Pre-slotting deducting active holds + `SlotHoldStore` (`IMemoryCache` TTL `SLOT_HOLD_MINUTES`) | `pbs-be/Pbs.Api/Features/Bookings/SlotCalculator.cs` |
| Booking Service | BE Service | `BOOK-01..06`, single-query day load, Turnstile 15s outside Tx, Lounge pre-order validation/insert, Chemical Safety, Violation/Lockout | `pbs-be/Pbs.Api/Features/Bookings/BookingService.cs` |
| Bookings Controller | BE Interface | Thin HTTP routes `// API_ID: BOOK-01..06`, `"booking-strict"` rate limit, `GuestCookieHelper` | `pbs-be/Pbs.Api/Features/Bookings/BookingsController.cs` |
| DI Registration | BE Host | Register `SlotHoldStore` (Singleton) & `BookingService` (Scoped) | `pbs-be/Pbs.Api/Program.cs` |
| Phase 3 xUnit Tests | BE Test | 1 focused test per non-trivial logic: 40m/60m/20m pre-slotting, `BOOK-06` hold/release/deduction, Lounge 18+ & caps (0 stock deduct), Chemical ack, `BOOK-05` cancel/reschedule pre-order sync & 30d lockout, zero `barberNote` | `pbs-be/Pbs.Tests/Phase3BookingTests.cs` |
| FE Types & API | FE API Boundary | Types + `bookingsApi` (`// API_ID: BOOK-01..06`) + `X-Device-Fingerprint` | `pbs-fe/src/types/bookings.ts`<br>`pbs-fe/src/api/bookings.api.ts` |
| Online Booking `/book` | FE Feature UI | Fast-Track `AUTH-06`, Category panels `←`/`→` (`index / total`), 5m hold timer, Lounge 18+ & Chemical Safety, 3-row `:00/:20/:40` grid | `pbs-fe/src/features/booking/useBookingPage.ts`<br>`pbs-fe/src/features/booking/BookingPanels.tsx`<br>`pbs-fe/src/features/booking/BookingPage.tsx`<br>`pbs-fe/src/features/booking/BookingPage.module.css` |
| Lookup & My Bookings | FE Feature UI | `/lookup`, `/account/bookings`, `/account/bookings/:id` with `preOrder` display & `BOOK-05` | `pbs-fe/src/features/booking-lookup/LookupPage.tsx`<br>`pbs-fe/src/features/my-bookings/MyBookingsPages.tsx`<br>`pbs-fe/src/features/my-bookings/MyBookingsPages.module.css` |
| Router & Nav | FE Navigation | Wire `/book`, `/lookup`, `/account/bookings`, `/account/bookings/:id` | `pbs-fe/src/router.tsx`<br>`pbs-fe/src/layouts/Layouts.tsx` |

---

## 4. Data Flows

### 4.1. RAM Pre-slotting + 5m Hold (`BOOK-01`, `BOOK-06`)
```text
Browser (/book)
  ──► BOOK-01 POST /api/v1/bookings/slots ("booking-strict")
        -> 1 AsNoTracking() day load + SlotHoldStore.GetActiveHolds(branchId, date, excludeHoldToken)
        -> SlotCalculator.ComputeSlots() on RAM -> 3-row :00/:20/:40 grid
  ──► User picks slot -> BOOK-06 POST /api/v1/bookings/slot-holds (action: "HOLD")
        -> Validate + SlotCalculator -> IMemoryCache TTL 5m -> { holdToken, expiresAt } -> UI 05:00 timer
  ──► User changes slot / leaves -> BOOK-06 (action: "RELEASE", holdToken) -> evict immediately
```

### 4.2. Booking Creation with Lounge Pre-order & Chemical Safety (`BOOK-02`) & Self-Service (`BOOK-05`)
```text
Browser (/book)
  ──► BOOK-02 POST /api/v1/bookings:
        - Guest: Honeypot + Sliding Window + Turnstile HttpClient(15s) OUTSIDE DB Tx
        - DB Tx:
            1. Validate Guest/Customer caps + re-run SlotCalculator (excluding caller's holdToken)
            2. Persist Customers.AllergyTags/AllergyNote; if HasChemical && allergies -> require ChemicalAlertAck
            3. If refreshments[]: check IsPreorderable, StockQuantity>=qty (0 stock deduct), confirmAge18, caps (2/guest, 5/booking) -> insert Orders(PREORDER_PENDING) + OrderItems(PrepNote)
            4. Insert Bookings + BookingServices -> Commit -> release holdToken -> Set GuestCookie
  ──► BOOK-05 PATCH /api/v1/bookings/me/{bookingId}:
        - CANCEL: Booking CANCELLED + attached Orders CANCELLED (0 stock deduct) + violation/30d lockout
        - RESCHEDULE (CUSTOMER): >=120m, <2x, SlotCalculator -> update time/barber, keep attached preOrder
```

---

## 5. Risks & Mitigations

| # | Risk Category | Risk Description | Mitigation |
| :--- | :--- | :--- | :--- |
| 1 | **Self-Blocking Slot Hold** | User holds a slot via `BOOK-06` and then fails their own `BOOK-01`/`BOOK-02` check. | Pass `holdToken` (`excludeHoldToken`) on `BOOK-01`/`BOOK-02` so caller's own hold is excluded from conflicts and released on commit. |
| 2 | **Early Stock Lock on Pre-order** | Ghost online bookings deplete branch retail inventory. | `BOOK-02` only checks `StockQuantity >= qty` read-only and creates `Orders(PREORDER_PENDING)` with zero `BranchInventories` write; stock deducts strictly at Phase 5 payment. |
| 3 | **Auth Branching & `BarberNote` Leak** | Non-`CUSTOMER` JWT hits Guest branch, Guest triggers `RESCHEDULE`, or `BarberNote` leaks. | Explicit `if (currentUser.IsAuthenticated)` role check; `BookingDto` has no `BarberNote` property; asserted in `Phase3BookingTests.cs`. |
| 4 | **Turnstile Holding DB Locks** | Slow Turnstile holds SQL transaction open. | Named `HttpClient("Turnstile")` (`Timeout = 15s`) always completes before `BeginTransactionAsync()`. |

---

## 6. Plan Definition of Done (DoD)

- [x] Khớp 100% `SPEC.md` `v2.1.0`, `docs/BUSINESS_SPEC_V4.3.md`, `docs/API_REGISTRY.md` `v2.1.0` (`BOOK-01..06`), và `docs/FRONTEND_STANDARDS.md` (§6.1, §7.5).
- [x] Tuân thủ Ponytail lite-code (~400 dòng/file, không abstraction thừa, 1 test nhỏ cho mỗi logic quan trọng).
- [x] `TASKS.md` đã được tái sinh ở trạng thái `DRAFT (PENDING HUMAN REVIEW)` khớp `v2.1.0`.
- [ ] `Human Final Review` đạt `APPROVED`.

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-004-online-booking/PLAN.md` (`v2.1.0` — Phase 3 Architecture Plan)
- Recommendation: Human Director phê duyệt `SPEC.md`, `PLAN.md`, và `TASKS.md` `v2.1.0` để triển khai Phase 3.
- Evidence: `.sdd/features/feat-004-online-booking/SPEC.md` (`v2.1.0`), `docs/API_REGISTRY.md` (`v2.1.0`), `docs/FRONTEND_STANDARDS.md`.
- Required human decision: Phê duyệt `PLAN.md` `v2.1.0`.

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt PLAN.md v2.1.0 cho `feat-004-online-booking` (Phase 3 — BOOK-01..06, Ponytail lite-code).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T18:07:54+07:00
- Follow-up: Thực thi `TASKS.md` (`TASK-001..TASK-005`).
