# PLAN.md — `feat-006-payments-pos-inventory` (Phase 5: Payments, Combined Booking+Lounge Checkout, Physical Vouchers, POS & Branch Inventory — API v2.1)

> **Feature Slug:** `feat-006-payments-pos-inventory`
> **Spec Reference:** `.sdd/features/feat-006-payments-pos-inventory/SPEC.md` (`v2.1.0` — `DRAFT — PENDING HUMAN REVIEW`)
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED` on `2026-12-09T00:33:13+07:00`)
> **Status:** `DRAFT (PENDING HUMAN REVIEW)`
> **Updated At:** 2026-12-13

---

## 1. Architecture Profile Reference & Verified Commands

- **Profile:** `.sdd/architecture-profile.md` (`v1.0.0`, `APPROVED`).
- **Approved Bindings Used:**
  - **BE:** `.NET 8 LTS` (`net8.0`), 1-project Feature Slice (`pbs-be/Pbs.Api`), EF Core (`Microsoft.EntityFrameworkCore.SqlServer`), named `HttpClient("PayOS")` (`Timeout = 15s`), `IMemoryCache` (PayOS booking 30m & POS cart 15m TTL), Response Compression, `IReceptionNotifier` (`HUB-01`), `PolicyService`, `xUnit` (`pbs-be/Pbs.Tests`).
  - **FE:** React 19 + TypeScript + Vite (`pbs-fe`), pure CSS Modules ("The Dark Room", zero transitions/animations), TanStack Query, Axios (`withCredentials: true`), Ponytail lite-code (~400 lines/file, smallest complete change, zero unnecessary wrappers).
  - **DB:** Existing `HalloBarberDb` V4.3 (29 tables, zero new schema changes in Phase 5).
- **Verified Commands (`ENG-03`):** `dotnet build pbs-be/Pbs.sln`, `dotnet test pbs-be/Pbs.sln`, `npm run lint`, `npx tsc --noEmit`, `npm run build` (`pbs-fe`).

---

## 2. Architectural Approach (API v2.1 + Ponytail Lite-Code)

### 2.1. Backend (`pbs-be/Pbs.Api/`) — 3 Clean Feature Slices + Shared PayOS Client
1. **`Features/Payments/` (`PAY-01`, `PAY-02`, `PAY-03`):**
   - `PaymentDtos.cs` (~150 lines): `CreatePaymentRequest` (`Purpose: BOOKING|POS`, `Method: CASH|PAYOS`), `PayosWebhookRequest`, `PayosStatusResponse`, `PaymentListItemDto`, and `PendingPayosEntry` (`Purpose`, `BookingId?`, `PreOrderId?`, `PosCart?`, `BranchId`, `StaffUserId`).
   - `PayosHelper.cs` (~150 lines): HMAC-SHA256 builder/verifier, `ValidateVoucherDiscount(...)` shared by `PaymentService` and `PosService`, and `CreatePayosLinkAsync(...)` using `IHttpClientFactory.CreateClient("PayOS")` (`15s` hard timeout -> `504 EXTERNAL_SERVICE_TIMEOUT`; dev deterministic mock when credentials empty).
   - `PaymentService.cs` (~380 lines):
     - Shared private helper `FinalizeBookingAndPreOrderInTxAsync(booking, method, payosOrderCode, staffUserId)`:
       1. Finalizes `Booking` (`COMPLETED`, `CompletedAt = NOW`, 10% `CommissionAmount` on `Booking.FinalAmount` service net ONLY, `CompletedBookingCount++`) + inserts `Payments (Purpose = 'BOOKING', BookingId = booking.BookingId, OrderId = NULL, PayosOrderCode = payosOrderCode)`.
       2. Checks for attached `Orders` (`BookingId == booking.BookingId && Status IN ('PREORDER_PENDING', 'LOUNGE_SERVED')`). If found: verifies & deducts `BranchInventories.StockQuantity >= qty` for each `OrderItems`, inserts `InventoryTransactions (Type = 'SALE', QuantityDelta = -qty)`, sets `Orders.Status = 'COMPLETED'` & `Orders.StaffUserId = staffUserId`, and inserts a **2nd `Payments` row** (`Purpose = 'POS', BookingId = NULL, OrderId = order.OrderId, Method = method, Amount = order.FinalAmount`) preserving SQL `CHECK Exclusive Arc`.
     - `CreatePaymentAsync` (`PAY-01`):
       - `BOOKING + CASH`: 1 DB Tx -> voucher cap -> `FinalizeBookingAndPreOrderInTxAsync` -> commit -> `HUB-01`.
       - `BOOKING + PAYOS`: validate voucher + read-only stock check for attached `preOrder` -> save booking discount preview (no Tx held) -> `PayosHelper.CreatePayosLinkAsync` (`15s` timeout) for `Booking.FinalAmount + (preOrder?.FinalAmount ?? 0)` -> cache `PendingPayosEntry` (30m TTL).
       - `POS + CASH` / `POS + PAYOS`: delegate to `PosService`.
     - `HandlePayosWebhookAsync` (`PAY-02`): verify HMAC-SHA256 -> check idempotency (`Payments.AnyAsync(p => p.PayosOrderCode == orderCode)`) -> 1 DB Tx calling `FinalizeBookingAndPreOrderInTxAsync` (`BOOKING`) or `PosService.FinalizePayosOrderInTxAsync` (`POS`) -> commit -> `HUB-01` (if `BOOKING`).
     - `GetPaymentsOrStatusAsync` (`PAY-03`): `?payosOrderCode=` status check or branch-scoped paginated `Payments` (`AsNoTracking()`).
   - `PaymentsController.cs` (~90 lines): `// API_ID: PAY-01`, `PAY-02`, `PAY-03`.
2. **`Features/Pos/` (`PAY-04` + POS helpers for `PAY-01`):**
   - `PosDtos.cs`, `PosService.cs` (~260 lines), `PosController.cs` (`// API_ID: PAY-04`).
3. **`Features/Inventory/` (`INV-01..03`):**
   - `InventoryDtos.cs`, `InventoryService.cs` (~300 lines), `InventoryController.cs` (`// API_ID: INV-01..03`).

### 2.2. Frontend (`pbs-fe/`) — Ponytail (~400 Lines/File) + CSS Modules
- `src/types/payments.ts`, `src/api/payments.api.ts` (`// API_ID: PAY-01`, `PAY-03`, `PAY-04`), `src/api/inventory.api.ts` (`// API_ID: INV-01..03`).
- `src/features/payments/CollectBookingModal.tsx`: displays separated Service Subtotal − Voucher Discount + Attached Lounge Pre-order items/subtotal = Grand Total; executes `PAY-01 (BOOKING, CASH|PAYOS)` + `PAY-03?payosOrderCode=` polling.
- `src/features/payments/PaymentsPage.tsx`, `src/features/pos/{PosPage,OrdersPage}.tsx`, `src/features/inventory/{InventoryPage,StockInPage}.tsx`.

---

## 3. Components, Ownership & Exact File Paths

| Component | Layer / Role | Responsibility | File Path |
| :--- | :--- | :--- | :--- |
| Payments Slice | BE Feature Slice | `PAY-01..03`, `HttpClient("PayOS")` `15s` timeout, HMAC-SHA256, combined Booking+Lounge finalization (2 `Payments` rows, 10% service-only commission) | `pbs-be/Pbs.Api/Features/Payments/PaymentDtos.cs`<br>`pbs-be/Pbs.Api/Features/Payments/PayosHelper.cs`<br>`pbs-be/Pbs.Api/Features/Payments/PaymentService.cs`<br>`pbs-be/Pbs.Api/Features/Payments/PaymentsController.cs` |
| POS Slice | BE Feature Slice | `PAY-04` + standalone POS Cash/PayOS helpers (15m `IMemoryCache` cart, `UnitCost` snapshot) | `pbs-be/Pbs.Api/Features/Pos/PosDtos.cs`<br>`pbs-be/Pbs.Api/Features/Pos/PosService.cs`<br>`pbs-be/Pbs.Api/Features/Pos/PosController.cs` |
| Inventory Slice | BE Feature Slice | `INV-01..03`, unified transactional `POST /inventory/transactions`, Ledger & Imbalance audit | `pbs-be/Pbs.Api/Features/Inventory/InventoryDtos.cs`<br>`pbs-be/Pbs.Api/Features/Inventory/InventoryService.cs`<br>`pbs-be/Pbs.Api/Features/Inventory/InventoryController.cs` |
| Host DI & Tests | BE Host + xUnit | Register `HttpClient("PayOS")` (`15s`) & services in `Program.cs`; focused `Phase5PaymentTests.cs` | `pbs-be/Pbs.Api/Program.cs`<br>`pbs-be/Pbs.Tests/Phase5PaymentTests.cs` |
| FE API & Screens | FE API + UI + Nav | `payments.api.ts`, `inventory.api.ts`, `CollectBookingModal` (Service + Lounge breakdown), `/console/payments`, `/console/pos`, `/console/orders`, `/console/inventory*`, `router.tsx`, `Layouts.tsx` | `pbs-fe/src/types/payments.ts`<br>`pbs-fe/src/api/payments.api.ts`<br>`pbs-fe/src/api/inventory.api.ts`<br>`pbs-fe/src/features/payments/CollectBookingModal.tsx`<br>`pbs-fe/src/features/payments/PaymentsPage.tsx`<br>`pbs-fe/src/features/pos/PosPage.tsx`<br>`pbs-fe/src/features/pos/PosPage.module.css`<br>`pbs-fe/src/features/pos/OrdersPage.tsx`<br>`pbs-fe/src/features/inventory/InventoryPage.tsx`<br>`pbs-fe/src/features/inventory/StockInPage.tsx`<br>`pbs-fe/src/router.tsx`<br>`pbs-fe/src/layouts/Layouts.tsx` |

---

## 4. Risks & Mitigations

| # | Risk Category | Risk Description | Mitigation |
| :--- | :--- | :--- | :--- |
| 1 | **Commission Polluted by Lounge Pre-order** | 10% barber commission accidentally includes Cocktail/Bánh amount. | `CommissionAmount` computes strictly from `Booking.FinalAmount` (`Booking.Subtotal - Booking.DiscountAmount`) and never adds `Order.FinalAmount`; verified in `Phase5PaymentTests.cs`. |
| 2 | **Exclusive Arc Violation** | Single `Payments` row tries to reference both `BookingId` and `OrderId`. | Always insert 2 distinct `Payments` rows (1 `BOOKING` with `OrderId = NULL`, 1 `POS` with `BookingId = NULL`) in the same DB Transaction. |
| 3 | **External HTTP Inside DB Tx** | Slow PayOS API holds SQL transaction open. | `HttpClient("PayOS")` (`Timeout = 15s`) always executes strictly outside `BeginTransactionAsync()`. |
| 4 | **Webhook Replay / Negative Stock** | Duplicate PayOS webhook or concurrent stock drain. | Idempotency check on `Payments.PayosOrderCode` + `StockQuantity >= qty` inside DB Tx + SQL `CHECK (StockQuantity >= 0)`. |

---

## 5. Planning DoD

- [x] Khớp 100% `SPEC.md` `v2.1.0`, `docs/BUSINESS_SPEC_V4.3.md`, và `docs/API_REGISTRY.md` `v2.1.0` (`PAY-01..04`, `INV-01..03`).
- [x] Tuân thủ Ponytail lite-code (~400 dòng/file, không abstraction thừa).
- [x] `TASKS.md` đã được tái sinh ở trạng thái `DRAFT (PENDING HUMAN REVIEW)` khớp `v2.1.0`.
- [ ] `Human Final Review` đạt `APPROVED`.

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-006-payments-pos-inventory/PLAN.md` (`v2.1.0` — Phase 5 Architecture Plan)
- Recommendation: Human Director phê duyệt `SPEC.md`, `PLAN.md`, và `TASKS.md` `v2.1.0` để triển khai Phase 5.
- Evidence: `.sdd/features/feat-006-payments-pos-inventory/SPEC.md` (`v2.1.0`), `docs/API_REGISTRY.md` (`v2.1.0`).
- Required human decision: Phê duyệt `PLAN.md` `v2.1.0`.

## Human Final Review
- Status: APPROVED
- Decision: Phê duyệt PLAN.md v2.1.0 cho `feat-006-payments-pos-inventory` (Phase 5 — PAY-01..04, INV-01..03).
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T19:40:24+07:00
- Follow-up: Chờ lệnh Human Director để bắt đầu triển khai `TASKS.md`.
