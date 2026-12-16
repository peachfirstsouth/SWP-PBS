# Global Constraints — Hallo Barber (PBS)

1. **No Unregistered API:** Mọi endpoint BE và hàm gọi API FE phải nằm trong `docs/API_REGISTRY.md` và gắn comment `// API_ID: <Mã_API>`.
2. **No Schema Drift:** Giữ đúng 28 bảng và 7 trạng thái `Bookings.Status` theo `docs/BUSINESS_SPEC_V4.2.md`. Không tự tạo bảng ngoài đặc tả (`AuditLogs`, `Promotions`, `Deposits`, `Refunds`, `Reviews`, `LoyaltyPoints`...).
3. **No Over-Engineering:** Backend giữ 1 project API duy nhất (`pbs-be/Pbs.Api`, Feature Slice); không dùng `MediatR`, `AutoMapper`, hay Generic Repository bọc `AppDbContext`.
4. **Frontend Standards ("The Dark Room" + Ponytail):** CSS Modules thuần + design tokens "The Dark Room" (`--bg: #14100d`, `--ink: #ece2cd`, `--cta: #a31d24`, `--radius: 0`, Prata 400 + Spectral), không Tailwind, không CSS-in-JS, không inline `style={{...}}`, không thư viện JS animation (chỉ CSS motion nhẹ tôn trọng `prefers-reduced-motion: reduce`), code theo skill `ponytail` mỗi file ~400 dòng.
5. **Timezone Consistency:** Mọi timestamp nghiệp vụ đồng nhất `UTC+7` (`Asia/Ho_Chi_Minh` / `SE Asia Standard Time`).
6. **Human Gate:** Không self-approve; mọi artifact có `Human Final Review` phải được duyệt qua `/sdd-review` (hoặc `/sdd-rfc` cho `CONSTITUTION.md`).
