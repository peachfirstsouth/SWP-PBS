# .sdd — Spec-Driven & Agent-Driven Development Workspace (Hallo Barber PBS)

Thư mục `.sdd/` lưu trữ toàn bộ nguồn sự thật về quy trình SDD + ADD, Architecture Profile, ràng buộc hệ thống, danh mục feature và biên bản phê duyệt của Human Director.

## Cấu trúc thư mục

- `.sdd/architecture-profile.md` — Nguồn sự thật duy nhất về technology binding & verification command.
- `.sdd/shared_context.md` — Hợp đồng dùng chung, thuật ngữ lõi và liên kết tới 4 tài liệu gốc trong `docs/`.
- `.sdd/mcp-config.yaml` — Cấu hình MCP server phục vụ phiên làm việc.
- `.sdd/constraints/` — Ràng buộc toàn cục (`global.md`), nghiệp vụ (`business.md`) và an toàn (`safety.md`).
- `.sdd/features/<feature-slug>/` — Artifact theo từng feature (`CONTEXT.md`, `SPEC.md`, `PLAN.md`, `TASKS.md`).
- `.sdd/reviews/` — Báo cáo AI Recommendation & Human Final Review cho các hoạt động ngoài feature (`init.md`, `sync.md`, audit, adopt...).
- `.sdd/rfcs/` — Đề xuất thay đổi `CONSTITUTION.md` hoặc kiến trúc nền tảng.

## Quy trình chuẩn cho mỗi Feature

1. `/sdd-context --feature=feat-001-<feature-name>` — Khám phá ngữ cảnh (`CONTEXT.md`).
2. `/sdd-spec --feature=feat-001-<feature-name>` — Viết đặc tả EARS + BDD + DoD (`SPEC.md`).
3. `/sdd-review` — Human Director duyệt `SPEC.md` (`APPROVED & LOCKED`).
4. `/sdd-plan --feature=feat-001-<feature-name>` — Thiết kế kỹ thuật theo `architecture-profile.md` đã `APPROVED` (`PLAN.md`).
5. `/sdd-tasks --feature=feat-001-<feature-name>` — Phân rã task có ownership & verification command (`TASKS.md`).
6. `/add-execute --feature=feat-001-<feature-name>` — Thực thi và kiểm định theo verification gate.

## Master Feature Registry (V4.3 — API v2.1.0 — 68 REST Endpoints + 1 SignalR Hub)

| Feature Slug | Phase (IMPLEMENTATION_PLAN) | API Scope (v2.1.0) | Status | Spec Version | Review |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `feat-001-db-schema-seed` | Phase 0 — Database Schema & Seed | *(SQL Scripts V4.3: 29 bảng = 28 cũ + `ShiftSwapRequests`, 27 PolicySettings)* | `DONE` | `1.2.0` | `APPROVED` |
| `feat-002-be-fe-skeleton-auth` | Phase 1 — BE/FE Skeleton & Auth | `AUTH-01..07` (+ Allergy Profile), `ADM-15..16` (27 Policy) | `DONE` | `2.1.0` | `APPROVED` |
| `feat-003-catalog-admin-styles` | Phase 2 — Catalog, Admin & AI Face Scan | `CAT-01..06` (+ `hasChemical`, `preorderable`), `ADM-01..14`, `HR-01`, `CNT-05` | `DONE` | `2.1.0` | `APPROVED` |
| `feat-004-online-booking` | Phase 3 — Online Booking, Lounge Pre-order & Slot Hold | `BOOK-01..06` (+ Slot Hold 5p, Lounge Pre-order 18+, Chemical Alert, Fast-Track) | `DONE` | `2.1.0` | `APPROVED` |
| `feat-005-reception-barber-realtime` | Phase 4 — Reception, Walk-in, SignalR & Barber | `REC-01..07` (+ Lounge Queue, Early Pull-Up, Pause Walk-in, Handover Note), `HUB-01`, `ADM-17..18` | `DONE` | `2.1.0` | `APPROVED` |
| `feat-006-payments-pos-inventory` | Phase 5 — Payments, Vouchers, POS & Inventory | `PAY-01..04` (+ chốt gộp Pre-order Lounge & trừ kho), `INV-01..03` | `DONE` | `2.1.0` | `APPROVED` |
| `feat-007-rosters-leaves-blog` | Phase 6 — Rosters, Shift Swap, Leaves, Blog & Notifications | `HR-01..08` (+ Đổi ca chéo 3 bước), `CNT-01..04`, `CNT-06..07` | `DONE` | `2.1.0` | `APPROVED` |
| `feat-008-reports-leaderboard` | Phase 7 — 2-Tier Reports, Retention & Leaderboard | `RPT-01..02` (+ Barber Retention Rate, Max 365-day guard) | `DONE` | `2.1.0` | `APPROVED` |
| `feat-009-deploy-aws-uat` | Phase 8 — AWS EC2/RDS/Cloudflare Deploy & UAT | *(Nginx `limit_req` + `gzip`, UAT 68 REST + 1 Hub)* | `EXECUTED` | `2.1.0` | `PENDING HUMAN REVIEW` |
