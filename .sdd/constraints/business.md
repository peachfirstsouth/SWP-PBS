# Business Constraints — Hallo Barber (PBS)

1. **Lưới thời gian 20 phút:** Thời lượng dịch vụ phải là bội số dương của `20` phút (`DurationMinutes > 0 AND DurationMinutes % 20 = 0`); thuật toán Pre-slotting & Anti-Fragmentation chống lỗ hổng `< MIN_SLOT_GAP_MINUTES (40p)` trừ dịch vụ lẻ `20p`.
2. **Phân tầng Guest vs Customer:**
   - `Guest`: Soft Lock (`PENDING_CONFIRMATION`), dùng HttpOnly Signed Cookie (`pbs_guest_token`), chặn chọn thợ `MASTER`, chặn tổng thời lượng `> GUEST_MAX_DURATION_MINUTES (60p)`, qua Cloudflare Turnstile + Rate Limit.
   - `Customer`: Toàn quyền chọn `MASTER` và gói `> 60p`, kiểm tra `BlockedUntilAt`, gộp `Customers` theo SĐT khi đăng ký, tuân thủ hạn mức lịch mở và quy tắc đổi/hủy/khóa vi phạm (`2` vi phạm / `90` ngày -> khóa `30` ngày).
3. **Giao dịch nguyên tử (DB Transaction):** Bắt buộc bọc DB Transaction cho chốt đặt lịch, duyệt `PENDING_CONFIRMATION`, gán ghế, trừ kho POS (`StockQuantity >= 0`), và chốt thanh toán `Completed` (idempotent webhook PayOS).
4. **Ràng buộc thanh toán Exclusive Arc:** Bảng `Payments` bắt buộc `BranchId NOT NULL` và chỉ gắn đúng một trong hai khóa `BookingId` XOR `OrderId`.
5. **Phân quyền chi nhánh:** Nhân sự `BARBER`, `STAFF`, `BRANCH_MANAGER` luôn bị lọc theo `currentUser.BranchId` ở tầng Service.
6. **Phạm vi triển khai:** Chỉ làm đúng Phase đang được yêu cầu theo `docs/IMPLEMENTATION_PLAN.md` (Phase 0 -> Phase 8).
