import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from dg import *
from swim import VSwim

def make():
    v = VSwim("BF-01", "PHANTOM BARBER SHOP  ·  BF-01", "Online & Phone Booking with Lounge Pre-Order",
              [("Guest / Customer / Staff", 230), ("PBS System", 450), ("Cloudflare Turnstile", 190), ("Reception Board (SignalR)", 190)],
              rows=16, pitch=94)
    d = v.d
    M, C2, A = 130, 345, 115
    v.put("start", "initial", 0, 0, A, w=22, h=22, text="")
    v.put("r1", "manual", 0, 1, A, w=190, text="Select branch, group (1-3),\nservices & barber/date")
    v.put("r3", "data", 1, 2, M, w=195, text="Return free 20-min\nslots (BOOK-01)")
    v.put("r4", "manual", 0, 3, A, w=190, text="Pick slot; optional\nLounge items (18+)")
    v.put("r5", "manual", 0, 4, A, w=190, text="Enter contact; tick\nallergy / 18+ boxes")
    v.put("g", "decision", 1, 5, M, w=135, h=64, text="Guest\nbooking?")
    v.put("ts", "process", 2, 5, 95, w=170, text="Verify CAPTCHA token\n(outside DB txn)")
    v.put("blk", "decision", 1, 6, M, w=145, h=64, text="Online &\nblocked?")
    v.put("brej", "final", 1, 6, C2, w=24, h=24, text="")
    d.node("brejt", "text", cx=v.x(1, C2), cy=v.y(6) + 34, w=175, h=16, text="Reject: CUSTOMER_BLOCKED")
    v.put("r7", "process", 1, 7, M, w=195, text="Open DB transaction;\nre-check overlap, slot")
    v.put("sf", "decision", 1, 8, M, w=135, h=64, text="Slot\nfree?")
    v.put("rej", "final", 1, 8, C2, w=24, h=24, text="")
    d.node("rejt", "text", cx=v.x(1, C2), cy=v.y(8) + 34, w=175, h=16, text="Reject: SLOT_UNAVAILABLE")
    v.put("ac", "decision", 1, 9, M, w=165, h=68, text="Staff PHONE or\nregular customer?")
    v.put("st1", "process", 1, 10, M, w=180, text="Status = CONFIRMED\n(hard lock)")
    v.put("st2", "process", 1, 10, C2, w=180, text="PENDING_CONFIRMATION\n(soft lock)")
    v.put("r11", "process", 1, 11, M, w=195, text="Save booking, services\nand Lounge pre-order")
    v.put("r12", "process", 1, 12, M, w=195, text="Commit; issue cookie;\nbroadcast SignalR")
    v.put("bd", "data", 3, 12, 95, w=170, text="Alert + board\nrefresh")
    v.put("r13", "data", 1, 13, M, w=195, text="Return booking code\n+ guest cookie")
    v.put("end", "final", 0, 14, A, w=24, h=24, text="")

    d.edge("e1", "start", "r1")
    d.edge("e2", "r1", "r3", sp="r", dp="t")
    d.edge("e3", "r3", "r4", sp="l", dp="t")
    d.edge("e4", "r4", "r5")
    d.edge("e5", "r5", "g", sp="r", dp="t")
    d.edge("e6", "g", "ts", sp="r", dp="l", label="Yes")
    d.edge("e7", "g", "blk", label="No")
    d.edge("e8", "ts", "blk", sp="b", dp="t:0.8", ch=v.y(5) + 46)
    d.edge("e9", "blk", "brej", sp="r", dp="l", label="Yes")
    d.edge("e10", "blk", "r7", label="No")
    d.edge("e11", "r7", "sf")
    d.edge("e12", "sf", "rej", sp="r", dp="l", label="No")
    d.edge("e13", "sf", "ac", label="Yes")
    d.edge("e14", "ac", "st1", label="Yes")
    d.edge("e15", "ac", "st2", sp="r", dp="t", label="No")
    d.edge("e16", "st1", "r11")
    d.edge("e17", "st2", "r11", sp="b", dp="r")
    d.edge("e18", "r11", "r12")
    d.edge("e19", "r12", "bd", sp="r", dp="l")
    d.edge("e20", "r12", "r13")
    d.edge("e21", "r13", "end", sp="l", dp="t")
    return d
