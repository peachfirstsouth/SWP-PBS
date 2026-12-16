# Context — `feat-009-deploy-aws-uat` (Phase 8)

> **Feature Slug:** `feat-009-deploy-aws-uat`
> **Phase:** Phase 8 — Đóng gói & Triển khai AWS EC2 + AWS RDS + Cloudflare + UAT
> **API Scope:** *(DevOps & UAT — 0 API mới; tuân thủ tuyệt đối `NO UNREGISTERED API`)*

## Problem & Goal
Đóng gói bản phát hành `pbs-be` (.NET 8) và `pbs-fe` (React/Vite) kèm đầy đủ cấu hình triển khai cho hạ tầng 1 AWS EC2 (Ubuntu 24.04 LTS + Nginx + `systemd`) + 1 AWS RDS SQL Server (`SE Asia Standard Time`, `UTC+7`) + Cloudflare (WAF + Turnstile + SSL Full Strict) và kịch bản nghiệm thu UAT toàn hệ thống.

## Constraints
- **Zero Secret Policy (`SEC-01`):** Không ghi mật khẩu, connection string thật, JWT secret, PayOS key hay Turnstile secret vào file config/script; chỉ cung cấp template `deploy/pbs.env.example`.
- **Single Source of Truth (`GOV-02`):** Không thêm API route hay bảng SQL mới.
- **Reverse Proxy & Cookie Integrity:** Backend chạy sau Nginx (`127.0.0.1:5000`) phải đọc đúng IP khách (`X-Forwarded-For` / `CF-Connecting-IP`) và scheme HTTPS (`X-Forwarded-Proto`) để `pbs_guest_token` (HttpOnly, Secure, SameSite=Lax) và Rate Limit hoạt động chính xác; khóa DataProtection phải lưu bền vững trên đĩa khi restart `systemd`.
