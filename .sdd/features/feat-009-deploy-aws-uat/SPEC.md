# SPEC.md — `feat-009-deploy-aws-uat` (Phase 8: AWS EC2/RDS Deployment, Nginx Hardening & V4.3 / API v2.1.0 UAT)

> **Feature Slug:** `feat-009-deploy-aws-uat`
> **Version:** `2.1.0` (SemVer — Minor Expansion for V4.3 & API v2.1.0)
> **Status:** `APPROVED & LOCKED`
> **Spec Depth:** `Formal` (Production Reverse Proxy rate limiting including `BOOK-06` & JSON Gzip compression, persistent DataProtection keys, secret-free `deploy/` package, and full UAT verification of all 29 tables, 27 `PolicySettings`, 68 REST endpoints + 1 SignalR Hub + V4.3 workflows + 4 performance/resilience NFRs)
> **Architecture Profile:** `.sdd/architecture-profile.md` (`v1.0.0` — `APPROVED`)
> **Single Source of Truth:** `docs/BUSINESS_SPEC_V4.3.md` (29 tables, 27 `PolicySettings`), `docs/API_REGISTRY.md` (`v2.1.0` — `68` REST Endpoints + `1` SignalR Hub + 4 Performance/Resilience Rules), `docs/FRONTEND_STANDARDS.md`, `docs/IMPLEMENTATION_PLAN.md` (Phase 8)

---

## 1. Context & Goal

Package and verify the production deployment of Hallo Barber (`pbs-be` + `pbs-fe`) on a single AWS EC2 (Ubuntu 24.04 LTS, `Asia/Ho_Chi_Minh`) + AWS RDS SQL Server (`SE Asia Standard Time`) behind Cloudflare DNS/WAF/Turnstile and Nginx, enforcing all **API v2.1.0 performance & resilience rules**, **Ponytail lite-code maintainability** (smallest complete deployment scripts/configs, zero unnecessary wrappers, explicit validation), and validating all **29 SQL tables, 27 `PolicySettings`, 68 REST endpoints + 1 SignalR Hub (`HUB-01`) + V4.3 end-to-end flows**.

---

## 2. Actors & Roles

| Actor | Responsibility |
| :--- | :--- |
| DevOps / Human Director | Provisions AWS RDS/EC2, configures `/etc/pbs/pbs.env` (real secrets outside repo), runs `deploy/deploy.sh`, and executes UAT sign-off. |
| `Nginx` Reverse Proxy | Terminates origin traffic, serves SPA + `/uploads/` + `/mediapipe/`, enforces `limit_req` rate limits (including `BOOK-06`) & `gzip on` for `/api/v1/*`, proxies `/api/v1/*` and `/hubs/*` WebSockets to Kestrel (`127.0.0.1:5000`). |
| `Pbs.Api` (`systemd`) | Single ASP.NET Core process running REST API (`68` endpoints), SignalR `HUB-01`, `IMemoryCache` (27 `PolicySettings`, POS PayOS 15m cart, `BOOK-06` 5m slot holds, public catalog cache), `AddRateLimiter`, `AddResponseCompression`, named `15s` `HttpClient`s, and `MinuteCronWorker`. |

---

## 3. Functional Requirements (EARS Notation)

- **REQ-001 (Reverse Proxy & Forwarded Headers):** WHEN `Pbs.Api` runs behind Nginx on loopback (`127.0.0.1`), the system SHALL process `X-Forwarded-For` and `X-Forwarded-Proto` via `UseForwardedHeaders` at the start of the middleware pipeline so `RemoteIpAddress` and `Request.Scheme` reflect the real client IP and HTTPS protocol (for Rate Limiting and `Secure` `pbs_guest_token` cookies).
- **REQ-002 (Persistent DataProtection Keys):** WHEN `DataProtection:KeyDirectory` is configured in production, the system SHALL persist ASP.NET Core Data Protection keys to that directory so `pbs_guest_token` cookies survive `systemd` restarts.
- **REQ-003 (Nginx Rate Limiting — `limit_req_zone` / `limit_req`):** `deploy/nginx-pbs.conf` SHALL define `limit_req_zone` directives (keyed by client IP / `CF-Connecting-IP` fallback `$binary_remote_addr`) and apply `limit_req` with HTTP `429` status on:
  - Public APIs (`/api/v1/public/*` — `CAT-01..06`).
  - Slot calculation, slot holds, and Guest booking/lookup (`BOOK-01`: `/api/v1/bookings/slots`, **`BOOK-06`: `/api/v1/bookings/slot-holds`**, `BOOK-02`: `/api/v1/bookings`, `BOOK-04`: `/api/v1/bookings/lookup`).
  - Auth sensitive endpoints (`AUTH-01`: `/api/v1/auth/otp`, `AUTH-03`: `/api/v1/auth/token`).
- **REQ-004 (Nginx JSON Compression & Static/WebSocket Routing):** `deploy/nginx-pbs.conf` SHALL enable `gzip on;` with `gzip_types application/json application/javascript text/css text/plain image/svg+xml;` covering all `/api/v1/*` JSON responses, route `/` (SPA fallback), `/uploads/`, `/mediapipe/` (`.wasm`/`.task` caching for offline `/styles`), and `/hubs/` (WebSocket `Upgrade`/`Connection` headers for `HUB-01`), and forward `CF-Connecting-IP` / `X-Forwarded-For`.
- **REQ-005 (Secret-Free Deployment Artifacts):** The repository SHALL provide ready-to-use, secret-free deployment artifacts under `deploy/`: `pbs-api.service`, `pbs.env.example`, `nginx-pbs.conf`, `deploy.sh`, and `DEPLOYMENT_AND_UAT.md`.
- **REQ-006 (V4.3 & API v2.1.0 UAT Checklist — 29 Tables, 27 Policies, 68 Endpoints + 1 Hub + V4.3 Flows + 4 NFRs):** `deploy/DEPLOYMENT_AND_UAT.md` SHALL contain an end-to-end UAT checklist verifying:
  1. **Database & Seed:** Exact **29 SQL tables** (including `ShiftSwapRequests`) and **27 `PolicySettings`** on AWS RDS (`Time Zone = SE Asia Standard Time`).
  2. **Complete API Surface:** All **68 REST endpoints** (`AUTH`: 7, `CAT`: 6, `BOOK`: 6, `REC`: 7, `PAY`: 4, `INV`: 3, `HR`: 8, `CNT`: 7, `RPT`: 2, `ADM`: 18) + **1 SignalR Hub (`HUB-01`)** + offline `/styles` AI face scan (0 image upload requests).
  3. **V4.3 Feature UAT Scenarios:**
     - **Lounge Pre-order 18+:** Pre-order Cocktail (18+ confirmation, `MAX_COCKTAILS_PER_GUEST = 2`, `MAX_LOUNGE_ITEMS_PER_BOOKING = 5`) without stock deduction at booking -> `MARK_LOUNGE_SERVED` at reception -> atomic stock deduction + dual `Payments(BOOKING + POS)` on checkout; auto-cancel on booking cancel/no-show.
     - **Chemical Safety Alert:** Customer `allergyTags`/`allergyNote` (`AUTH-06/07`) + `Services.HasChemical` triggers booking confirmation (`chemicalAlertAck`) and red `chemicalSafetyAlert` badge on Reception & Barber views (`REC-01`/`REC-03`).
     - **Slot Hold 5p (`BOOK-06`):** `HOLD` locks slot for `SLOT_HOLD_MINUTES = 5` in `IMemoryCache` (excluded from `BOOK-01` for other sessions), consumed by `BOOK-02` or released via `RELEASE`.
     - **Pause Walk-in (`REC-07`):** `BM`/`ADMIN` toggles `PAUSE_WALKIN` -> `REC-04` blocks walk-in creation for today.
     - **Handover Note (`REC-07`):** `STAFF`/`BM` saves (`SAVE_HANDOVER`) and acknowledges (`ACK_HANDOVER`) daily shift handover note visible on `REC-01`.
     - **Shift Swap 3-Step (`HR-01?view=swaps`, `HR-07`, `HR-08`):** `PENDING_PEER -> PENDING_MANAGER -> APPROVED` (overlap, lunch-break, and assigned-booking guards + atomic `WorkSchedules` swap + `Notifications`).
     - **Barber Retention Rate (`RPT-01?type=productivity`):** Verified `retentionRate` `%` calculation alongside 3 fixed time axes and `RPT-02` commission privacy.
     - **`/book` Category Panel `←`/`→` Navigation:** Each service category & Lounge group renders as a discrete panel with `←`/`→` navigation preserving selected items across panels.
  4. **All 4 API v2.1.0 Performance & Resilience NFRs:**
     - Rate Limiting (`AddRateLimiter` + Nginx `limit_req` returning HTTP `429`, including `BOOK-06`).
     - Response Compression (`Content-Encoding: gzip` or `br` on `/api/v1/*` JSON).
     - Public Catalog Caching (`CAT-01..02`, `CAT-05..06` `IMemoryCache` + `Cache-Control` + automatic cache eviction on `ADM-*` / `CNT-03..04`).
     - HttpClient Hard Timeout (`15s` on PayOS & Turnstile, strictly outside DB Transactions).
- **REQ-007 (Release Build & Publish Gate):** Both `pbs-be` (`dotnet test`, `dotnet publish -c Release`) and `pbs-fe` (`npm run lint`, `npx tsc --noEmit`, `npm run build`) SHALL pass with 0 errors.

---

## 4. Non-Functional Requirements (Measurable — API v2.1 Performance & Resilience)

- **NFR-001 (Rate Limiting Defense-in-Depth — API v2.1 Rule #1):** Both Nginx (`limit_req` -> `429`) and ASP.NET Core (`AddRateLimiter` -> `429 RATE_LIMITED`) protect `BOOK-01`, `BOOK-02`, `BOOK-04`, **`BOOK-06`**, `AUTH-01`, `AUTH-03`, and `/api/v1/public/*`.
- **NFR-002 (Response Compression — API v2.1 Rule #2):** Nginx `gzip on` + ASP.NET Core Gzip/Brotli compress `/api/v1/*` JSON payloads.
- **NFR-003 (Public Catalog Caching & Eviction — API v2.1 Rule #3):** `CAT-01..02` and `CAT-05..06` return `Cache-Control` headers and reflect updates immediately after `ADM-*` or `CNT-03..04` eviction.
- **NFR-004 (HttpClient `15s` Hard Timeout — API v2.1 Rule #4):** Outbound PayOS and Turnstile HTTP clients enforce `15s` timeout and never execute inside a DB Transaction.
- **NFR-005 (Zero Secrets & Ponytail Clarity):** `deploy/pbs.env.example` and all `deploy/*` files contain placeholder values only (zero real credentials/keys) and remain concise, readable, and directly executable.

---

## 5. Data & API Contract Summary (API v2.1.0)

- **New APIs:** None (`0` unregistered routes added).
- **Verified Surface:** Full `docs/API_REGISTRY.md` `v2.1.0` (`68` REST endpoints + `HUB-01`).
- **Database:** Existing **29-table** `HalloBarberDb` (**27 `PolicySettings`**) deployed on AWS RDS SQL Server (`Time Zone = SE Asia Standard Time`).

---

## 6. Acceptance Criteria (BDD) & Definition of Done (DoD)

- **AC-01 (Backend Hardening):** `Program.cs` registers `ForwardedHeadersOptions`, optional `DataProtection:KeyDirectory`, `AddRateLimiter` (including `BOOK-06`), `AddResponseCompression`, and named `15s` `HttpClient`s without adding any unregistered route.
- **AC-02 (Nginx Rate Limiting & Gzip):** `deploy/nginx-pbs.conf` configures `limit_req_zone` + `limit_req` (status `429`) for `/api/v1/public/*`, `BOOK-01` (`/api/v1/bookings/slots`), **`BOOK-06` (`/api/v1/bookings/slot-holds`)**, `BOOK-02`/`BOOK-04` (`/api/v1/bookings*`), `AUTH-01` (`/api/v1/auth/otp`), and `AUTH-03` (`/api/v1/auth/token`), enables `gzip on` for `application/json` on `/api/v1/*`, routes `/`, `/uploads/`, `/mediapipe/`, `/api/v1/`, and `/hubs/` (WebSocket Upgrade).
- **AC-03 (Secret-Free Env & Complete V4.3 UAT Checklist):** `deploy/pbs.env.example` documents every config key with placeholders only; `deploy/DEPLOYMENT_AND_UAT.md` covers all 29 tables, 27 `PolicySettings`, 68 REST endpoints, `HUB-01`, all V4.3 scenarios (Lounge Pre-order 18+, Chemical Safety Alert, Slot Hold 5p, Pause Walk-in, Handover Note, Shift Swap 3-step, Barber Retention Rate, `/book` `←`/`→` panels), and all 4 performance/resilience NFRs.
- **AC-04 (Release Gate):** `dotnet test pbs-be/Pbs.sln`, `dotnet publish pbs-be/Pbs.Api/Pbs.Api.csproj -c Release`, `npm run lint`, `npx tsc --noEmit`, and `npm run build` all pass with 0 errors.
- **DoD:** All `deploy/*` artifacts verified secret-free, `AC-01..AC-04` satisfied, and execution review recorded.

---

## 7. Out of Scope

- Multi-node Kubernetes/Redis/Load Balancer scaling (architecture is fixed to single EC2 + single RDS MSSQL).

---

## Migration, Rollback & Risk (v2.1.0 Minor Expansion)

- **Migration Strategy:** Update `deploy/nginx-pbs.conf` to include `BOOK-06` (`/api/v1/bookings/slot-holds`) in `zone=pbs_slots`, and expand `deploy/DEPLOYMENT_AND_UAT.md` to verify all V4.3 + API v2.1.0 deliverables (29 tables, 27 policies, 68 REST + 1 Hub).
- **Rollback Plan:** Keep AWS RDS `HalloBarberDb` intact and revert `deploy/nginx-pbs.conf` and `deploy/DEPLOYMENT_AND_UAT.md` to `v2.0.0` if rejected.
- **Key Risks:**
  1. Overly strict `limit_req` burst settings on `BOOK-06` blocking legitimate users changing time slots on `/book` — mitigated by placing `/api/v1/bookings/slot-holds` in `zone=pbs_slots` with a tuned burst + `nodelay`.
  2. Double compression or BREACH concerns — mitigated by compressing JSON API responses at Nginx/Kestrel cleanly with `gzip_proxied any`.
  3. Restarting `pbs-api.service` during peak hours clears in-memory `BOOK-06` 5m slot holds and `PAY-01` 15m POS PayOS carts — mitigated by documenting off-peak deploy window in `deploy/DEPLOYMENT_AND_UAT.md`.

---

## Changelog

### v2.1.0 (2026-12-13)
- **V4.3 & API v2.1.0 Deployment & UAT Update:**
  - Extended Nginx `limit_req` (`REQ-003`, `NFR-001`, `AC-02`) to explicitly cover `BOOK-06` (`/api/v1/bookings/slot-holds`) alongside `BOOK-01/02/04`, `AUTH-01/03`, and `/api/v1/public/*`.
  - Updated UAT checklist (`REQ-006`, `AC-03`) to verify **29 tables, 27 `PolicySettings`, 68 REST Endpoints + 1 Hub**, Lounge Pre-order 18+, Chemical Safety Alert, Slot Hold 5p, Pause Walk-in, Handover Note, Shift Swap 3-step, Barber Retention Rate, and `/book` category panel `←`/`→`.

### v2.0.0 (2026-12-10)
- **Major Breaking Change (API v2.0 Hardening & UAT):** Added Nginx `limit_req` (`429`), `gzip on`, and 64-endpoint UAT checklist + 4 performance/resilience NFRs.

### v1.0.0 (2026-12-09)
- Initial Phase 8 DevOps packaging & UAT specification.

---

## AI Agent Recommendation
- Status: PENDING HUMAN REVIEW
- Scope: `.sdd/features/feat-009-deploy-aws-uat/SPEC.md` (`v2.1.0`, `DRAFT`)
- Recommendation: Review and approve `SPEC.md` `v2.1.0` alongside `PLAN.md` `v2.1.0` and `TASKS.md` `v2.1.0`.
- Evidence: `docs/BUSINESS_SPEC_V4.3.md` (29 tables, 27 `PolicySettings`), `docs/API_REGISTRY.md` (`v2.1.0` — 68 REST endpoints + 1 Hub + 4 Performance/Resilience Rules), `docs/FRONTEND_STANDARDS.md` (§7.5).
- Risks and assumptions: Cloudflare forwards real client IP via `CF-Connecting-IP` / `X-Forwarded-For` to Nginx; deploys happen outside peak hours to avoid dropping 5m slot holds and 15m POS PayOS carts in `IMemoryCache`.
- Required human decision: Approve `SPEC.md`, `PLAN.md`, and `TASKS.md` (`v2.1.0`) via `/sdd-review`.

## Human Final Review
- Status: APPROVED
- Decision: Đã duyệt `SPEC.md` `v2.1.0` (`REQ-001..007`, `AC-01..04`, Nginx `limit_req` gồm `BOOK-06`, `gzip on`, `UseForwardedHeaders`, `DataProtection:KeyDirectory`, UAT V4.3 29 bảng / 27 policies / 68 REST + 1 Hub) và khóa đặc tả Phase 8.
- Reviewer: Nam, Human Director
- Reviewed at: 2026-12-13T23:07:39+07:00
- Follow-up: Duyệt `PLAN.md`, `TASKS.md` và thực thi `TASK-001..TASK-004`.
