#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sinh file 03_seed_sample_data.sql (dữ liệu mẫu có tính nhất quán nghiệp vụ) cho Phantom Barber.

  python gen_sample_data.py                       # quanh ngày 2026-12-15, giờ "hiện tại" 14:30
  python gen_sample_data.py --today 2027-01-20    # làm mới dữ liệu quanh một ngày khác
  python gen_sample_data.py --bookings 80         # tăng/giảm số lịch hẹn

Quy mô mặc định: 3 chi nhánh, 1 Admin, 3 BM, 6 Staff, 15 Barber, 20 khách có tài khoản + 15 khách vãng lai,
10 dịch vụ, 23 sản phẩm; phần còn lại (~10.000 giá trị trường) rơi vào lịch hẹn, hóa đơn, thanh toán,
ca làm, điểm danh, kho...  Kết quả cố định (seed ngẫu nhiên cố định) nên chạy lại ra đúng file cũ.
Chỉ dùng thư viện chuẩn của Python.
"""
import argparse
import datetime as dt
import hashlib
import os
import random
from collections import defaultdict

HASH = '$2a$11$QspKmpwzVABNlek50O.6O.Lyfm6kawCxDqy9ntDpxiPqqCTXFz4PW'  # BCrypt cost 11 của "Admin@123"

ap = argparse.ArgumentParser()
ap.add_argument('--today', default='2026-12-15')
ap.add_argument('--now', default='14:30', help='giờ "hiện tại" trong ngày today (HH:MM)')
ap.add_argument('--bookings', type=int, default=54)
ap.add_argument('--seed', type=int, default=20261215)
ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '03_seed_sample_data.sql'))
args = ap.parse_args()

rnd = random.Random(args.seed)
TODAY = dt.date.fromisoformat(args.today)
hh, mm = (int(x) for x in args.now.split(':'))
NOW = dt.datetime.combine(TODAY, dt.time(hh, mm))
MONDAY = TODAY - dt.timedelta(days=TODAY.weekday())
WEEKS = [MONDAY - dt.timedelta(days=7), MONDAY]        # tuần trước + tuần này: đã PUBLISHED
OPEN_WEEK = MONDAY + dt.timedelta(days=7)               # tuần sau: đang OPEN đăng ký ca


def D(days=0, h=0, m=0):
    return dt.datetime.combine(TODAY, dt.time(0, 0)) + dt.timedelta(days=days, hours=h, minutes=m)


def q(v):
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return '1' if v else '0'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, dt.datetime):
        return "'%s'" % v.strftime('%Y-%m-%dT%H:%M:%S')
    if isinstance(v, dt.date):
        return "'%s'" % v.isoformat()
    if isinstance(v, dt.time):
        return "'%s'" % v.strftime('%H:%M:%S')
    return "N'%s'" % str(v).replace("'", "''")


out, stats = [], {}


def emit(table, cols, rows, identity=False, chunk=150):
    if not rows:
        return
    for r in rows:
        assert len(r) == len(cols), (table, len(r), len(cols), r)
    stats[table] = (len(rows), len(cols))
    out.append('-- %s: %d dòng x %d cột' % (table, len(rows), len(cols)))
    if identity:
        out.append('SET IDENTITY_INSERT dbo.%s ON;' % table)
    for i in range(0, len(rows), chunk):
        part = rows[i:i + chunk]
        out.append('INSERT INTO dbo.%s (%s) VALUES' % (table, ', '.join(cols)))
        out.append(',\n'.join('  (' + ', '.join(q(v) for v in r) + ')' for r in part) + ';')
    if identity:
        out.append('SET IDENTITY_INSERT dbo.%s OFF;' % table)
    out.append('')


def hexid(prefix, n, length=6):
    return hashlib.sha1(('%s-%d-%d' % (prefix, n, args.seed)).encode()).hexdigest()[:length].upper()


# ---------------------------------------------------------------------------------------------
# 1. CHI NHÁNH
# ---------------------------------------------------------------------------------------------
BRANCHES = [
    (1, 'PB-Q1', 'Phantom Barber Quận 1', '88 Lê Lợi, Phường Bến Thành, Quận 1, TP.HCM', '02838220001'),
    (2, 'PB-TD', 'Phantom Barber Thảo Điền', '24 Xuân Thủy, Thảo Điền, TP. Thủ Đức, TP.HCM', '02838220002'),
    (3, 'PB-BT', 'Phantom Barber Bình Thạnh', '152 Điện Biên Phủ, Phường 25, Quận Bình Thạnh, TP.HCM', '02838220003'),
]
BRANCH_IDS = [b[0] for b in BRANCHES]

# ---------------------------------------------------------------------------------------------
# 2. NGƯỜI DÙNG
# ---------------------------------------------------------------------------------------------
MANAGER_NAMES = ['Trần Minh Quân', 'Lê Thị Hồng Nhung', 'Phạm Quốc Bảo']
STAFF_NAMES = ['Nguyễn Thu Hà', 'Võ Ngọc Anh', 'Đặng Khánh Linh', 'Bùi Mai Phương', 'Hoàng Gia Hân', 'Lý Thanh Tâm']
BARBER_NAMES = [
    'Phạm Hoàng Long', 'Nguyễn Đức Thịnh', 'Trần Tuấn Kiệt', 'Lê Minh Khoa', 'Võ Anh Tuấn',
    'Đỗ Quang Huy', 'Ngô Bảo Châu', 'Dương Thế Vinh', 'Phan Nhật Nam', 'Huỳnh Gia Bảo',
    'Mai Văn Thắng', 'Lâm Hữu Phước', 'Tạ Quốc Việt', 'Châu Thiên Ân', 'Trịnh Xuân Hiếu',
]
CUSTOMER_NAMES = [
    'Hoàng Văn Khải', 'Nguyễn Thanh Sơn', 'Lê Hữu Nghĩa', 'Trần Đình Phúc', 'Phạm Gia Huy',
    'Vũ Minh Triết', 'Đinh Công Danh', 'Bùi Quốc Anh', 'Cao Nhật Minh', 'Lương Tấn Tài',
    'Hồ Đăng Khoa', 'Tô Thành Đạt', 'Kiều Bảo Long', 'Âu Dương Khang', 'Quách Tuấn Vĩ',
    'Thái Bình Dương', 'Từ Nhật Hào', 'Mạc Thiên Phú', 'La Quốc Hưng', 'Giang Hải Đăng',
]
GUEST_NAMES = [
    'Anh Tiến', 'Anh Dũng', 'Chị Mai (đặt cho chồng)', 'Anh Hậu', 'Bạn Khôi', 'Anh Lộc', 'Anh Sang', 'Anh Thông',
    'Bạn Nhân', 'Anh Quý', 'Anh Trí', 'Bạn Phát', 'Anh Hiển', 'Anh Vỹ', 'Anh Đông',
]
BIOS = {
    'MASTER': 'Master Barber hơn 8 năm kinh nghiệm, chuyên classic, fade và tư vấn dáng mặt.',
    'SENIOR': 'Senior Barber 4 năm kinh nghiệm, mạnh về texture, undercut và tạo kiểu hằng ngày.',
    'JUNIOR': 'Junior Barber đang hoàn thiện kỹ thuật cắt cơ bản, nhiệt tình và tỉ mỉ.',
}
TIERS = ['MASTER', 'SENIOR', 'SENIOR', 'JUNIOR', 'JUNIOR']

users = []          # (UserId, Role, BranchId, FullName, Phone, Email, ...)
user_info = {}      # id -> dict
ADMIN_ID = 1
MANAGER = {}        # branch -> user id
STAFF = defaultdict(list)
BARBERS = defaultdict(list)


def add_user(uid, role, branch, name, phone, email, created):
    users.append((uid, role, branch, name, phone, email, HASH, None, 0, None, True, created, created))
    user_info[uid] = dict(role=role, branch=branch, name=name, phone=phone)


add_user(1, 'ADMIN', None, 'Nguyễn Quản Trị', '0900000001', 'admin@phantombarber.vn', D(-150, 9))
for i, b in enumerate(BRANCH_IDS):
    uid = 2 + i
    MANAGER[b] = uid
    add_user(uid, 'BRANCH_MANAGER', b, MANAGER_NAMES[i], '09000000%02d' % (11 + i),
             'manager.%s@phantombarber.vn' % BRANCHES[i][1][3:].lower(), D(-140, 9))
for i, b in enumerate(BRANCH_IDS):
    for j in range(2):
        uid = 5 + i * 2 + j
        STAFF[b].append(uid)
        add_user(uid, 'STAFF', b, STAFF_NAMES[i * 2 + j], '09000000%02d' % (21 + i * 2 + j),
                 'staff.%s%s@phantombarber.vn' % (BRANCHES[i][1][3:].lower(), 'ab'[j]), D(-130, 9))
BARBER_TIER = {}
for i, b in enumerate(BRANCH_IDS):
    for j in range(5):
        uid = 11 + i * 5 + j
        BARBERS[b].append(uid)
        BARBER_TIER[uid] = TIERS[j]
        add_user(uid, 'BARBER', b, BARBER_NAMES[i * 5 + j], '0900000%03d' % (101 + i * 5 + j),
                 'barber.%s.%d@phantombarber.vn' % (BRANCHES[i][1][3:].lower(), j + 1), D(-120, 9))
CUSTOMER_USER = {}   # customerId -> userId
for k in range(20):
    uid = 26 + k
    CUSTOMER_USER[k + 1] = uid
    add_user(uid, 'CUSTOMER', None, CUSTOMER_NAMES[k], '0900001%03d' % (k + 1), 'khach%02d@example.vn' % (k + 1),
             D(-rnd.randint(30, 110), rnd.randint(8, 20)))
ALL_BARBERS = [u for b in BRANCH_IDS for u in BARBERS[b]]
STAFF_AND_BARBER = {b: STAFF[b] + BARBERS[b] for b in BRANCH_IDS}

# ---------------------------------------------------------------------------------------------
# 3. DANH MỤC, DỊCH VỤ, SẢN PHẨM  (CategoryId 1-6, ShiftId 1-2 do 02_seed_reference tạo)
# ---------------------------------------------------------------------------------------------
SERVICES = {   # id: (cat, name, desc, image, minutes, price, chem)
    1: (1, 'Cạo râu khăn nóng', 'Cạo râu chuẩn cổ điển kèm khăn nóng tinh dầu.', '/images/svc-shave.jpg', 20, 120000, False),
    2: (3, 'Gội đầu massage', 'Gội đầu thư giãn kết hợp massage da đầu 15 phút.', '/images/svc-wash.jpg', 20, 80000, False),
    3: (1, 'Cắt tóc nam cơ bản', 'Cắt tóc theo form có sẵn, vuốt gọn và tạo kiểu nhanh.', '/images/svc-basic-cut.jpg', 40, 150000, False),
    4: (1, 'Phantom Signature Cut', 'Tư vấn dáng mặt, cắt fade/classic, gội xả thư giãn và tạo kiểu.', '/images/svc-signature-cut.jpg', 40, 220000, False),
    5: (1, 'Combo Cắt + Gội + Cạo mặt', 'Gói chăm sóc toàn diện 60 phút dành cho quý ông.', '/images/svc-combo.jpg', 60, 320000, False),
    6: (1, 'Cắt tóc trẻ em', 'Cắt tóc cho bé dưới 12 tuổi, nhẹ nhàng và an toàn.', '/images/svc-kids.jpg', 20, 100000, False),
    7: (3, 'Lấy ráy tai & chăm sóc da mặt', 'Lấy ráy tai êm ái và đắp mặt nạ làm sạch da.', '/images/svc-facial.jpg', 40, 180000, False),
    8: (2, 'Uốn Premlock', 'Uốn phồng tự nhiên, hóa chất chuyên dụng, cần kiểm tra dị ứng trước khi làm.', '/images/svc-perm.jpg', 80, 650000, True),
    9: (2, 'Nhuộm thời trang', 'Nhuộm màu thời trang kèm hấp phục hồi, yêu cầu kiểm tra dị ứng.', '/images/svc-dye.jpg', 80, 550000, True),
    10: (2, 'Tẩy tóc & nhuộm highlight', 'Tẩy và nhuộm highlight theo mảng, thời gian dài, dùng hóa chất mạnh.', '/images/svc-bleach.jpg', 100, 800000, True),
}
SKILLS = {'MASTER': list(range(1, 11)), 'SENIOR': list(range(1, 10)), 'JUNIOR': [1, 2, 3, 6, 7]}

PRODUCTS = {   # id: (cat, sku, name, desc, price, cost, 18+, preorder)
    1: (4, 'PB-WAX-001', 'Phantom Matte Clay 100g', 'Sáp vuốt tóc giữ nếp mờ tự nhiên, dễ gội rửa.', 320000, 160000, False, False),
    2: (4, 'PB-WAX-002', 'Pomade Gốc Nước 100g', 'Pomade bóng nhẹ, giữ nếp 8 giờ, gội sạch bằng nước.', 280000, 130000, False, False),
    3: (4, 'PB-WAX-003', 'Texture Powder 20g', 'Bột tạo phồng chân tóc, không bết dính.', 180000, 80000, False, False),
    4: (4, 'PB-SPR-001', 'Gôm Xịt Tóc Giữ Nếp 250ml', 'Gôm xịt cứng vừa, không để lại vảy trắng.', 150000, 70000, False, False),
    5: (4, 'PB-SPR-002', 'Xịt Muối Biển Tạo Phồng 200ml', 'Tạo độ phồng và texture tự nhiên cho tóc mỏng.', 160000, 75000, False, False),
    6: (4, 'PB-SHP-001', 'Dầu Gội Than Hoạt Tính 300ml', 'Làm sạch sâu da đầu, kiểm soát dầu.', 210000, 95000, False, False),
    7: (4, 'PB-CND-001', 'Dầu Xả Phục Hồi 300ml', 'Phục hồi tóc hư tổn do uốn nhuộm.', 190000, 85000, False, False),
    8: (4, 'PB-OIL-001', 'Tinh Dầu Dưỡng Râu 30ml', 'Làm mềm và giữ ẩm cho râu, hương gỗ tuyết tùng.', 240000, 110000, False, False),
    9: (5, 'PB-CAR-001', 'Sữa Rửa Mặt Than Tre 100ml', 'Làm sạch bã nhờn và bụi bẩn cho da nam.', 130000, 55000, False, False),
    10: (5, 'PB-CAR-002', 'Kem Dưỡng Ẩm Nam 50g', 'Dưỡng ẩm nhẹ, không gây bóng nhờn.', 220000, 100000, False, False),
    11: (5, 'PB-CAR-003', 'Dung Dịch Sau Cạo Râu 100ml', 'Làm dịu da sau khi cạo, giảm kích ứng.', 170000, 75000, False, False),
    12: (5, 'PB-TOL-001', 'Lược Chải Tóc Gỗ Đàn Hương', 'Lược gỗ chống tĩnh điện, bản nhỏ bỏ túi.', 90000, 35000, False, False),
    13: (5, 'PB-TOL-002', 'Dao Cạo Râu Thép Không Gỉ', 'Dao cạo cán thép kèm hộp, lưỡi thay thế được.', 450000, 230000, False, False),
    14: (5, 'PB-TOL-003', 'Khăn Lông Barber Cotton', 'Khăn cotton dày dặn, thấm hút tốt.', 120000, 50000, False, False),
    15: (6, 'PB-DRK-001', 'Cold Brew Tonic', 'Cà phê ủ lạnh kết hợp tonic tươi mát tại Phantom Lounge.', 75000, 25000, False, True),
    16: (6, 'PB-DRK-002', 'Espresso Nóng', 'Espresso đậm vị, phục vụ nóng.', 45000, 15000, False, True),
    17: (6, 'PB-DRK-003', 'Trà Đào Cam Sả', 'Trà trái cây thanh mát, ít ngọt.', 65000, 22000, False, True),
    18: (6, 'PB-DRK-004', 'Nước Suối Lavie 500ml', 'Nước suối đóng chai.', 20000, 8000, False, True),
    19: (6, 'PB-DRK-005', 'Nước Ép Cam Tươi', 'Cam vắt tươi, không đường.', 70000, 28000, False, True),
    20: (6, 'PB-BEER-001', 'Bia Craft IPA (18+)', 'Bia thủ công vị đắng nhẹ. Chỉ phục vụ khách từ 18 tuổi.', 95000, 45000, True, True),
    21: (6, 'PB-CKT-001', 'Smoked Old Fashioned (18+)', 'Cocktail whisky hun khói đặc trưng Phantom Lounge. Chỉ phục vụ khách từ 18 tuổi.', 180000, 65000, True, True),
    22: (6, 'PB-CKT-002', 'Negroni Phantom (18+)', 'Cocktail gin, vermouth và Campari. Chỉ phục vụ khách từ 18 tuổi.', 170000, 60000, True, True),
    23: (6, 'PB-SNK-001', 'Snack Hạt Mix', 'Hạt hỗn hợp rang muối nhẹ.', 55000, 20000, False, True),
}
RETAIL = [p for p, v in PRODUCTS.items() if v[0] in (4, 5)]
LOUNGE = [p for p, v in PRODUCTS.items() if v[0] == 6]
SHIFTS = {1: (dt.time(9, 0), dt.time(13, 0)), 2: (dt.time(14, 0), dt.time(21, 0))}

# ---------------------------------------------------------------------------------------------
# 4. KHÁCH HÀNG
# ---------------------------------------------------------------------------------------------
ALLERGY = {3: ('PPD', 'Nhạy cảm với thuốc nhuộm chứa PPD.'), 8: ('AMONIA', 'Da đầu kích ứng với amonia.'),
           13: ('PPD,LATEX', 'Dị ứng PPD và găng tay latex.')}
customers = []
BLOCKED_CUSTOMER = 7
for k in range(1, 36):
    reg = k <= 20
    tag, note = ALLERGY.get(k, (None, None))
    customers.append([k, CUSTOMER_USER[k] if reg else None,
                      None if reg else GUEST_NAMES[k - 21], None if reg else '0910000%03d' % (k - 20),
                      tag, note, 0, None, D(-rnd.randint(25, 100), 10), D(-rnd.randint(0, 20), 10)])

# ---------------------------------------------------------------------------------------------
# 5. LỊCH LÀM VIỆC (WeeklyRosters / RosterRequirements / WorkSchedules / ShiftRegistrations)
# ---------------------------------------------------------------------------------------------
rosters, requirements, schedules, registrations = [], [], [], []
roster_id = {}   # (branch, week_start) -> id
rid = 0
for b in BRANCH_IDS:
    for w in WEEKS + [OPEN_WEEK]:
        rid += 1
        roster_id[(b, w)] = rid
        published = w in WEEKS
        pub_at = dt.datetime.combine(w - dt.timedelta(days=4), dt.time(18, 0)) if published else None
        rosters.append((rid, b, w, dt.datetime.combine(w - dt.timedelta(days=3), dt.time(20, 0)), 4,
                        'PUBLISHED' if published else 'OPEN', MANAGER[b] if published else None, pub_at,
                        dt.datetime.combine(w - dt.timedelta(days=10), dt.time(9, 0))))
        for d in range(7):
            for s in (1, 2):
                requirements.append((len(requirements) + 1, rid, w + dt.timedelta(days=d), s,
                                     3 if d >= 5 else 2, 1))

schedule_of = {}      # (user, date) -> (scheduleId, shiftId, branch)
by_branch_day_shift = defaultdict(list)
sid = 0
for b in BRANCH_IDS:
    people = STAFF_AND_BARBER[b]
    for wi, w in enumerate(WEEKS):
        for pi, uid in enumerate(people):
            for d in range(7):
                gi = wi * 7 + d
                if (gi + pi) % 7 in (5, 6):      # mỗi người nghỉ 2 ngày/tuần, xoay vòng
                    continue
                shift = 1 if (gi + pi) % 2 == 0 else 2
                date = w + dt.timedelta(days=d)
                sid += 1
                start = SHIFTS[shift][0]
                attended_at = attended_by = None
                if date < TODAY or (date == TODAY and shift == 1):
                    if rnd.random() < 0.95:
                        attended_at = dt.datetime.combine(date, start) - dt.timedelta(minutes=rnd.randint(0, 12))
                        attended_by = MANAGER[b]
                schedules.append((sid, b, roster_id[(b, w)], uid, date, shift,
                                  dt.datetime.combine(w - dt.timedelta(days=4), dt.time(18, 0)),
                                  attended_at, attended_by))
                schedule_of[(uid, date)] = (sid, shift, b)
                by_branch_day_shift[(b, date, shift)].append(uid)
# đăng ký ca cho tuần OPEN (mỗi người 3 ca)
for b in BRANCH_IDS:
    for uid in STAFF_AND_BARBER[b]:
        picks = rnd.sample([(d, s) for d in range(7) for s in (1, 2)], 3)
        for d, s in sorted(picks):
            registrations.append((len(registrations) + 1, roster_id[(b, OPEN_WEEK)], uid,
                                  OPEN_WEEK + dt.timedelta(days=d), s, D(-1, rnd.randint(8, 21), rnd.randint(0, 59))))

# ---------------------------------------------------------------------------------------------
# 6. LỊCH HẸN
# ---------------------------------------------------------------------------------------------
busy = defaultdict(list)    # barber -> [(start, end)]


def overlaps(barber, s, e):
    return any(s < e2 and s2 < e for s2, e2 in busy[barber])


def pick_services(barber, guest):
    skills = SKILLS[BARBER_TIER[barber]] if barber else SKILLS['JUNIOR']
    chem = [x for x in skills if SERVICES[x][6]]
    plain = [x for x in skills if not SERVICES[x][6]]
    if not guest and chem and rnd.random() < 0.09:
        return [rnd.choice(chem)]
    for _ in range(30):
        k = rnd.choices([1, 2, 3], [58, 34, 8])[0]
        pick = rnd.sample(plain, min(k, len(plain)))
        total = sum(SERVICES[x][4] for x in pick)
        if (not guest or total <= 60) and total <= 120:
            return pick
    return [3]


DAY_WEIGHT = {-8: 2, -7: 2, -6: 3, -5: 3, -4: 3, -3: 3, -2: 3, -1: 4, 0: 4, 1: 4, 2: 3, 3: 3, 4: 2}
last_sched_day = max(d for d in (s_[4] for s_ in schedules))
DAY_WEIGHT = {k: v for k, v in DAY_WEIGHT.items() if TODAY + dt.timedelta(days=k) <= last_sched_day and TODAY + dt.timedelta(days=k) >= WEEKS[0]}
bookings = []        # dict
booking_services = []


def new_booking(day, branch, barber, source, customer, start, svcs, **extra):
    dur = sum(SERVICES[x][4] for x in svcs)
    b = dict(day=day, branch=branch, barber=barber, source=source, customer=customer, start=start,
             end=start + dt.timedelta(minutes=dur), dur=dur, svcs=svcs, subtotal=sum(SERVICES[x][5] for x in svcs))
    b.update(extra)
    bookings.append(b)
    if barber:
        busy[barber].append((b['start'], b['end']))
    return b


days = list(DAY_WEIGHT)
weights = [DAY_WEIGHT[d] for d in days]
attempts = 0
while len(bookings) < args.bookings and attempts < 6000:
    attempts += 1
    off = rnd.choices(days, weights)[0]
    date = TODAY + dt.timedelta(days=off)
    branch = rnd.choice(BRANCH_IDS)
    barbers = [u for u in BARBERS[branch] if (u, date) in schedule_of]
    if not barbers:
        continue
    barber = rnd.choice(barbers)
    shift = schedule_of[(barber, date)][1]
    s_t, e_t = SHIFTS[shift]
    r = rnd.random()
    source = 'ONLINE_CUSTOMER' if r < 0.40 else 'ONLINE_GUEST' if r < 0.64 else 'WALK_IN' if r < 0.82 else 'PHONE'
    future_by_default = dt.datetime.combine(date, e_t) > NOW
    if source == 'WALK_IN' and dt.datetime.combine(date, s_t) > NOW:
        source = 'ONLINE_CUSTOMER'
    if source == 'ONLINE_GUEST' and BARBER_TIER[barber] == 'MASTER':
        source = 'ONLINE_CUSTOMER'
    guest = source in ('ONLINE_GUEST',)
    svcs = pick_services(barber, guest or source == 'WALK_IN')
    dur = sum(SERVICES[x][4] for x in svcs)
    base = dt.datetime.combine(date, s_t)
    slots = int(((dt.datetime.combine(date, e_t) - base).total_seconds() / 60 - dur) // 20)
    if slots < 0:
        continue
    start = base + dt.timedelta(minutes=20 * rnd.randint(0, slots))
    if source == 'WALK_IN' and start > NOW:
        continue
    if overlaps(barber, start, start + dt.timedelta(minutes=dur)):
        continue
    if source == 'ONLINE_CUSTOMER':
        cust = rnd.randint(1, 20)
    elif source == 'PHONE':
        cust = rnd.randint(1, 35)
    else:
        cust = rnd.randint(21, 35)
    if cust == BLOCKED_CUSTOMER:
        cust = 8
    new_booking(date, branch, barber, source, cust, start, svcs)

# --- vài lịch "chờ duyệt" để thấy cảnh báo trùng giờ trên màn Điều phối (REC-01 pendingConflicts)
future_confirmed = [b for b in bookings if b['start'] > NOW + dt.timedelta(hours=3) and b['barber']
                    and BARBER_TIER[b['barber']] != 'MASTER' and b['source'] in ('ONLINE_CUSTOMER', 'PHONE')]
rnd.shuffle(future_confirmed)
conflict_bookings = 0
for tgt in future_confirmed[:2]:
    tgt['forced_status'] = 'CONFIRMED'   # lịch đích luôn đã xác nhận để cảnh báo trùng giờ ổn định
    start = tgt['start'] + dt.timedelta(minutes=20)
    svc = [rnd.choice([1, 3])]
    nb = new_booking(tgt['day'], tgt['branch'], tgt['barber'], 'ONLINE_GUEST', rnd.randint(21, 35), start, svc,
                     forced_status='PENDING_CONFIRMATION', note='Cố ý trùng giờ với lịch đã xác nhận để minh họa cảnh báo trùng.')
    busy[tgt['barber']].pop()   # lịch chờ duyệt không giữ chỗ
    conflict_bookings += 1
# --- lịch đang diễn ra hôm nay (IN_PROGRESS / CHECKED_IN) để màn Điều phối có dữ liệu "sống"
def grid(t, up):
    base = dt.datetime.combine(TODAY, dt.time(0, 0))
    mins = int((t - base).total_seconds() // 60)
    mins = -(-mins // 20) * 20 if up else (mins // 20) * 20
    return base + dt.timedelta(minutes=mins)


def place_live(branch, start, svcs, source, cust, status):
    for barber in rnd.sample(BARBERS[branch], len(BARBERS[branch])):
        if (barber, TODAY) not in schedule_of:
            continue
        s_t, e_t = SHIFTS[schedule_of[(barber, TODAY)][1]]
        end = start + dt.timedelta(minutes=sum(SERVICES[x][4] for x in svcs))
        if start < dt.datetime.combine(TODAY, s_t) or end > dt.datetime.combine(TODAY, e_t) or overlaps(barber, start, end):
            continue
        new_booking(TODAY, branch, barber, source, cust, start, svcs, forced_status=status)
        return True
    return False


for br in BRANCH_IDS:
    live_cust = rnd.choice([c for c in range(1, 21) if c != BLOCKED_CUSTOMER])
    place_live(br, grid(NOW - dt.timedelta(minutes=10), False), [1], 'ONLINE_CUSTOMER', live_cust, 'IN_PROGRESS')
    place_live(br, grid(NOW + dt.timedelta(minutes=5), True), [rnd.choice([3, 4])], 'PHONE', rnd.choice([c for c in range(1, 36) if c != BLOCKED_CUSTOMER]), 'CHECKED_IN')

# --- lịch chờ duyệt "Để tiệm sắp xếp" (chưa gán thợ)
for off in (1, 2, 3):
    date = TODAY + dt.timedelta(days=off)
    br = BRANCH_IDS[off % 3]
    new_booking(date, br, None, 'ONLINE_GUEST', rnd.randint(21, 35), dt.datetime.combine(date, dt.time(10 + off, 0)),
                [rnd.choice([3, 4])], forced_status='PENDING_CONFIRMATION')

# --- trạng thái, mốc thời gian, tiền
bookings.sort(key=lambda b: (b['start'], b['branch']))
violations, cancel_by = [], {}
for i, b in enumerate(bookings, 1):
    b['id'] = i
    reg_customer = b['customer'] <= 20
    cust_user = CUSTOMER_USER.get(b['customer'])
    staff = rnd.choice(STAFF[b['branch']])
    b['staff'] = staff
    src, st, en = b['source'], b['start'], b['end']
    # created
    if src == 'WALK_IN':
        created = st - dt.timedelta(minutes=rnd.randint(0, 8))
    elif src == 'PHONE':
        created = min(st - dt.timedelta(hours=rnd.randint(1, 40)), NOW)
    else:
        created = min(st - dt.timedelta(hours=rnd.randint(2, 70), minutes=rnd.randint(0, 59)), NOW - dt.timedelta(minutes=5))
    b['created'] = created
    status = b.get('forced_status')
    if not status:
        past = en <= NOW
        if past:
            r = rnd.random()
            if src == 'WALK_IN':
                status = 'COMPLETED' if r < 0.95 else 'CANCELLED'
            else:
                status = 'COMPLETED' if r < 0.80 else 'CANCELLED' if r < 0.93 else 'NO_SHOW'
        elif st <= NOW < en:
            status = 'IN_PROGRESS'
        elif st - NOW <= dt.timedelta(minutes=35) and b['day'] == TODAY and b['barber']:
            status = 'CHECKED_IN'
        else:
            r = rnd.random()
            if src == 'ONLINE_GUEST':
                status = 'PENDING_CONFIRMATION' if r < 0.60 else 'CONFIRMED' if r < 0.88 else 'CANCELLED'
            else:
                status = 'CONFIRMED' if r < 0.92 else 'CANCELLED'
    if status in ('IN_PROGRESS', 'COMPLETED', 'CHECKED_IN') and not b['barber']:
        status = 'PENDING_CONFIRMATION'
    b['status'] = status
    cr = b['created']
    b['confirmed'] = b['checkedin'] = b['completed'] = b['cancelled'] = None
    b['cancel_reason'] = None
    if status in ('CONFIRMED', 'CHECKED_IN', 'IN_PROGRESS', 'COMPLETED'):
        b['confirmed'] = cr if src in ('WALK_IN',) else cr + dt.timedelta(minutes=rnd.randint(1, 45) if src == 'ONLINE_GUEST' else 1)
    if status in ('CHECKED_IN', 'IN_PROGRESS', 'COMPLETED'):
        b['checkedin'] = st if src == 'WALK_IN' else st - dt.timedelta(minutes=rnd.randint(0, 9))
    if status == 'COMPLETED':
        b['completed'] = min(en + dt.timedelta(minutes=rnd.randint(-4, 9)), NOW)
    if status == 'CANCELLED':
        late = rnd.random() < 0.30 and reg_customer
        lead = dt.timedelta(minutes=rnd.randint(25, 100)) if late else dt.timedelta(minutes=rnd.randint(200, 1800))
        b['cancelled'] = max(cr + dt.timedelta(minutes=10), st - lead)
        if b['cancelled'] > NOW:
            b['cancelled'] = NOW - dt.timedelta(minutes=rnd.randint(5, 90))
        if late:
            b['cancel_reason'] = 3
            violations.append((b['customer'], b['id'], 'LATE_CANCEL', b['cancelled']))
        else:
            b['cancel_reason'] = rnd.choice([1, 2, 8, 5, 6])
    if status == 'NO_SHOW':
        b['cancelled'] = st + dt.timedelta(minutes=16)
        b['cancel_reason'] = 7
        violations.append((b['customer'], b['id'], 'NO_SHOW', b['cancelled']))
    # tiền
    disc, reason, disc_by = 0, None, None
    if status == 'COMPLETED' and rnd.random() < 0.12:
        disc = rnd.choice([20000, 30000, 50000])
        reason, disc_by = 'Ưu đãi khách quen / bù lỗi chờ lâu', staff
    b['discount'], b['disc_reason'], b['disc_by'] = disc, reason, disc_by
    b['final'] = b['subtotal'] - disc
    b['commission_pct'] = 10 if status == 'COMPLETED' else 0
    b['commission'] = b['final'] * 10 // 100 if status == 'COMPLETED' else 0
    b['guest_token'] = hashlib.sha256(('guest-%d-%d' % (b['id'], args.seed)).encode()).hexdigest() if src == 'ONLINE_GUEST' else None
    b['code'] = 'BK-%s-%s' % (cr.strftime('%Y%m%d'), hexid('BK', b['id']))
    b['chem'] = any(SERVICES[x][6] for x in b['svcs'])
    b['created_by'] = staff if src in ('WALK_IN', 'PHONE') else (cust_user if src == 'ONLINE_CUSTOMER' else None)
    b['resched'] = (src == 'ONLINE_CUSTOMER' and status in ('CONFIRMED', 'COMPLETED') and rnd.random() < 0.08)
    b['customer_note'] = rnd.choice([None, None, None, 'Cắt như lần trước giúp mình', 'Mình đến sớm 10 phút', 'Lấy mái thưa hơn một chút'])
    b['barber_note'] = rnd.choice(['Fade thấp hai bên, chừa mái dài 5cm', 'Khách thích tóc ngắn gọn, ít vuốt sáp',
                                   'Da đầu nhạy cảm, hạn chế nước nóng', 'Khách hay đến đúng giờ, thích trò chuyện ít'
                                   ]) if status == 'COMPLETED' and rnd.random() < 0.55 else None

# vi phạm thủ công: khách bị khóa đặt lịch online
violations.append((BLOCKED_CUSTOMER, None, 'ABUSE_CANCEL', D(-20, 11)))
violations.append((BLOCKED_CUSTOMER, None, 'NO_SHOW', D(-9, 15)))
completed_count = defaultdict(int)
for b in bookings:
    if b['status'] == 'COMPLETED':
        completed_count[b['customer']] += 1
for c in customers:
    c[6] = completed_count[c[0]] + (rnd.randint(0, 9) if c[0] <= 20 else 0)
    if c[0] == BLOCKED_CUSTOMER:
        c[7] = D(25, 11)

booking_rows, bs_rows = [], []
for b in bookings:
    booking_rows.append((
        b['id'], b['code'], None, b['branch'], b['customer'], b['barber'], b['source'], b['status'], b['start'], b['end'],
        b['dur'], b['subtotal'], b['discount'], b['disc_reason'], b['disc_by'], b['final'], b['commission_pct'], b['commission'],
        b['guest_token'], 1 if b['resched'] else 0, CUSTOMER_USER.get(b['customer']) if b['resched'] else None,
        b['created'] + dt.timedelta(hours=1) if b['resched'] else None, 'Khách đổi giờ vì có việc đột xuất' if b['resched'] else None,
        b['cancel_reason'], b['customer_note'], b['barber_note'], b['chem'], b['confirmed'], b['checkedin'], b['completed'],
        b['cancelled'], b['created_by'], b['created'], b['completed'] or b['cancelled'] or b['checkedin'] or b['confirmed'] or b['created']))
    for s in b['svcs']:
        sv = SERVICES[s]
        bs_rows.append((len(bs_rows) + 1, b['id'], s, sv[1], sv[4], sv[5]))
BOOKING_COLS = ['BookingId', 'BookingCode', 'GroupCode', 'BranchId', 'CustomerId', 'BarberId', 'BookingSource', 'Status', 'StartAt',
                'EndAt', 'TotalDurationMinutes', 'Subtotal', 'DiscountAmount', 'DiscountReason', 'DiscountByUserId', 'FinalAmount',
                'CommissionPercentSnapshot', 'CommissionAmount', 'GuestAccessToken', 'RescheduleCount', 'RescheduledByUserId',
                'RescheduledAt', 'RescheduleReason', 'CancelReasonId', 'CustomerNote', 'BarberNote', 'ChemicalAlertAck',
                'ConfirmedAt', 'CheckedInAt', 'CompletedAt', 'CancelledAt', 'CreatedByUserId', 'CreatedAt', 'UpdatedAt']

# ---------------------------------------------------------------------------------------------
# 7. ĐƠN POS, THANH TOÁN, KHO
# ---------------------------------------------------------------------------------------------
orders, order_items, payments, inv_tx = [], [], [], []
stock_delta = defaultdict(int)       # (branch, product) -> delta
used_payos = set()


def payos_code(created, n):
    while True:
        c = int('%s%04d%03d' % (created.strftime('%y%m%d'), n, rnd.randint(100, 999)))
        if c not in used_payos:
            used_payos.add(c)
            return c


def add_payment(branch, booking_id, order_id, amount, method, status, paid_at, by, created, n):
    pid = len(payments) + 1
    payments.append((pid, branch, booking_id, order_id, 'BOOKING' if booking_id else 'POS', method, status, amount,
                     payos_code(created, n) if method == 'PAYOS' else None, paid_at, by, created))


def add_order(branch, booking, status, items, created, staff, customer, discount=0):
    oid = len(orders) + 1
    sub = sum(q_ * PRODUCTS[p][4] for p, q_ in items)
    disc_reason = 'Giảm giá mua kèm dịch vụ' if discount else None
    age18 = any(PRODUCTS[p][6] for p, _ in items)
    orders.append((oid, 'ORD-%s-%s' % (created.strftime('%Y%m%d'), hexid('ORD', oid)), branch, booking, staff, customer, status,
                   age18, sub, discount, disc_reason, staff if discount else None, sub - discount, created))
    for p, q_ in items:
        pr = PRODUCTS[p]
        note = rnd.choice([None, 'Ít đá', 'Không đường', 'Mang ra ghế cắt']) if pr[0] == 6 else None
        order_items.append((len(order_items) + 1, oid, p, pr[2], q_, pr[4], pr[5], note))
    return oid, sub - discount


def sale_tx(branch, items, order_code, created, staff, note):
    for p, q_ in items:
        stock_delta[(branch, p)] -= q_
        inv_tx.append([branch, p, 'SALE', -q_, order_code, note, staff, created])


# 7a. thanh toán tiền dịch vụ cho lịch đã hoàn tất
n = 0
for b in bookings:
    if b['status'] == 'COMPLETED':
        n += 1
        method = 'CASH' if rnd.random() < 0.55 else 'PAYOS'
        add_payment(b['branch'], b['id'], None, b['final'], method, 'PAID', b['completed'], b['staff'],
                    b['completed'] - dt.timedelta(minutes=rnd.randint(1, 6)), n)
    elif b['status'] in ('CHECKED_IN', 'IN_PROGRESS') and rnd.random() < 0.4:
        n += 1
        add_payment(b['branch'], b['id'], None, b['final'], 'PAYOS', 'PENDING', None, b['staff'], NOW - dt.timedelta(minutes=3), n)
    elif b['status'] == 'CANCELLED' and b['source'] == 'ONLINE_CUSTOMER' and rnd.random() < 0.25:
        n += 1
        add_payment(b['branch'], b['id'], None, b['final'], 'PAYOS', rnd.choice(['EXPIRED', 'FAILED']), None, None, b['created'], n)

# 7b. bán lẻ kèm lịch và bán lẻ độc lập
completed_bk = [b for b in bookings if b['status'] == 'COMPLETED']
for b in rnd.sample(completed_bk, min(8, len(completed_bk))):
    items = [(p, rnd.randint(1, 2)) for p in rnd.sample(RETAIL, rnd.randint(1, 2))]
    created = b['completed'] + dt.timedelta(minutes=2)
    disc = 20000 if rnd.random() < 0.15 else 0
    oid, final = add_order(b['branch'], b['id'], 'COMPLETED', items, created, b['staff'], b['customer'], disc)
    sale_tx(b['branch'], items, orders[-1][1], created, b['staff'], 'Bán lẻ POS kèm lịch %s' % b['code'])
    n += 1
    add_payment(b['branch'], None, oid, final, rnd.choice(['CASH', 'PAYOS']), 'PAID', created + dt.timedelta(minutes=1), b['staff'], created, n)
for i in range(6):
    br = rnd.choice(BRANCH_IDS)
    staff = rnd.choice(STAFF[br])
    created = D(-rnd.randint(0, 9), rnd.randint(10, 19), rnd.choice([0, 10, 25, 40, 55]))
    if created > NOW:
        created -= dt.timedelta(days=1)
    items = [(p, rnd.randint(1, 2)) for p in rnd.sample(RETAIL, rnd.randint(1, 3))]
    cust = rnd.choice([None, rnd.randint(1, 20)])
    oid, final = add_order(br, None, 'COMPLETED', items, created, staff, cust)
    sale_tx(br, items, orders[-1][1], created, staff, 'Bán lẻ POS tại quầy')
    n += 1
    add_payment(br, None, oid, final, rnd.choice(['CASH', 'PAYOS']), 'PAID', created + dt.timedelta(minutes=1), staff, created, n)

# 7c. đồ uống Phantom Lounge
for b in [x for x in bookings if x['status'] == 'IN_PROGRESS'][:3]:
    items = [(p, 1) for p in rnd.sample([15, 16, 17, 18, 19, 23], 2)]
    created = b['checkedin'] + dt.timedelta(minutes=3)
    add_order(b['branch'], b['id'], 'LOUNGE_SERVED', items, created, b['staff'], b['customer'])
    sale_tx(b['branch'], items, orders[-1][1], created, b['staff'], 'Phục vụ đồ uống tại ghế')
for b in rnd.sample(completed_bk, min(5, len(completed_bk))):
    items = [(rnd.choice([15, 17, 19, 21, 22, 20]), 1)]
    created = b['checkedin'] + dt.timedelta(minutes=5)
    oid, final = add_order(b['branch'], b['id'], 'COMPLETED', items, created, b['staff'], b['customer'])
    sale_tx(b['branch'], items, orders[-1][1], created, b['staff'], 'Đồ uống đặt trước')
    n += 1
    add_payment(b['branch'], None, oid, final, 'CASH', 'PAID', created + dt.timedelta(minutes=30), b['staff'], created, n)
future_ok = [b for b in bookings if b['status'] == 'CONFIRMED' and b['start'] > NOW]
for b in future_ok[:4]:
    items = [(rnd.choice([15, 17, 19, 21]), 1)]
    add_order(b['branch'], b['id'], 'PREORDER_PENDING', items, b['created'] + dt.timedelta(minutes=5), None, b['customer'])
cx = [b for b in bookings if b['status'] == 'CANCELLED']
if cx:
    add_order(cx[0]['branch'], cx[0]['id'], 'CANCELLED', [(15, 1)], cx[0]['created'] + dt.timedelta(minutes=5), None, cx[0]['customer'])

# 7d. tồn kho & giao dịch kho
for b in BRANCH_IDS:
    for p in rnd.sample(list(PRODUCTS), 6):
        qty = rnd.randint(20, 40)
        day = -rnd.randint(8, 14)
        stock_delta[(b, p)] += qty
        inv_tx.append([b, p, 'STOCK_IN', qty, 'STOCK_IN-%s-%s' % ((TODAY + dt.timedelta(days=day)).strftime('%Y%m%d'), hexid('SI%d' % b, p, 4)),
                       'Nhập hàng định kỳ từ nhà cung cấp Phantom Supply', MANAGER[b], D(day, 10, 15)])
for b, p, qty, note, uid_ in [(1, 9, -2, 'Dùng nội bộ cho khách trải nghiệm', STAFF[1][0]), (2, 14, -1, 'Khăn dùng thử tại ghế', STAFF[2][0]),
                              (3, 11, -1, 'Dùng nội bộ sau cạo râu', STAFF[3][1])]:
    stock_delta[(b, p)] += qty
    inv_tx.append([b, p, 'INTERNAL_USE', qty, None, note, uid_, D(-3, 12)])
for b, p, qty, note in [(1, 4, -1, 'Vỡ bình xịt khi vận chuyển'), (3, 12, -2, 'Lược gãy răng, không bán được')]:
    stock_delta[(b, p)] += qty
    inv_tx.append([b, p, 'DAMAGED', qty, None, note, MANAGER[b], D(-5, 17)])
for b, p, qty, note in [(2, 1, 2, 'Kiểm kê cuối tuần: dư hàng'), (1, 6, -2, 'Kiểm kê cuối tuần: thiếu hàng')]:
    stock_delta[(b, p)] += qty
    inv_tx.append([b, p, 'ADJUSTMENT', qty, None, note, MANAGER[b], D(-2, 20)])
tref = 'TRANSFER-BR1-CHAIN-%s' % (TODAY - dt.timedelta(days=6)).strftime('%Y%m%d')
stock_delta[(1, 2)] -= 5
stock_delta[(2, 2)] += 5
inv_tx.append([1, 2, 'TRANSFER_OUT', -5, tref, 'Chuyển hàng sang chi nhánh Thảo Điền', MANAGER[1], D(-6, 14)])
inv_tx.append([2, 2, 'TRANSFER_IN', 5, tref, 'Nhận hàng từ chi nhánh Quận 1', MANAGER[2], D(-6, 15)])
inv_tx.sort(key=lambda r: r[7])
LOW = {(1, 13): 3, (2, 10): 4, (3, 20): 2, (2, 8): 0, (3, 3): 5}
inventories = []
for b in BRANCH_IDS:
    for p in PRODUCTS:
        final = LOW.get((b, p), rnd.randint(12, 60))
        if (b, p) not in LOW:
            final = max(final, 6)
        inventories.append((b, p, final, D(-rnd.randint(0, 6), rnd.randint(9, 20))))
inv_rows = [(i + 1, *r[:6], r[6], r[7]) for i, r in enumerate(inv_tx)]

# ---------------------------------------------------------------------------------------------
# 8. NGHỈ PHÉP, ĐỔI CA, BLOG, THÔNG BÁO, NGÀY ĐÓNG CỬA, ĐIỂM DANH QUẢN LÝ
# ---------------------------------------------------------------------------------------------
leaves = [
    (1, 1, BARBERS[1][3], TODAY + dt.timedelta(days=7), TODAY + dt.timedelta(days=8), 'Về quê dự đám cưới người thân', 'PENDING', None, None, None, D(-1, 9)),
    (2, 2, BARBERS[2][2], TODAY + dt.timedelta(days=3), TODAY + dt.timedelta(days=3), 'Khám sức khỏe định kỳ', 'APPROVED', MANAGER[2], 'Đồng ý, đã xếp người thay ca.', D(-2, 16), D(-3, 10)),
    (3, 3, STAFF[3][0], TODAY + dt.timedelta(days=13), TODAY + dt.timedelta(days=14), 'Du lịch gia đình', 'REJECTED', MANAGER[3], 'Cuối năm thiếu người, em chọn tuần khác nhé.', D(-1, 11), D(-4, 9)),
    (4, 1, BARBERS[1][4], TODAY - dt.timedelta(days=5), TODAY - dt.timedelta(days=5), 'Việc gia đình đột xuất', 'APPROVED', MANAGER[1], 'Đã duyệt.', D(-7, 8), D(-8, 20)),
    (5, 3, BARBERS[3][1], TODAY + dt.timedelta(days=9), TODAY + dt.timedelta(days=9), 'Đổi kế hoạch cá nhân', 'WITHDRAWN', None, None, None, D(-3, 13)),
]
swaps = []
w3 = [s for s in schedules if s[4] > TODAY and s[3] in ALL_BARBERS and s[7] is None]
sw_pick = defaultdict(list)
for s in w3:
    sw_pick[s[1]].append(s)
for i, (status, br) in enumerate([('PENDING_PEER', 1), ('PENDING_MANAGER', 2), ('REJECTED', 3)], 1):
    cands = sw_pick[br]
    a = cands[0]
    bsc = next(x for x in cands if x[3] != a[3] and x[4] != a[4])
    swaps.append((i, br, a[3], bsc[3], a[0], bsc[0], status, ['Có việc gia đình buổi chiều', 'Đổi ca để đi học thêm', 'Trùng lịch khám bệnh'][i - 1],
                  MANAGER[br] if status == 'REJECTED' else None, D(-i, 14)))

BLOG_BODY = ('Bài viết chia sẻ kinh nghiệm thực tế từ đội ngũ Phantom Barber. %s\n\nNội dung chi tiết gồm các bước thực hiện, '
             'lưu ý với từng dáng mặt và loại tóc, cùng gợi ý sản phẩm phù hợp tại cửa hàng.')
blogs = [
    ('cach-chon-kieu-toc-theo-dang-mat', 'Cách chọn kiểu tóc theo dáng mặt', 'Mặt dài, vuông hay tròn mỗi dáng có kiểu tóc riêng.', 'PUBLISHED', BARBERS[1][0], ADMIN_ID, None, D(-12, 9)),
    ('cham-soc-toc-nhuom-dung-cach', 'Chăm sóc tóc nhuộm đúng cách', 'Giữ màu lâu và hạn chế khô xơ sau khi nhuộm.', 'PUBLISHED', BARBERS[2][0], ADMIN_ID, None, D(-10, 9)),
    ('bi-quyet-giu-nep-toc-ca-ngay', 'Bí quyết giữ nếp tóc cả ngày', 'Chọn sáp, pomade và cách vuốt cho từng loại tóc.', 'PUBLISHED', BARBERS[3][1], ADMIN_ID, None, D(-8, 9)),
    ('xu-huong-toc-nam-2027', 'Xu hướng tóc nam 2027', 'Những kiểu tóc được dự đoán lên ngôi.', 'PENDING', BARBERS[1][1], None, None, None),
    ('lich-su-barbershop-co-dien', 'Lịch sử barbershop cổ điển', 'Từ tiệm cắt tóc phương Tây đến Phantom Barber.', 'DRAFT', MANAGER[2], None, None, None),
    ('huong-dan-cao-rau-tai-nha', 'Hướng dẫn cạo râu tại nhà', 'Các bước cạo râu an toàn khi không đến tiệm.', 'REJECTED', BARBERS[3][2], ADMIN_ID, 'Nội dung cần bổ sung nguồn tham khảo và cảnh báo an toàn.', None),
    ('phantom-lounge-thuc-uong-cho-quy-ong', 'Phantom Lounge: thức uống cho quý ông', 'Gợi ý đồ uống thư giãn trong lúc chờ cắt tóc.', 'PUBLISHED', STAFF[1][0], ADMIN_ID, None, D(-5, 9)),
    ('quy-trinh-kiem-tra-di-ung-thuoc-nhuom', 'Quy trình kiểm tra dị ứng thuốc nhuộm', 'Vì sao bạn cần thử phản ứng trước khi nhuộm.', 'PUBLISHED', MANAGER[1], ADMIN_ID, None, D(-3, 9)),
]
blog_rows = [(i, s, t, sm, BLOG_BODY % sm, '/images/blog-%02d.jpg' % i, st, au, rv, rj, pub, D(-14 + i, 9), D(-13 + i, 9))
             for i, (s, t, sm, st, au, rv, rj, pub) in enumerate(blogs, 1)]

closures = [(1, None, TODAY + dt.timedelta(days=16), TODAY + dt.timedelta(days=17), 'Nghỉ lễ toàn chuỗi', ADMIN_ID, D(-6, 10)),
            (2, 3, TODAY + dt.timedelta(days=9), TODAY + dt.timedelta(days=9), 'Bảo trì hệ thống điều hòa', MANAGER[3], D(-2, 15))]
mgr_att = []
for b in BRANCH_IDS:
    d = MONDAY
    while d <= TODAY:
        mgr_att.append((len(mgr_att) + 1, MANAGER[b], b, d, dt.datetime.combine(d, dt.time(8, rnd.randint(30, 59))), MANAGER[b]))
        d += dt.timedelta(days=1)

# thông báo
notifs = []


def notify(uid, typ, title, body, ref, read, when):
    notifs.append((len(notifs) + 1, uid, typ, title, body, ref, read, when))


pend = [b for b in bookings if b['status'] == 'PENDING_CONFIRMATION']
for b in pend[:4]:
    notify(STAFF[b['branch']][0], 'BOOKING', 'Có lịch mới chờ duyệt', 'Lịch %s đang chờ xác nhận.' % b['code'], b['id'], False, b['created'])
for b in pend[:2]:
    notify(MANAGER[b['branch']], 'PENDING_CONFIRM_OVERDUE', 'Lịch chờ duyệt quá hạn', 'Lịch %s chưa được xác nhận quá 30 phút.' % b['code'], b['id'], False, b['created'] + dt.timedelta(minutes=35))
for b in [x for x in bookings if x['barber'] and x['status'] in ('CONFIRMED', 'CHECKED_IN', 'IN_PROGRESS')][:6]:
    notify(b['barber'], 'BARBER_ASSIGNED', 'Bạn được gán lịch mới', 'Lịch %s lúc %s.' % (b['code'], b['start'].strftime('%H:%M %d/%m')), b['id'], rnd.random() < 0.5, b['created'] + dt.timedelta(minutes=2))
for b in BRANCH_IDS:
    for uid in STAFF_AND_BARBER[b][:4]:
        notify(uid, 'ROSTER_PUBLISHED', 'Đã công bố lịch ca tuần mới', 'Quản lý đã công bố lịch ca tuần %s.' % WEEKS[1].strftime('%d/%m'), roster_id[(b, WEEKS[1])], rnd.random() < 0.6, D(-3, 18))
notify(BARBERS[2][2], 'LEAVE_APPROVED', 'Đơn nghỉ phép được duyệt', 'Đơn nghỉ ngày %s đã được duyệt.' % (TODAY + dt.timedelta(days=3)).strftime('%d/%m'), 2, False, D(-2, 16))
notify(STAFF[3][0], 'LEAVE_REJECTED', 'Đơn nghỉ phép bị từ chối', 'Lý do: cuối năm thiếu người.', 3, False, D(-1, 11))
notify(swaps[0][3], 'SHIFT_SWAP_REQUEST', 'Có yêu cầu đổi ca', 'Đồng nghiệp muốn đổi ca với bạn.', swaps[0][0], False, D(-1, 14))
notify(MANAGER[2], 'SHIFT_SWAP_PENDING_APPROVAL', 'Yêu cầu đổi ca chờ duyệt', 'Hai nhân viên đã đồng ý đổi ca, chờ bạn duyệt.', swaps[1][0], False, D(-2, 14))
notify(BARBERS[1][0], 'BLOG_PUBLISHED', 'Bài viết đã được đăng', 'Bài "Cách chọn kiểu tóc theo dáng mặt" đã được duyệt.', 1, True, D(-12, 10))
notify(BARBERS[3][2], 'BLOG_REJECTED', 'Bài viết bị từ chối', 'Cần bổ sung nguồn tham khảo và cảnh báo an toàn.', 6, False, D(-4, 11))
notify(ADMIN_ID, 'BLOG_PENDING', 'Có bài viết chờ duyệt', 'Bài "Xu hướng tóc nam 2027" đang chờ duyệt.', 4, False, D(-1, 17))
for p, b in [(13, 1), (10, 2), (20, 3), (8, 2)]:
    notify(MANAGER[b], 'LOW_STOCK', 'Sản phẩm sắp hết hàng', '%s tại chi nhánh còn ít hàng.' % PRODUCTS[p][2], p, False, D(0, 9))

# ---------------------------------------------------------------------------------------------
# 9. GHI FILE SQL
# ---------------------------------------------------------------------------------------------
emit('Branches', ['BranchId', 'Code', 'Name', 'Address', 'Phone', 'OpenTime', 'CloseTime', 'WalkInPausedDate', 'HandoverNote',
                  'HandoverDate', 'HandoverByUserId', 'HandoverAckByUserId', 'IsActive', 'CreatedAt', 'UpdatedAt'],
     [(i, c, n, a, p, dt.time(9), dt.time(21), None, None, None, None, None, True, D(-160, 9), D(-160, 9)) for i, c, n, a, p in BRANCHES], identity=True)
emit('Users', ['UserId', 'Role', 'BranchId', 'FullName', 'MobilePhone', 'Email', 'PasswordHash', 'AvatarUrl', 'FailedLoginCount',
               'LockoutEndAt', 'IsActive', 'CreatedAt', 'UpdatedAt'], users, identity=True)
emit('Barbers', ['BarberId', 'TierLevel', 'Bio', 'IsWorking', 'CreatedAt', 'UpdatedAt'],
     [(u, BARBER_TIER[u], BIOS[BARBER_TIER[u]], True, D(-120, 9), D(-30, 9)) for u in ALL_BARBERS])
emit('Customers', ['CustomerId', 'UserId', 'GuestFullName', 'GuestMobilePhone', 'AllergyTags', 'AllergyNote', 'CompletedBookingCount',
                   'BlockedUntilAt', 'CreatedAt', 'UpdatedAt'], [tuple(c) for c in customers], identity=True)
emit('Services', ['ServiceId', 'CategoryId', 'Name', 'Description', 'ImageUrl', 'DurationMinutes', 'Price', 'HasChemical', 'IsActive',
                  'CreatedAt', 'UpdatedAt'],
     [(i, v[0], v[1], v[2], v[3], v[4], v[5], v[6], True, D(-150, 9), D(-150, 9)) for i, v in SERVICES.items()], identity=True)
emit('Products', ['ProductId', 'CategoryId', 'Sku', 'Name', 'Description', 'ImageUrl', 'UnitPrice', 'CostPrice', 'RequiresAge18',
                  'IsPreorderable', 'IsActive', 'CreatedAt', 'UpdatedAt'],
     [(i, v[0], v[1], v[2], v[3], '/images/prod-%02d.jpg' % i, v[4], v[5], v[6], v[7], True, D(-150, 9), D(-150, 9)) for i, v in PRODUCTS.items()], identity=True)
emit('BarberServices', ['BarberId', 'ServiceId'], [(u, s) for u in ALL_BARBERS for s in SKILLS[BARBER_TIER[u]]])
emit('BranchInventories', ['BranchId', 'ProductId', 'StockQuantity', 'UpdatedAt'], inventories)
emit('InventoryTransactions', ['TransactionId', 'BranchId', 'ProductId', 'Type', 'QuantityDelta', 'ReferenceCode', 'Note',
                               'PerformedByUserId', 'CreatedAt'], inv_rows, identity=True)
emit('BranchClosures', ['ClosureId', 'BranchId', 'ClosureDate', 'ClosureEndDate', 'Reason', 'CreatedByUserId', 'CreatedAt'], closures, identity=True)
emit('WeeklyRosters', ['RosterId', 'BranchId', 'WeekStartDate', 'RegistrationDeadline', 'MinShiftsPerStaff', 'Status', 'PublishedByUserId',
                       'PublishedAt', 'CreatedAt'], rosters, identity=True)
emit('RosterRequirements', ['RequirementId', 'RosterId', 'WorkDate', 'ShiftId', 'RequiredBarbers', 'RequiredStaff'], requirements, identity=True)
emit('ShiftRegistrations', ['RegistrationId', 'RosterId', 'UserId', 'WorkDate', 'ShiftId', 'CreatedAt'], registrations, identity=True)
emit('WorkSchedules', ['ScheduleId', 'BranchId', 'RosterId', 'UserId', 'WorkDate', 'ShiftId', 'CreatedAt', 'AttendedAt', 'AttendedByUserId'],
     schedules, identity=True)
emit('ManagerAttendances', ['AttendanceId', 'UserId', 'BranchId', 'WorkDate', 'AttendedAt', 'AttendedByUserId'], mgr_att, identity=True)
emit('ShiftSwapRequests', ['SwapId', 'BranchId', 'RequesterUserId', 'TargetUserId', 'FromScheduleId', 'ToScheduleId', 'Status', 'Reason',
                           'ReviewedByUserId', 'CreatedAt'], swaps, identity=True)
emit('LeaveRequests', ['LeaveRequestId', 'BranchId', 'UserId', 'StartDate', 'EndDate', 'Reason', 'Status', 'ReviewedByUserId',
                       'ReviewNote', 'ReviewedAt', 'CreatedAt'], leaves, identity=True)
emit('Bookings', BOOKING_COLS, booking_rows, identity=True)
emit('BookingServices', ['BookingServiceId', 'BookingId', 'ServiceId', 'ServiceNameSnapshot', 'DurationMinutesSnapshot', 'UnitPrice'], bs_rows, identity=True)
emit('Violations', ['ViolationId', 'CustomerId', 'BookingId', 'ViolationType', 'IsExcused', 'ExcusedByUserId', 'ExcusedReason', 'ExcusedAt', 'CreatedAt'],
     [(i, c, bk, t, False, None, None, None, at) for i, (c, bk, t, at) in enumerate(violations, 1)], identity=True)
emit('Orders', ['OrderId', 'OrderCode', 'BranchId', 'BookingId', 'StaffUserId', 'CustomerId', 'Status', 'Age18Confirmed', 'Subtotal',
                'DiscountAmount', 'DiscountReason', 'DiscountByUserId', 'FinalAmount', 'CreatedAt'], orders, identity=True)
emit('OrderItems', ['OrderItemId', 'OrderId', 'ProductId', 'ProductNameSnapshot', 'Quantity', 'UnitPrice', 'UnitCost', 'PrepNote'], order_items, identity=True)
emit('Payments', ['PaymentId', 'BranchId', 'BookingId', 'OrderId', 'Purpose', 'Method', 'Status', 'Amount', 'PayosOrderCode', 'PaidAt',
                  'CreatedByUserId', 'CreatedAt'], payments, identity=True)
emit('BlogPosts', ['PostId', 'Slug', 'Title', 'Summary', 'Content', 'ThumbnailUrl', 'Status', 'AuthorUserId', 'ReviewedByUserId',
                   'RejectReason', 'PublishedAt', 'CreatedAt', 'UpdatedAt'], blog_rows, identity=True)
emit('Notifications', ['NotificationId', 'UserId', 'Type', 'Title', 'Body', 'ReferenceId', 'IsRead', 'CreatedAt'], notifs, identity=True)

# 1 vi phạm được ân xá (Admin xem trong "Khách & Vi phạm")
out.append("UPDATE dbo.Violations SET IsExcused = 1, ExcusedByUserId = %d, ExcusedReason = N'Khách có giấy xác nhận lý do sức khỏe', ExcusedAt = %s "
           "WHERE ViolationId = (SELECT MIN(ViolationId) FROM dbo.Violations WHERE ViolationType = 'LATE_CANCEL');" % (ADMIN_ID, q(D(-1, 10))))
# bàn giao ca
out.append("UPDATE dbo.Branches SET HandoverNote = %s, HandoverDate = %s, HandoverByUserId = %d WHERE BranchId = 1;" % (
    q('Khách dị ứng PPD đặt 17h, nhớ kiểm tra trước khi nhuộm. Máy sấy số 2 cần bảo dưỡng.'), q(TODAY), STAFF[1][0]))
out.append("UPDATE dbo.Branches SET HandoverNote = %s, HandoverDate = %s, HandoverByUserId = %d, HandoverAckByUserId = %d WHERE BranchId = 2;" % (
    q('Tồn kho Kem Dưỡng Ẩm Nam sắp hết, đã báo quản lý.'), q(TODAY), STAFF[2][0], STAFF[2][1]))
out.append('')

total_fields = sum(r * c for r, c in stats.values())
header = """SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET XACT_ABORT ON;
SET NOCOUNT ON;
GO

-- ============================================================================
-- Phantom Barber (PBS) - DỮ LIỆU MẪU ĐẦY ĐỦ (sinh tự động, KHÔNG sửa tay)
-- Sinh bởi: sql/tools/gen_sample_data.py  --today %s --now %s --bookings %d
-- Chỉ dùng cho LOCAL/DEV. Yêu cầu chạy sau 01_schema và 02_seed_reference, trên DB chưa có Users.
-- Mật khẩu mọi tài khoản mẫu: Admin@123
--   Admin            0900000001
--   Branch Manager   0900000011 (Q1) | 0900000012 (Thảo Điền) | 0900000013 (Bình Thạnh)
--   Staff            0900000021..0900000026   (2 người/chi nhánh)
--   Barber           0900000101..0900000115   (5 người/chi nhánh; 101,106,111 là MASTER)
--   Khách có TK      0900001001..0900001020   (khách 0900001007 đang bị khóa đặt lịch online)
-- Tổng số giá trị trường: %d (%d bảng có dữ liệu)
-- ============================================================================

BEGIN TRY
    BEGIN TRANSACTION;

    IF EXISTS (SELECT 1 FROM dbo.Users)
        THROW 50001, N'Database đã có người dùng. Chạy 00_drop_all.sql rồi 01, 02, 03 để dựng lại từ đầu.', 1;
    IF (SELECT COUNT(*) FROM dbo.Categories) <> 6 OR (SELECT COUNT(*) FROM dbo.Shifts) <> 2 OR (SELECT COUNT(*) FROM dbo.CancelReasons) <> 8
        THROW 50002, N'Thiếu dữ liệu tham chiếu. Hãy chạy 02_seed_reference_v4_3.sql trước.', 1;

""" % (args.today, args.now, args.bookings, total_fields, len(stats))
footer = """
    COMMIT TRANSACTION;
    PRINT N'Đã nạp dữ liệu mẫu thành công.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO
"""
body = '\n'.join('    ' + ln if ln else '' for ln in '\n'.join(out).split('\n'))
with open(args.out, 'w', encoding='utf-8-sig', newline='\n') as f:
    f.write(header + body + footer)

print('Đã ghi', os.path.abspath(args.out))
print('%-24s %6s %6s %8s' % ('Bảng', 'Dòng', 'Cột', 'Trường'))
for t, (r, c) in stats.items():
    print('%-24s %6d %6d %8d' % (t, r, c, r * c))
print('TỔNG TRƯỜNG: %d  | lịch hẹn: %d (chờ duyệt trùng giờ: %d)' % (total_fields, len(bookings), conflict_bookings))
from collections import Counter
print('Trạng thái lịch:', dict(Counter(b['status'] for b in bookings)))
print('Nguồn lịch:', dict(Counter(b['source'] for b in bookings)))
