import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from dg import *
from erd import *

def make():
    W = 240
    d = Diagram("ERD-Full-32", "Full ERD - 32 Entities (Zones A-F)", 3120, 1860)
    d.node(
        "banner", "banner", x=0, y=0, w=3120, h=56,
        text="PHANTOM BARBER SHOP (PBS V4.3)  ·  FULL ERD — 32 ENTITIES (6 ZONES A–F)\n"
             "Zone A: Identity & Branch (6) · Zone B: Catalog & Skills (5) · Zone C: Booking & Violations (4) · "
             "Zone D: Commerce & Inventory (6) · Zone E: Workforce & Attendance (8) · Zone F: Content & Config (3)"
    )

    # ===== ZONE A: Identity, Auth & Branch (6) — Top-Left =====
    ent(d, "AuthToken", 40, 110, W, "AuthToken", [
        "PK|AuthTokenId", "FK|UserId", "|TokenType", "|ExpiresAt", "|RevokedAt"
    ])
    ent(d, "User", 370, 110, W, "User", [
        "PK|UserId", "FK|BranchId", "|Role", "|FullName", "|MobilePhone", "|IsActive"
    ])
    ent(d, "Branch", 710, 110, W, "Branch", [
        "PK|BranchId", "|Code", "|Name", "|OpenTime", "FK|HandoverByUserId"
    ])
    ent(d, "Customer", 40, 450, W, "Customer", [
        "PK|CustomerId", "FK|UserId", "|GuestFullName", "|GuestMobilePhone",
        "|AllergyTags", "|CompletedBookingCount", "|BlockedUntilAt"
    ])
    ent(d, "Barber", 370, 450, W, "Barber", [
        "PK|BarberId (= UserId)", "|TierLevel", "|Bio", "|IsWorking"
    ])
    ent(d, "BranchClosure", 710, 450, W, "BranchClosure", [
        "PK|ClosureId", "FK|BranchId", "|ClosureDate", "|ClosureEndDate", "|Reason"
    ])

    # ===== ZONE B: Catalog & Skills (5) — Top-Center =====
    ent(d, "Category", 1450, 110, W, "Category", [
        "PK|CategoryId", "|Type", "|Name", "|DisplayOrder", "|IsActive"
    ])
    ent(d, "Service", 1120, 430, W, "Service", [
        "PK|ServiceId", "FK|CategoryId", "|Name", "|DurationMinutes", "|Price", "|HasChemical"
    ])
    ent(d, "Product", 1780, 430, W, "Product", [
        "PK|ProductId", "FK|CategoryId", "|Sku", "|Name",
        "|UnitPrice", "|CostPrice", "|RequiresAge18", "|IsPreorderable"
    ])
    ent(d, "BarberService", 1120, 740, W, "BarberService", [
        "PK|BarberId", "PK|ServiceId"
    ])
    ent(d, "CancelReason", 1450, 740, W, "CancelReason", [
        "PK|CancelReasonId", "|Code", "|Label", "|ApplicableTo", "|HasViolation"
    ])

    # ===== ZONE F: Content, Notifications & Config (3) — Top-Right =====
    ent(d, "BlogPost", 2160, 110, W, "BlogPost", [
        "PK|PostId", "|Slug", "|Title", "|Status", "FK|AuthorUserId"
    ])
    ent(d, "Notification", 2490, 110, W, "Notification", [
        "PK|NotificationId", "FK|UserId", "|Type", "|Title", "|IsRead"
    ])
    ent(d, "PolicySetting", 2820, 110, W, "PolicySetting", [
        "PK|PolicyKey", "|PolicyValue", "FK|UpdatedByUserId", "|UpdatedAt"
    ])

    # ===== ZONE C: Booking & Violations (4) — Bottom-Left =====
    ent(d, "BookingServiceItem", 40, 1060, W, "BookingServiceItem", [
        "PK|BookingServiceId", "FK|BookingId", "FK|ServiceId", "|UnitPrice"
    ])
    ent(d, "Booking", 360, 1020, 270, "Booking", [
        "PK|BookingId", "|BookingCode", "FK|BranchId", "FK|CustomerId",
        "FK|BarberId", "FK|CancelReasonId", "|BookingSource", "|Status",
        "|StartAt", "|FinalAmount"
    ])
    ent(d, "Violation", 720, 1060, W, "Violation", [
        "PK|ViolationId", "FK|CustomerId", "FK|BookingId", "|ViolationType", "|IsExcused"
    ])
    ent(d, "CustomerReport", 360, 1460, 270, "CustomerReport", [
        "PK|ReportId", "FK|CustomerId", "FK|BookingId", "FK|ReportedByUserId",
        "FK|ViolationId", "|ReasonCode", "|Status"
    ])

    # ===== ZONE D: Commerce, Payments & Inventory (6) — Bottom-Center =====
    ent(d, "Order", 1120, 1060, W, "Order", [
        "PK|OrderId", "|OrderCode", "FK|BranchId", "FK|BookingId", "|Status", "|FinalAmount"
    ])
    ent(d, "OrderItem", 1450, 1060, W, "OrderItem", [
        "PK|OrderItemId", "FK|OrderId", "FK|ProductId", "|Quantity", "|UnitPrice", "|UnitCost"
    ])
    ent(d, "BranchInventory", 1780, 1060, W, "BranchInventory", [
        "PK|BranchId", "PK|ProductId", "|StockQuantity"
    ])
    ent(d, "Payment", 1120, 1460, 250, "Payment", [
        "PK|PaymentId", "FK|BookingId", "FK|OrderId", "|Purpose",
        "|Method", "|Status", "|Amount", "|PayosOrderCode"
    ])
    ent(d, "PayosPendingOrder", 1470, 1460, W, "PayosPendingOrder", [
        "PK|OrderCode", "|Purpose", "|BranchId", "|PayloadJson", "|ExpiresAt"
    ])
    ent(d, "InventoryTransaction", 1780, 1460, W, "InventoryTransaction", [
        "PK|TransactionId", "FK|BranchId", "FK|ProductId", "|Type", "|QuantityDelta", "|ReferenceCode"
    ])

    # ===== ZONE E: Workforce, Rosters, Attendance & Leaves (8) — Right =====
    ent(d, "WeeklyRoster", 2160, 450, W, "WeeklyRoster", [
        "PK|RosterId", "FK|BranchId", "|WeekStartDate", "|Status"
    ])
    ent(d, "Shift", 2490, 450, W, "Shift", [
        "PK|ShiftId", "|Name", "|StartTime", "|EndTime"
    ])
    ent(d, "LeaveRequest", 2820, 450, W, "LeaveRequest", [
        "PK|LeaveRequestId", "FK|UserId", "|StartDate", "|EndDate", "|Status"
    ])
    ent(d, "RosterRequirement", 2160, 920, W, "RosterRequirement", [
        "PK|RequirementId", "FK|RosterId", "FK|ShiftId", "|WorkDate", "|RequiredBarbers"
    ])
    ent(d, "ShiftRegistration", 2490, 920, W, "ShiftRegistration", [
        "PK|RegistrationId", "FK|RosterId", "FK|UserId", "FK|ShiftId", "|WorkDate"
    ])
    ent(d, "ManagerAttendance", 2820, 920, W, "ManagerAttendance", [
        "PK|AttendanceId", "FK|UserId", "|WorkDate", "|AttendedAt"
    ])
    ent(d, "WorkSchedule", 2160, 1380, W, "WorkSchedule", [
        "PK|ScheduleId", "FK|RosterId", "FK|UserId", "FK|ShiftId", "|WorkDate", "|AttendedAt"
    ])
    ent(d, "ShiftSwapRequest", 2520, 1380, W, "ShiftSwapRequest", [
        "PK|SwapId", "FK|FromScheduleId", "FK|ToScheduleId", "|Status", "|Reason"
    ])

    # ===== PLANAR, ZERO-CROSSING RELATIONSHIPS =====
    # Zone A
    rel(d, "a1", "User", "AuthToken", "l@180", "r@180", "owns", "1", "0..N")
    rel(d, "a2", "Branch", "User", "l@180", "r@180", "employs", "0..1", "0..N")
    rel(d, "a3", "Branch", "BranchClosure", "b", "t", "schedules", "0..1", "0..N")
    rel(d, "a4", "User", "Customer", "b:0.25", "t:0.75", "links", "0..1", "0..1", ch=355)
    rel(d, "a5", "User", "Barber", "b:0.5", "t:0.5", "extends", "1", "0..1")

    # Zone B
    rel(d, "b1", "Category", "Service", "b:0.25", "t:0.5", "groups", "1", "0..N", ch=340)
    rel(d, "b2", "Category", "Product", "b:0.75", "t:0.5", "groups", "1", "0..N", ch=340)
    rel(d, "b3", "Service", "BarberService", "b", "t", "skills", "1", "0..N")
    rel(d, "b4", "Barber", "BarberService", "b:0.85", "l@780", "qualified", "1", "0..N", ch=780, lseg=1, lt=0.55)

    # Zone C + bridges from A/B
    rel(d, "c1", "Customer", "Booking", "b:0.6", "t:0.2", "places", "1", "0..N", ch=910)
    rel(d, "c2", "Barber", "Booking", "b:0.5", "t:0.5", "serves", "0..1", "0..N")
    rel(d, "c3", "CancelReason", "Booking", "b:0.3", "t:0.85", "explains", "0..1", "0..N", ch=955)
    rel(d, "c4", "Booking", "BookingServiceItem", "l@1130", "r@1130", "includes", "1", "1..N")
    rel(d, "c5", "Booking", "Violation", "r@1130", "l@1130", "triggers", "0..1", "0..N")
    rel(d, "c6", "Booking", "CustomerReport", "b", "t", "concerns", "0..1", "0..N")
    rel(d, "c7", "Violation", "CustomerReport", "b", "r@1550", "from report", "0..1", "0..1")

    # Zone D + bridges from B/C
    rel(d, "d1", "Booking", "Order", "t:0.95", "t:0.2", "attaches", "0..1", "0..N", ch=995)
    rel(d, "d2", "Order", "OrderItem", "r@1140", "l@1140", "contains", "1", "1..N")
    rel(d, "d3", "Product", "OrderItem", "b:0.25", "t:0.5", "sold in", "1", "0..N", ch=955)
    rel(d, "d4", "Product", "BranchInventory", "b:0.75", "t:0.5", "stocked in", "1", "0..N")
    rel(d, "d5", "BranchInventory", "InventoryTransaction", "b", "t", "logged in", "1", "0..N")
    rel(d, "d6", "Order", "Payment", "b", "t", "paid by", "0..1", "0..N")
    rel(d, "d7", "Payment", "PayosPendingOrder", "r@1550", "l@1550", "QR", "0..1", "0..1")

    # Zone E
    rel(d, "e1", "WeeklyRoster", "RosterRequirement", "b", "t", "defines", "1", "0..N")
    rel(d, "e2", "WeeklyRoster", "ShiftRegistration", "b:0.85", "t:0.2", "collects", "1", "0..N", ch=800)
    rel(d, "e3", "Shift", "ShiftRegistration", "b:0.5", "t:0.65", "uses", "1", "0..N")
    rel(d, "e4", "RosterRequirement", "WorkSchedule", "b", "t", "publishes", "0..1", "0..N")
    rel(d, "e5", "WorkSchedule", "ShiftSwapRequest", "r@1460", "l@1460", "swaps", "1", "0..N")

    return d
