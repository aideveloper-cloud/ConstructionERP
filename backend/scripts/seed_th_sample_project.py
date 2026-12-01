"""Seed one complete Thai sample project that exercises every menu.

Usage (backend running):
    python scripts/seed_th_sample_project.py [--base http://localhost:8000]
        (--token <admin access token> | --login <admin employee ID> [--password ...])

Creates "[ตัวอย่าง] อาคารสำนักงาน 5 ชั้น" (project code SAMPLE-KGF-01) through the
public API, so every record goes through the same rules as one typed in the UI:
Thai document numbers, VAT and withholding tax, budget checks, approvals and
stock. Each menu of the Thai edition gets data: overview, project, schedule and
progress, site diary, purchase requisitions and orders, RFQs,
site stock, finance, contract instalments, subcontractors, change orders,
workforce and payroll, equipment, documents and reports, and a few items left
waiting in the approval center.

Change orders cannot be approved by the person who submitted them, so the
script creates a second admin ("SAMPLE-APPR"), approves with it and then
deactivates it.

Each section runs on its own: one that fails is reported at the end and the
rest carry on. Refuses to run twice: if the sample project already exists,
nothing is created.
"""

from __future__ import annotations

import argparse
import getpass
import secrets
import string
import struct
import sys
import time
import zlib
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

import httpx
from seed_th_approvals import ROUTES as APPROVAL_ROUTES

PROJECT_CODE = "SAMPLE-KGF-01"
PROJECT_NAME = "[ตัวอย่าง] อาคารสำนักงาน 5 ชั้น"
APPROVER_CODE = "SAMPLE-APPR"

TODAY = date.today()
START = TODAY - timedelta(days=190)  # the job started about six months ago
FINISH = START + timedelta(days=420)


def d(offset_days: int) -> str:
    """A date relative to the project start, as YYYY-MM-DD."""
    return (START + timedelta(days=offset_days)).isoformat()


def ago(days: int) -> str:
    return (TODAY - timedelta(days=days)).isoformat()


def ts(day: str, hhmm: str = "09:00") -> str:
    return f"{day}T{hhmm}:00+07:00"


class ApiError(RuntimeError):
    pass


class Api:
    def __init__(self, base: str, token: str) -> None:
        self.c = httpx.Client(base_url=base, timeout=120, headers={"Authorization": f"Bearer {token}"})

    def call(self, method: str, path: str, **kw: Any) -> Any:
        r = self.c.request(method, path, **kw)
        if not r.is_success:
            raise ApiError(f"{method} {path} → {r.status_code}: {r.text[:300]}")
        return r.json() if r.content and "json" in r.headers.get("content-type", "") else None

    def get(self, path: str, **params: Any) -> Any:
        return self.call("GET", path, params=params or None)

    def post(self, path: str, body: Any = None, **kw: Any) -> Any:
        return self.call("POST", path, json=body, **kw)

    def patch(self, path: str, body: Any = None) -> Any:
        return self.call("PATCH", path, json=body)


def items_of(data: Any) -> list[dict]:
    if isinstance(data, dict):
        for key in ("items", "results", "data"):
            if isinstance(data.get(key), list):
                return data[key]
        return []
    return data or []


def wait_for(fn: Callable[[], bool], what: str, timeout: float = 20) -> None:
    """Approval decisions and receipts finish in background subscribers."""
    end = time.time() + timeout
    while time.time() < end:
        if fn():
            return
        time.sleep(0.5)
    raise ApiError(f"timed out waiting for {what}")


def tiny_pdf(title: str) -> bytes:
    text = title.encode("latin-1", "replace")
    stream = b"BT /F1 18 Tf 72 720 Td (" + text + b") Tj ET"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def tiny_png(rgb: tuple[int, int, int], w: int = 160, h: int = 120) -> bytes:
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


# ── Data ──────────────────────────────────────────────────────────────────────

# BOQ: section ordinal, section name, positions (ordinal, description, unit, qty, rate)
BOQ = [
    (
        "01",
        "งานเตรียมการและฐานราก",
        [
            ("01.001", "งานรื้อถอนและปรับพื้นที่", "ตร.ม.", 1800, 85),
            ("01.002", "เสาเข็มเจาะ ø0.60 ม. ลึก 21 ม.", "ต้น", 96, 28500),
            ("01.003", "คอนกรีตฐานราก 280 ksc", "ลบ.ม.", 420, 2850),
        ],
    ),
    (
        "02",
        "งานโครงสร้าง",
        [
            ("02.001", "คอนกรีตโครงสร้าง 280 ksc", "ลบ.ม.", 1350, 2850),
            ("02.002", "เหล็กเสริม DB16-DB25", "ตัน", 165, 26500),
            ("02.003", "แบบหล่อคอนกรีต", "ตร.ม.", 7200, 420),
            ("02.004", "พื้นสำเร็จรูป Post-tension", "ตร.ม.", 4800, 1150),
        ],
    ),
    (
        "03",
        "งานสถาปัตยกรรม",
        [
            ("03.001", "ผนังก่ออิฐมวลเบาพร้อมฉาบ", "ตร.ม.", 6400, 780),
            ("03.002", "กระเบื้องพื้นแกรนิตโต้ 60x60", "ตร.ม.", 4200, 950),
            ("03.003", "ผนังกระจก Curtain wall", "ตร.ม.", 1500, 6800),
            ("03.004", "ฝ้าเพดานยิปซัม", "ตร.ม.", 4300, 520),
        ],
    ),
    (
        "04",
        "งานระบบ",
        [
            ("04.001", "งานระบบไฟฟ้าและแสงสว่าง", "งาน", 1, 4200000),
            ("04.002", "งานระบบประปาและสุขาภิบาล", "งาน", 1, 1850000),
            ("04.003", "งานระบบปรับอากาศ VRF", "งาน", 1, 5600000),
            ("04.004", "ลิฟต์โดยสาร 13 คน", "ชุด", 2, 2350000),
        ],
    ),
]

SUPPLIERS = [
    ("บริษัท ซีแพค คอนกรีต จำกัด", "0105536000111", "sales@cpac-sample.co.th", "concrete"),
    ("บริษัท สยามเหล็กกล้า จำกัด", "0105537000222", "order@siamsteel-sample.co.th", "steel"),
    ("บริษัท ไทยวัสดุภัณฑ์ จำกัด", "0105538000333", "info@thaimaterial-sample.co.th", "materials"),
]

WORKERS = [
    ("W-001", "สมชาย ใจดี", "หัวหน้าช่างปูน", 600),
    ("W-002", "สมศักดิ์ แข็งแรง", "ช่างเหล็ก", 520),
    ("W-003", "บุญมี ทองดี", "ช่างไม้แบบ", 500),
    ("W-004", "ประยุทธ มั่นคง", "ช่างไฟฟ้า", 550),
    ("W-005", "สุนทร ศรีสุข", "กรรมกร", 400),
    ("W-006", "มานพ ขยันดี", "กรรมกร", 400),
]


# ── Seeder ────────────────────────────────────────────────────────────────────


class Seeder:
    def __init__(self, api: Api, base: str) -> None:
        self.api = api
        self.base = base
        self.ok: list[str] = []
        self.failed: list[tuple[str, str]] = []
        self.ctx: dict[str, Any] = {}

    def section(self, name: str, fn: Callable[[], None]) -> None:
        print(f"• {name} ...", flush=True)
        try:
            fn()
            self.ok.append(name)
        except Exception as exc:  # noqa: BLE001 - report and carry on
            self.failed.append((name, str(exc)))
            print(f"  ✖ {exc}", flush=True)

    # project ----------------------------------------------------------------

    def project(self) -> None:
        a = self.api
        client = a.post(
            "/api/v1/contacts/",
            {
                "contact_type": "client",
                "company_name": "บริษัท เคจีเอฟ พร็อพเพอร์ตี้ จำกัด (ตัวอย่าง)",
                "legal_name": "บริษัท เคจีเอฟ พร็อพเพอร์ตี้ จำกัด",
                "party_kind": "legal_entity",
                "vat_number": "0105560000999",
                "country_code": "TH",
                "primary_email": "ap@kgf-sample.co.th",
                "primary_phone": "+66 2 000 0000",
                "payment_terms_days": "30",
                "currency_code": "THB",
            },
        )
        self.ctx["client"] = client["id"]
        p = a.post(
            "/api/v1/projects/",
            {
                "name": PROJECT_NAME,
                "project_code": PROJECT_CODE,
                "description": "โครงการตัวอย่างสำหรับดูการทำงานของระบบ อาคารสำนักงาน 5 ชั้น พื้นที่ใช้สอย 4,800 ตร.ม. "
                "ข้อมูลทั้งหมดเป็นข้อมูลสมมติ ลบได้เมื่อไม่ใช้แล้ว",
                "region": "TH",
                "currency": "THB",
                "locale": "th",
                "country_code": "TH",
                "address": {"street": "ถ.ลาดพร้าว 101", "city": "กรุงเทพมหานคร", "country": "TH", "postal_code": "10240"},
                "project_type": "office",
                "gross_floor_area": "4800",
                "contract_value": "68000000",
                "budget_estimate": "61000000",
                "planned_start_date": d(0),
                "planned_end_date": FINISH.isoformat(),
                "default_vat_rate": "7",
                "client_id": client["id"],
            },
        )
        self.ctx["pid"] = p["id"]
        pid = p["id"]
        for name, kind, off, status in (
            ("เริ่มงานก่อสร้าง", "start", 0, "completed"),
            ("งานฐานรากแล้วเสร็จ", "construction", 75, "completed"),
            ("โครงสร้างชั้น 5 แล้วเสร็จ", "construction", 210, "in_progress"),
            ("ส่งมอบอาคาร", "handover", 420, "pending"),
        ):
            a.post(
                f"/api/v1/projects/{pid}/milestones/",
                {
                    "name": name,
                    "milestone_type": kind,
                    "planned_date": d(off),
                    "status": status,
                },
            )

    # BOQ and budget ---------------------------------------------------------

    def boq(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        boq = a.post(
            "/api/v1/boq/boqs/",
            {"project_id": pid, "name": "BOQ ราคากลาง อาคารสำนักงาน 5 ชั้น", "description": "ราคากลางตามแบบก่อสร้าง ฉบับ A"},
        )
        bid = boq["id"]
        self.ctx["boq"] = bid
        positions: dict[str, str] = {}
        for sec_ord, sec_name, rows in BOQ:
            sec = a.post(
                f"/api/v1/boq/boqs/{bid}/sections/", {"boq_id": bid, "ordinal": sec_ord, "description": sec_name}
            )
            for ordinal, desc, unit, qty, rate in rows:
                pos = a.post(
                    f"/api/v1/boq/boqs/{bid}/positions/",
                    {
                        "boq_id": bid,
                        "parent_id": sec["id"],
                        "ordinal": ordinal,
                        "description": desc,
                        "unit": unit,
                        "quantity": qty,
                        "unit_rate": str(rate),
                    },
                )
                positions[ordinal] = pos["id"]
        self.ctx["positions"] = positions
        try:
            a.post(f"/api/v1/boq/boqs/{bid}/validate/")
        except ApiError as exc:
            print(f"  (validate skipped: {exc})")
        # Cost lines first (purchase budget checks read them), then lock the bill.
        a.post(f"/api/v1/costmodel/projects/{pid}/spine/generate-from-boq/", {"boq_id": bid})
        cost_lines = {}
        for line in items_of(a.get(f"/api/v1/costmodel/projects/{pid}/spine/lines/")):
            if line.get("boq_position_id"):
                cost_lines[line["boq_position_id"]] = line["id"]
        self.ctx["cost_lines"] = {o: cost_lines.get(pid_) for o, pid_ in positions.items()}
        a.post(f"/api/v1/boq/boqs/{bid}/lock/")
        # Approved change orders write their scope into an open bill, never the locked contract one.
        vo = a.post(
            "/api/v1/boq/boqs/",
            {"project_id": pid, "name": "BOQ งานเพิ่ม-ลด (VO)", "description": "รวมงานเปลี่ยนแปลงที่อนุมัติแล้ว"},
        )
        self.ctx["vo_boq"] = vo["id"]

    def finance_budget(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        budgets = items_of(a.get("/api/v1/finance/budgets/", project_id=pid))
        if not budgets:
            a.post(f"/api/v1/boq/boqs/{self.ctx['boq']}/create-budget/")
            budgets = items_of(a.get("/api/v1/finance/budgets/", project_id=pid))
        # Show spend against budget, with one line forecast to overrun.
        for i, b in enumerate(budgets[:6]):
            original = float(b.get("original_budget") or 0)
            if not original:
                continue
            share = [0.92, 0.71, 0.48, 0.12, 0.05, 0.0][i]
            forecast = original * (1.06 if i == 1 else 1.0)
            a.patch(
                f"/api/v1/finance/budgets/{b['id']}",
                {
                    "actual": f"{original * share * 0.85:.2f}",
                    "committed": f"{original * share:.2f}",
                    "forecast_final": f"{forecast:.2f}",
                },
            )
        a.post(
            "/api/v1/finance/evm/snapshot/",
            {
                "project_id": pid,
                "snapshot_date": ago(10),
                "bac": "61000000",
                "pv": "27450000",
                "ev": "26200000",
                "ac": "27100000",
                "sv": "-1250000",
                "cv": "-900000",
                "spi": "0.95",
                "cpi": "0.97",
            },
        )

    # schedule and progress -------------------------------------------------------

    def schedule(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        pos = self.ctx.get("positions", {})
        sch = a.post(
            "/api/v1/schedule/schedules/",
            {
                "project_id": pid,
                "name": "แผนงานหลัก (Master Schedule)",
                "start_date": d(0),
                "end_date": FINISH.isoformat(),
                "description": "แผนงานก่อสร้างตามสัญญา",
            },
        )
        sid = sch["id"]
        plan = [
            (
                "1",
                "งานเตรียมการและฐานราก",
                None,
                [
                    ("1.1", "ปรับพื้นที่และรื้อถอน", 0, 20, "01.001", 100),
                    ("1.2", "เสาเข็มเจาะ", 15, 60, "01.002", 100),
                    ("1.3", "ฐานรากและคานคอดิน", 55, 80, "01.003", 100),
                ],
            ),
            (
                "2",
                "งานโครงสร้าง",
                None,
                [
                    ("2.1", "โครงสร้างชั้น 1-2", 80, 130, "02.001", 100),
                    ("2.2", "โครงสร้างชั้น 3-4", 125, 175, "02.002", 100),
                    ("2.3", "โครงสร้างชั้น 5 และหลังคา", 170, 225, "02.004", 60),
                ],
            ),
            (
                "3",
                "งานสถาปัตยกรรม",
                None,
                [
                    ("3.1", "ก่ออิฐฉาบปูนชั้น 1-3", 150, 240, "03.001", 45),
                    ("3.2", "ติดตั้ง Curtain wall", 220, 320, "03.003", 0),
                    ("3.3", "งานพื้นและฝ้าเพดาน", 260, 380, "03.002", 0),
                ],
            ),
            (
                "4",
                "งานระบบ",
                None,
                [
                    ("4.1", "เดินท่อและสายไฟฟ้า", 160, 330, "04.001", 25),
                    ("4.2", "ติดตั้งระบบปรับอากาศ", 280, 390, "04.003", 0),
                    ("4.3", "ติดตั้งลิฟต์และทดสอบระบบ", 330, 410, "04.004", 0),
                ],
            ),
        ]
        prev = None
        acts: list[tuple[str, int]] = []
        for wbs, name, _, tasks in plan:
            summary = a.post(
                f"/api/v1/schedule/schedules/{sid}/activities/",
                {
                    "name": name,
                    "wbs_code": wbs,
                    "activity_type": "summary",
                    "start_date": d(tasks[0][2]),
                    "end_date": d(max(t[3] for t in tasks)),
                },
            )
            for t_wbs, t_name, s, e, ordinal, pct in tasks:
                act = a.post(
                    f"/api/v1/schedule/schedules/{sid}/activities/",
                    {
                        "name": t_name,
                        "wbs_code": t_wbs,
                        "parent_id": summary["id"],
                        "activity_type": "task",
                        "start_date": d(s),
                        "end_date": d(e),
                        "duration_days": e - s,
                        "boq_position_ids": [pos[ordinal]] if ordinal in pos else [],
                    },
                )
                if prev:
                    a.post(
                        f"/api/v1/schedule/schedules/{sid}/relationships/",
                        {
                            "predecessor_id": prev,
                            "successor_id": act["id"],
                            "relationship_type": "SS" if t_wbs in ("2.3", "3.1", "4.1") else "FS",
                            "lag_days": 0,
                        },
                    )
                prev = act["id"]
                acts.append((act["id"], pct))
        a.post(
            f"/api/v1/schedule/schedules/{sid}/activities/",
            {
                "name": "ส่งมอบอาคาร",
                "wbs_code": "5",
                "activity_type": "milestone",
                "start_date": d(420),
                "end_date": d(420),
            },
        )
        a.patch(f"/api/v1/schedule/schedules/{sid}", {"status": "active"})
        for act_id, pct in acts:  # in dependency order, so 100% never waits on an open predecessor
            if pct:
                a.patch(f"/api/v1/schedule/activities/{act_id}/progress/", {"progress_pct": pct})
        try:
            a.post(f"/api/v1/schedule/schedules/{sid}/calculate-cpm/")
        except ApiError as exc:
            print(f"  (CPM skipped: {exc})")

    def progress(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        pos = self.ctx.get("positions", {})
        months = []
        m = date(START.year, START.month, 1)
        while m <= TODAY:
            months.append(m.strftime("%Y-%m"))
            m = date(m.year + (m.month // 12), m.month % 12 + 1, 1)
        n = len(months)
        for i, label in enumerate(months):
            a.post(
                "/api/v1/progress/plan/",
                {"project_id": pid, "period_label": label, "planned_pct": str(round(100 * ((i + 1) / 14) ** 1.3, 1))},
            )
        actual = {
            "01.001": 100,
            "01.002": 100,
            "01.003": 100,
            "02.001": 82,
            "02.002": 78,
            "02.003": 80,
            "02.004": 55,
            "03.001": 38,
            "04.001": 22,
        }
        for ordinal, final in actual.items():
            if ordinal not in pos:
                continue
            for i, label in enumerate(months[-3:]):
                a.post(
                    "/api/v1/progress/entries/",
                    {
                        "project_id": pid,
                        "boq_position_id": pos[ordinal],
                        "period_label": label,
                        "percent_complete": round(final * (i + 1) / 3, 1),
                        "notes": "วัดผลงานประจำเดือน",
                    },
                )
        a.post(
            "/api/v1/progress/entries/",
            {
                "project_id": pid,
                "period_label": months[-1],
                "percent_complete": 41,
                "notes": f"ภาพรวมโครงการ ({n} เดือน)",
            },
        )

    def tasks(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        rows = [
            ("ส่งแบบ Shop drawing ผนังกระจกให้ผู้ออกแบบอนุมัติ", "high", 5, "open"),
            ("ตรวจสอบคุณภาพคอนกรีตชั้น 4 (ผล Cube test)", "urgent", 2, "in_progress"),
            ("ประชุมความคืบหน้ากับเจ้าของโครงการ", "normal", 7, "open"),
            ("ขออนุญาตใช้ทางเท้าสำหรับรถเครน", "normal", -10, "completed"),
            ("สรุปปริมาณงานส่วนเพิ่มห้องประชุมชั้น 5", "high", 12, "draft"),
            ("จัดทำแผนความปลอดภัยงานบนที่สูง", "normal", 3, "in_progress"),
        ]
        ids = []
        for title, prio, due, status in rows:
            t = a.post(
                "/api/v1/tasks/",
                {
                    "project_id": pid,
                    "title": title,
                    "priority": prio,
                    "task_type": "task",
                    "due_date": (TODAY + timedelta(days=due)).isoformat(),
                    "checklist": [
                        {"text": "มอบหมายผู้รับผิดชอบ", "completed": True},
                        {"text": "ติดตามผล", "completed": False},
                    ],
                },
            )
            ids.append(t["id"])
            if status in ("open", "in_progress", "completed"):
                a.patch(f"/api/v1/tasks/{t['id']}", {"status": "open"})
            if status == "in_progress":
                a.patch(f"/api/v1/tasks/{t['id']}", {"status": "in_progress"})
            if status == "completed":
                a.post(f"/api/v1/tasks/{t['id']}/complete/")
        self.ctx["tasks"] = ids

    def site_logs(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        weather = ["แดดจัด", "มีเมฆบางส่วน", "ฝนตกช่วงบ่าย", "แดดจัด", "มีเมฆมาก"]
        for i in range(5):
            day = ago(5 - i)
            diary = a.post(
                "/api/v1/daily-diary/diaries/",
                {
                    "project_id": pid,
                    "diary_date": day,
                    "labour_count": 38 + i * 2,
                    "equipment_count": 4,
                    "notes": f"สภาพอากาศ: {weather[i]} งานโครงสร้างชั้น 5 ดำเนินการตามแผน",
                },
            )
            for hhmm, etype, title in (
                ("08:00", "general", "ประชุมความปลอดภัยก่อนเริ่มงาน (Toolbox talk)"),
                ("10:30", "delivery", "รับคอนกรีต 280 ksc 42 ลบ.ม."),
                ("14:00", "inspection_summary", "วิศวกรผู้ควบคุมงานตรวจเหล็กเสริมพื้น"),
            ):
                a.post(
                    "/api/v1/daily-diary/diary-entries/",
                    {
                        "diary_id": diary["id"],
                        "entry_type": etype,
                        "entry_time": ts(day, hhmm),
                        "title": title,
                    },
                )
            a.post(
                "/api/v1/daily-diary/weather-records/",
                {
                    "project_id": pid,
                    "captured_at": ts(day, "12:00"),
                    "source": "manual",
                    "temperature_c": 33 + i % 3,
                    "humidity_pct": 65 + i * 3,
                    "precipitation_mm": 12 if i == 2 else 0,
                    "conditions_text": weather[i],
                },
            )
            if i < 3:
                a.post(f"/api/v1/daily-diary/diaries/{diary['id']}/close")
                a.post(
                    f"/api/v1/daily-diary/diaries/{diary['id']}/sign",
                    {"signer_role": "supervisor", "signer_name": "วิศวกรควบคุมงาน"},
                )

    # procurement ------------------------------------------------------------

    def approval_routes(self) -> None:
        a = self.api
        existing = {r["target_kind"] for r in items_of(a.get("/api/v1/approval-routes/routes"))}
        for route in APPROVAL_ROUTES:
            if route["target_kind"] not in existing:
                a.post("/api/v1/approval-routes/routes", {**route, "project_id": None, "is_active": True})

    def contacts(self) -> None:
        a = self.api
        self.ctx["suppliers"] = []
        for name, tax, email, _ in SUPPLIERS:
            c = a.post(
                "/api/v1/contacts/",
                {
                    "contact_type": "supplier",
                    "company_name": f"{name} (ตัวอย่าง)",
                    "legal_name": name,
                    "party_kind": "legal_entity",
                    "vat_number": tax,
                    "country_code": "TH",
                    "primary_email": email,
                    "primary_phone": "+66 2 111 2222",
                    "payment_terms_days": "30",
                    "currency_code": "THB",
                },
            )
            self.ctx["suppliers"].append(c["id"])
        sub = a.post(
            "/api/v1/contacts/",
            {
                "contact_type": "subcontractor",
                "company_name": "หจก. รุ่งเรืองการไฟฟ้า (ตัวอย่าง)",
                "legal_name": "ห้างหุ้นส่วนจำกัด รุ่งเรืองการไฟฟ้า",
                "party_kind": "legal_entity",
                "vat_number": "0103561000123",
                "country_code": "TH",
                "primary_email": "office@rungruang-sample.co.th",
                "payment_terms_days": "30",
                "currency_code": "THB",
            },
        )
        self.ctx["sub_contact"] = sub["id"]

    def catalog(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        cats = {
            code: a.post("/api/v1/supplier-catalogs/categories", {"code": f"S-{code}", "name": name})["id"]
            for code, name in (("CONC", "คอนกรีต"), ("STEEL", "เหล็ก"), ("MAT", "วัสดุก่อสร้าง"))
        }
        items = {}
        for sku, name, cat, unit in (
            ("CON-280", "คอนกรีตผสมเสร็จ 280 ksc", "CONC", "ลบ.ม."),
            ("RB-DB16", "เหล็กข้ออ้อย DB16", "STEEL", "ตัน"),
            ("RB-DB20", "เหล็กข้ออ้อย DB20", "STEEL", "ตัน"),
            ("BLK-75", "อิฐมวลเบา 7.5 ซม.", "MAT", "ก้อน"),
            ("CEM-50", "ปูนซีเมนต์ 50 กก.", "MAT", "ถุง"),
        ):
            items[sku] = a.post(
                "/api/v1/supplier-catalogs/catalog-items",
                {
                    "sku": f"S-{sku}",
                    "name": name,
                    "category_id": cats[cat],
                    "unit_of_measure": unit,
                    "reorder_point": "0",
                },
            )["id"]
        prices = [
            ("V-CPAC", SUPPLIERS[0][0], {"CON-280": 2750, "CEM-50": 145}),
            ("V-SSTEEL", SUPPLIERS[1][0], {"RB-DB16": 24500, "RB-DB20": 24300}),
            ("V-TMAT", SUPPLIERS[2][0], {"BLK-75": 18.5, "CEM-50": 139, "CON-280": 2820, "RB-DB16": 25100}),
        ]
        for i, (code, name, price_map) in enumerate(prices):
            v = a.post(
                "/api/v1/supplier-catalogs/vendors",
                {
                    "code": f"S-{code}",
                    "name": name,
                    "tax_id": SUPPLIERS[i][1],
                    "contact_id": self.ctx["suppliers"][i],
                    "currency": "THB",
                    "payment_terms_days": 30,
                    "country_code": "TH",
                    "categories": [SUPPLIERS[i][3]],
                    "contacts": [{"name": "ฝ่ายขาย", "email": SUPPLIERS[i][2], "phone": "02-111-2222", "primary": True}],
                },
            )
            a.post(
                f"/api/v1/supplier-catalogs/price-lists/{v['id']}",
                {
                    "name": f"ราคาปี {TODAY.year + 543}",
                    "currency": "THB",
                    "valid_from": f"{TODAY.year}-01-01",
                    "entries": [
                        {"catalog_item_id": items[s], "unit_price": str(p), "min_order_qty": "1", "lead_time_days": 3}
                        for s, p in price_map.items()
                    ],
                },
            )
        a.post(
            "/api/v1/supplier-catalogs/warehouses",
            {"code": "S-WH-LP101", "name": "คลังหน้างาน ลาดพร้าว 101", "project_id": pid},
        )

    def _approve_all(self, kind: str, target_id: str) -> None:
        """Clear every step of the pending approval for one document."""
        a = self.api
        for _ in range(4):
            queue = items_of(a.get("/api/v1/approval-routes/queue", tab="mine", target_kind=kind))
            mine = [q for q in queue if q.get("target_id") == target_id and q.get("can_decide")]
            if not mine:
                return
            a.post(
                "/api/v1/approval-routes/queue/decide",
                {
                    "instance_ids": [mine[0]["instance_id"]],
                    "decision": "approved",
                    "comment": "อนุมัติ",
                },
            )
            time.sleep(0.5)

    def _reject(self, kind: str, target_id: str, reason: str) -> None:
        a = self.api
        queue = items_of(a.get("/api/v1/approval-routes/queue", tab="mine", target_kind=kind))
        mine = [q for q in queue if q.get("target_id") == target_id]
        if mine:
            a.post(
                "/api/v1/approval-routes/queue/decide",
                {
                    "instance_ids": [mine[0]["instance_id"]],
                    "decision": "rejected",
                    "comment": reason,
                },
            )

    def _pr(self, title: str, lines: list[tuple[str, str, float, float, str | None]], due: int) -> dict:
        cl = self.ctx.get("cost_lines", {})
        return self.api.post(
            "/api/v1/procurement/requisitions/",
            {
                "project_id": self.ctx["pid"],
                "title": title,
                "required_date": (TODAY + timedelta(days=due)).isoformat(),
                "delivery_location": "หน้างาน ลาดพร้าว 101",
                "notes": "ขอซื้อตามแผนงานประจำสัปดาห์",
                "items": [
                    {
                        "description": desc,
                        "unit": unit,
                        "quantity_requested": str(q),
                        "unit_cost": str(c),
                        **({"cost_line_id": cl[o]} if o and cl.get(o) else {}),
                    }
                    for desc, unit, q, c, o in lines
                ],
            },
        )

    def _pr_status(self, pr_id: str) -> str:
        return self.api.get(f"/api/v1/procurement/requisitions/{pr_id}")["status"]

    def requisitions(self) -> None:
        a = self.api
        sup = self.ctx["suppliers"]
        # 1. received: PR → approve → PO → issue → full receipt
        pr1 = self._pr("ขอซื้อคอนกรีตงานพื้นชั้น 5", [("คอนกรีตผสมเสร็จ 280 ksc", "ลบ.ม.", 84, 2750, "02.001")], 3)
        # 2. ordered: PR → approve → PO (draft)
        pr2 = self._pr(
            "ขอซื้อเหล็กเสริมงานเสาชั้น 5",
            [("เหล็กข้ออ้อย DB20", "ตัน", 9, 24300, "02.002"), ("ลวดผูกเหล็ก", "ม้วน", 40, 95, None)],
            7,
        )
        # 3. approved, not yet ordered
        pr3 = self._pr(
            "ขอซื้ออิฐมวลเบาชั้น 3",
            [("อิฐมวลเบา 7.5 ซม.", "ก้อน", 12000, 18.5, "03.001"), ("ปูนก่ออิฐมวลเบา", "ถุง", 300, 145, "03.001")],
            10,
        )
        # 4. pending, near budget line limit (step 2 needed: above 100,000)
        pr4 = self._pr("ขอซื้อกระเบื้องพื้นชั้น 1-2", [("กระเบื้องแกรนิตโต้ 60x60", "ตร.ม.", 1800, 980, "03.002")], 21)
        # 5. pending, over budget
        pr5 = self._pr("ขอซื้อแบบหล่อเพิ่มเติม", [("ไม้อัดแบบหล่อ 20 มม.", "แผ่น", 2600, 1250, "02.003")], 5)
        # 6. rejected, 7. draft
        pr6 = self._pr("ขอซื้อสีทาภายนอก (ยังไม่ถึงกำหนด)", [("สีทาภายนอก Top coat", "แกลลอน", 120, 1450, None)], 60)
        self._pr(
            "ขอซื้ออุปกรณ์ความปลอดภัย", [("หมวกนิรภัย", "ใบ", 50, 180, None), ("เข็มขัดนิรภัยเต็มตัว", "ชุด", 20, 1450, None)], 14
        )
        for pr in (pr1, pr2, pr3, pr4, pr5, pr6):
            a.post(f"/api/v1/procurement/requisitions/{pr['id']}/submit")
        for pr in (pr1, pr2, pr3):
            self._approve_all("purchase_requisition", pr["id"])
            wait_for(lambda pr=pr: self._pr_status(pr["id"]) == "approved", "PR approval")
        self._reject("purchase_requisition", pr6["id"], "ยังไม่ถึงช่วงงานทาสี ให้ขอใหม่เดือนหน้า")
        # pr4 left at step 1 → approve step 1 only so it waits on step 2
        queue = items_of(a.get("/api/v1/approval-routes/queue", tab="mine", target_kind="purchase_requisition"))
        first = [q for q in queue if q.get("target_id") == pr4["id"]]
        if first:
            a.post(
                "/api/v1/approval-routes/queue/decide",
                {"instance_ids": [first[0]["instance_id"]], "decision": "approved", "comment": "ผ่านขั้นที่ 1"},
            )
        po1 = a.post(
            f"/api/v1/procurement/requisitions/{pr1['id']}/create-po",
            {
                "vendor_contact_id": sup[0],
                "issue_date": ago(6),
                "delivery_date": ago(2),
                "payment_terms": "เครดิต 30 วัน",
                "vat_mode": "exclusive",
                "vat_rate": "7",
            },
        )
        a.post(
            f"/api/v1/procurement/requisitions/{pr2['id']}/create-po",
            {
                "vendor_contact_id": sup[1],
                "issue_date": ago(1),
                "delivery_date": (TODAY + timedelta(days=6)).isoformat(),
                "payment_terms": "เครดิต 45 วัน",
                "vat_mode": "exclusive",
                "vat_rate": "7",
            },
        )
        po1_id = (po1.get("po") or po1).get("id") if isinstance(po1, dict) else None
        if not po1_id:
            po1_id = a.get(f"/api/v1/procurement/requisitions/{pr1['id']}")["po"]["id"]
        self.ctx["pr_po"] = po1_id
        self._issue_and_receive(po1_id, full=True, dn="DN-CPAC-0412")

    def _issue_and_receive(self, po_id: str, full: bool, dn: str) -> dict | None:
        a = self.api
        a.post(f"/api/v1/procurement/{po_id}/approve/")
        a.post(f"/api/v1/procurement/{po_id}/issue/")
        po = a.get(f"/api/v1/procurement/{po_id}")
        gr = a.post(
            "/api/v1/procurement/goods-receipts/",
            {
                "po_id": po_id,
                "receipt_date": ago(2),
                "delivery_note_number": dn,
                "status": "draft",
                "items": [
                    {
                        "po_item_id": it["id"],
                        "quantity_ordered": str(it["quantity"]),
                        "quantity_received": str(it["quantity"] if full else round(float(it["quantity"]) * 0.6, 2)),
                    }
                    for it in po.get("items", [])
                ],
            },
        )
        a.post(f"/api/v1/procurement/goods-receipts/{gr['id']}/confirm/")
        return gr

    def purchase_orders(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        sup = self.ctx["suppliers"]
        cl = self.ctx.get("cost_lines", {})

        def po(vendor: int, note: str, items: list[dict], wht: str | None = None, days: int = 10) -> dict:
            body = {
                "project_id": pid,
                "vendor_contact_id": sup[vendor],
                "issue_date": ago(days),
                "delivery_date": (TODAY + timedelta(days=5)).isoformat(),
                "payment_terms": "เครดิต 30 วัน",
                "notes": note,
                "vat_mode": "exclusive",
                "vat_rate": "7",
                "items": items,
            }
            if wht:
                body.update({"wht_type": wht, "wht_rate": "3"})
            return a.post("/api/v1/procurement/", body)

        steel = po(
            1,
            "เหล็กเสริมงานคานชั้น 4",
            [
                {
                    "description": "เหล็กข้ออ้อย DB16",
                    "quantity": "12",
                    "unit": "ตัน",
                    "unit_rate": "24500",
                    **({"cost_line_id": cl["02.002"]} if cl.get("02.002") else {}),
                },
                {
                    "description": "ค่าแรงตัดและดัดเหล็ก",
                    "quantity": "12",
                    "unit": "ตัน",
                    "unit_rate": "1500",
                    "wht_applies": True,
                },
            ],
            wht="hire_of_work",
            days=25,
        )
        gr = self._issue_and_receive(steel["id"], full=False, dn="DN-SST-1187")
        self.ctx["steel_po"], self.ctx["steel_gr"] = steel["id"], gr["id"] if gr else None
        issued = po(
            2,
            "ปูนซีเมนต์งานฉาบ",
            [{"description": "ปูนซีเมนต์ 50 กก.", "quantity": "400", "unit": "ถุง", "unit_rate": "139"}],
            days=4,
        )
        a.post(f"/api/v1/procurement/{issued['id']}/approve/")
        a.post(f"/api/v1/procurement/{issued['id']}/issue/")
        approved = po(
            0,
            "คอนกรีตงานเสาชั้น 5",
            [{"description": "คอนกรีตผสมเสร็จ 280 ksc", "quantity": "36", "unit": "ลบ.ม.", "unit_rate": "2750"}],
            days=2,
        )
        a.post(f"/api/v1/procurement/{approved['id']}/approve/")
        pending = po(
            1,
            "เหล็กเสริมงานพื้นหลังคา",
            [{"description": "เหล็กข้ออ้อย DB20", "quantity": "18", "unit": "ตัน", "unit_rate": "24300"}],
            days=1,
        )
        a.post("/api/v1/approval-routes/queue/submit", {"target_kind": "purchase_order", "target_id": pending["id"]})
        po(
            2,
            "ค่าขนย้ายวัสดุ (ร่าง)",
            [
                {
                    "description": "ค่าขนส่งวัสดุเข้าหน้างาน",
                    "quantity": "6",
                    "unit": "เที่ยว",
                    "unit_rate": "3500",
                    "wht_applies": True,
                }
            ],
            wht="transport",
            days=0,
        )

    def rfq(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        sup = self.ctx["suppliers"]
        deadline = (TODAY + timedelta(days=14)).isoformat()

        def make(title: str, lines: list[tuple[str, str, str]]) -> tuple[dict, list[dict]]:
            r = a.post(
                "/api/v1/rfq-bidding/",
                {
                    "project_id": pid,
                    "title": title,
                    "scope_of_work": f"เสนอราคา {title} ตามแบบและรายการประกอบแบบ",
                    "submission_deadline": deadline,
                    "currency_code": "THB",
                    "issued_to_contacts": sup,
                    "evaluation_method": "lowest_price",
                    "lines": [
                        {"line_no": i + 1, "description": desc, "unit": unit, "quantity": qty}
                        for i, (desc, unit, qty) in enumerate(lines)
                    ],
                },
            )
            a.post(f"/api/v1/rfq-bidding/{r['id']}/issue/")
            return r, items_of(a.get(f"/api/v1/rfq-bidding/{r['id']}/lines/"))

        def bid(rfq_id: str, lines: list[dict], contact: str, rates: list[float]) -> dict:
            priced = [
                {"rfq_line_id": ln["id"], "unit": ln["unit"], "quantity": str(ln["quantity"]), "unit_rate": str(rate)}
                for ln, rate in zip(lines, rates, strict=True)
            ]
            total = sum(float(ln["quantity"]) * rate for ln, rate in zip(lines, rates, strict=True))
            return a.post(
                "/api/v1/rfq-bidding/bids/",
                {
                    "rfq_id": rfq_id,
                    "bidder_contact_id": contact,
                    "bid_amount": f"{total:.2f}",
                    "currency_code": "THB",
                    "validity_days": 30,
                    "lines": priced,
                    "adjustments": [],
                },
            )

        r1, l1 = make("ประกวดราคาเหล็กเสริมงานหลังคา", [("เหล็กข้ออ้อย DB16", "ตัน", "20"), ("เหล็กข้ออ้อย DB12", "ตัน", "8")])
        bids = [
            bid(r1["id"], l1, sup[1], [24300, 24100]),
            bid(r1["id"], l1, sup[2], [25100, 24800]),
            bid(r1["id"], l1, sup[0], [25600, 25200]),
        ]
        a.post(f"/api/v1/rfq-bidding/bids/{bids[0]['id']}/award/", {"reason": "ราคาต่ำสุดและส่งของได้ตามกำหนด"})
        r2, l2 = make(
            "ประกวดราคากระเบื้องพื้นและผนังห้องน้ำ",
            [("กระเบื้องแกรนิตโต้ 60x60", "ตร.ม.", "2400"), ("กระเบื้องผนัง 30x60", "ตร.ม.", "900")],
        )
        bid(r2["id"], l2, sup[2], [960, 520])
        bid(r2["id"], l2, sup[0], [995, 545])

    def inventory(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        base = f"/api/v1/site-inventory/projects/{pid}"
        loc_a = a.post(f"{base}/locations", {"name": "โกดังหน้างาน A", "code": "LOC-A", "address": "ด้านหน้าโครงการ"})
        loc_b = a.post(f"{base}/locations", {"name": "ลานกองเหล็ก B", "code": "LOC-B", "address": "ด้านข้างอาคาร"})
        pos = self.ctx.get("positions", {})
        stock = [
            ("เหล็กข้ออ้อย DB16", "S-RB-16", "ตัน", 24500, "3", loc_b, "02.002", [("INBOUND", 7.2), ("CONSUMPTION", 5.0)]),
            (
                "ปูนซีเมนต์ 50 กก.",
                "S-CEM-50",
                "ถุง",
                139,
                "100",
                loc_a,
                "03.001",
                [("INBOUND", 400), ("CONSUMPTION", 220), ("WASTE", 6)],
            ),
            (
                "อิฐมวลเบา 7.5 ซม.",
                "S-BLK-75",
                "ก้อน",
                18.5,
                "2000",
                loc_a,
                "03.001",
                [("INBOUND", 6000), ("CONSUMPTION", 4600), ("WASTE", 150)],
            ),
            ("ลวดผูกเหล็ก", "S-WIRE", "ม้วน", 95, "20", loc_a, "02.002", [("INBOUND", 60), ("CONSUMPTION", 48)]),
            (
                "ไม้อัดแบบหล่อ 20 มม.",
                "S-PLY-20",
                "แผ่น",
                1250,
                "50",
                loc_b,
                "02.003",
                [("INBOUND", 300), ("CONSUMPTION", 120), ("TRANSFER", 40)],
            ),
        ]
        for name, sku, unit, cost, reorder, loc, ordinal, moves in stock:
            item = a.post(
                f"{base}/items",
                {
                    "name": name,
                    "sku": sku,
                    "unit": unit,
                    "standard_unit_cost": str(cost),
                    "currency": "THB",
                    "reorder_point": reorder,
                    "default_location_id": loc["id"],
                    **({"boq_position_id": pos[ordinal]} if ordinal in pos else {}),
                },
            )
            for n, (mtype, qty) in enumerate(moves):
                body = {
                    "item_id": item["id"],
                    "movement_type": mtype,
                    "quantity": str(qty),
                    "unit_cost": str(cost),
                    "currency": "THB",
                    "location_id": loc["id"],
                    "occurred_at": ts(ago(20 - n * 6)),
                    "note": {
                        "INBOUND": "รับเข้าตามใบส่งของ",
                        "CONSUMPTION": "เบิกใช้หน้างาน",
                        "WASTE": "เศษเสียหาย",
                        "TRANSFER": "ย้ายไปโกดัง A",
                    }[mtype],
                }
                if mtype == "TRANSFER":
                    body["to_location_id"] = loc_a["id"]
                if mtype == "CONSUMPTION" and ordinal in pos:
                    body["boq_position_id"] = pos[ordinal]
                if mtype == "INBOUND" and sku == "S-RB-16" and self.ctx.get("steel_gr"):
                    body["goods_receipt_id"] = self.ctx["steel_gr"]
                a.post(f"{base}/movements", body)

    # contracts, subcontractors, change orders, finance ----------------------

    def contract(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        c = a.post(
            "/api/v1/contracts/contracts/",
            {
                "project_id": pid,
                "code": "MC-2569-001",
                "title": "สัญญาจ้างก่อสร้างอาคารสำนักงาน 5 ชั้น",
                "contract_type": "lump_sum",
                "counterparty_type": "client",
                "counterparty_id": self.ctx["client"],
                "start_date": d(0),
                "end_date": FINISH.isoformat(),
                "total_value": "68000000",
                "currency": "THB",
                "retention_percent": "5",
                "retention_release_event": "substantial_completion",
                "payment_period_days": 30,
                "status": "draft",
                "metadata": {"einvoice": {"vat_rate": "7"}},
            },
        )
        cid = c["id"]
        self.ctx["contract"] = cid
        sov = [
            ("01", "งานเตรียมการและฐานราก", 9000000),
            ("02", "งานโครงสร้าง", 24000000),
            ("03", "งานสถาปัตยกรรม", 17000000),
            ("04", "งานระบบ", 18000000),
        ]
        lines = []
        for i, (code, desc, value) in enumerate(sov):
            lines.append(
                a.post(
                    f"/api/v1/contracts/contracts/{cid}/lines",
                    {
                        "contract_id": cid,
                        "code": code,
                        "description": desc,
                        "line_type": "work",
                        "unit": "LS",
                        "quantity": "1",
                        "unit_rate": str(value),
                        "order_index": i,
                    },
                )["id"]
            )
        a.post(f"/api/v1/contracts/contracts/{cid}/sign")
        claims = [
            ("งวดที่ 1", 0, 60, 70, {0: "100", 1: "10"}),
            ("งวดที่ 2", 61, 120, 130, {0: "100", 1: "45"}),
            ("งวดที่ 3", 121, 180, 185, {0: "100", 1: "75", 2: "15", 3: "8"}),
        ]
        for n, (label, s, e, claim_day, pct) in enumerate(claims):
            cl = a.post(
                "/api/v1/contracts/progress-claims/",
                {
                    "contract_id": cid,
                    "claim_number": label,
                    "period_start": d(s),
                    "period_end": d(e),
                    "claim_date": d(claim_day),
                    "currency": "THB",
                },
            )
            a.post(
                f"/api/v1/contracts/progress-claims/{cl['id']}/auto-generate",
                {"completion": {lines[i]: v for i, v in pct.items()}},
            )
            a.post(f"/api/v1/contracts/progress-claims/{cl['id']}/submit")
            if n == 2:
                continue  # the latest instalment waits for the client's approval
            a.post(f"/api/v1/contracts/progress-claims/{cl['id']}/approve")
            a.post(f"/api/v1/contracts/progress-claims/{cl['id']}/certify")
            if n == 0:
                inv = self._claim_invoice(cl["id"])
                self._pay_invoice(inv, d(claim_day + 30), "รับชำระงวดที่ 1 (โอน KBank)")
                a.post(f"/api/v1/contracts/progress-claims/{cl['id']}/mark-paid")

    def _claim_invoice(self, claim_id: str) -> dict:
        a = self.api
        found: dict = {}

        def ready() -> bool:
            try:
                found.update(a.get(f"/api/v1/finance/claims/{claim_id}/receivable-invoice/") or {})
            except ApiError:
                return False
            return bool(found.get("id"))

        try:
            wait_for(ready, "claim invoice", timeout=8)
        except ApiError:
            found.update(a.post("/api/v1/finance/invoices/from-claim/", {"claim_id": claim_id}))
        return found

    def _pay_invoice(self, inv: dict, when: str, ref: str, retention: str | None = None) -> None:
        a = self.api
        if inv.get("status") in ("draft", "pending"):
            a.post(f"/api/v1/finance/{inv['id']}/approve/")
        held = retention if retention is not None else str(inv.get("retention_amount") or "0")
        cash = float(inv["amount_total"]) - float(held or 0)
        a.post(
            f"/api/v1/finance/invoices/{inv['id']}/record-payment/",
            {
                "payment_date": when,
                "amount": f"{cash:.2f}",
                "withholding_amount": held or "0",
                "currency_code": "THB",
                "reference": ref,
                "idempotency_key": f"sample:{inv['id']}",
            },
        )
        a.post(f"/api/v1/finance/{inv['id']}/pay/")

    def subcontractor(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        s = a.post(
            "/api/v1/subcontractors/subcontractors/",
            {
                "legal_name": "ห้างหุ้นส่วนจำกัด รุ่งเรืองการไฟฟ้า (ตัวอย่าง)",
                "trade_name": "รุ่งเรืองการไฟฟ้า",
                "party_kind": "legal_entity",
                "tax_id": "0103561000123",
                "trade_categories": ["electrical"],
                "country": "TH",
                "contact_id": self.ctx["sub_contact"],
                "prequalification_status": "approved",
            },
        )
        for cert, issuer in (("insurance", "วิริยะประกันภัย"), ("license", "สภาวิศวกร")):
            a.post(
                "/api/v1/subcontractors/certificates/",
                {
                    "subcontractor_id": s["id"],
                    "cert_type": cert,
                    "issued_by": issuer,
                    "issue_date": f"{TODAY.year}-01-01",
                    "valid_until": f"{TODAY.year + 1}-12-31",
                },
            )
        ag = a.post(
            "/api/v1/subcontractors/agreements/",
            {
                "subcontractor_id": s["id"],
                "project_id": pid,
                "title": "งานระบบไฟฟ้าและแสงสว่าง",
                "total_value": "3950000",
                "currency": "THB",
                "start_date": d(150),
                "end_date": d(400),
                "retention_percent": "5",
                "requires_lien_waiver": False,
                **({"prime_contract_id": self.ctx["contract"]} if self.ctx.get("contract") else {}),
            },
        )
        a.patch(f"/api/v1/subcontractors/agreements/{ag['id']}", {"status": "active"})
        wps = []
        for name, value, pct, st in (
            ("เดินท่อร้อยสายชั้น 1-3", "1200000", "70", "in_progress"),
            ("ตู้ MDB และระบบสายป้อน", "1650000", "20", "in_progress"),
            ("ติดตั้งดวงโคมและสวิตช์", "1100000", "0", "planned"),
        ):
            wps.append(
                a.post(
                    "/api/v1/subcontractors/work-packages/",
                    {
                        "agreement_id": ag["id"],
                        "name": name,
                        "planned_value": value,
                        "completion_percent": pct,
                        "status": st,
                    },
                )
            )
        app1 = a.post(
            "/api/v1/subcontractors/payment-applications/",
            {
                "agreement_id": ag["id"],
                "period_start": d(150),
                "period_end": d(170),
                "gross_amount": "540000",
                "currency": "THB",
                "lines": [{"work_package_id": wps[0]["id"], "claimed_amount": "540000"}],
            },
        )
        a.post(f"/api/v1/subcontractors/payment-applications/{app1['id']}/approve-foreman")
        a.post(f"/api/v1/subcontractors/payment-applications/{app1['id']}/approve-finance", {})
        a.post(f"/api/v1/subcontractors/payment-applications/{app1['id']}/mark-paid")
        app2 = a.post(
            "/api/v1/subcontractors/payment-applications/",
            {
                "agreement_id": ag["id"],
                "period_start": d(171),
                "period_end": d(185),
                "gross_amount": "570000",
                "currency": "THB",
                "lines": [
                    {"work_package_id": wps[0]["id"], "claimed_amount": "300000"},
                    {"work_package_id": wps[1]["id"], "claimed_amount": "270000"},
                ],
            },
        )
        a.post(f"/api/v1/subcontractors/payment-applications/{app2['id']}/approve-foreman")

    def finance_invoices(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        sup = self.ctx["suppliers"]

        def invoice(
            direction: str,
            contact: str,
            number: str,
            day: int,
            lines: list[tuple[str, float, str, float]],
            note: str,
            wht: float = 0,
        ) -> dict:
            sub = sum(q * r for _, q, _, r in lines)
            vat = round(sub * 0.07, 2)
            meta = {"wht_rate": "3", "wht_amount": f"{sub * wht:.2f}"} if wht else {}
            return a.post(
                "/api/v1/finance/",
                {
                    "project_id": pid,
                    "contact_id": contact,
                    "invoice_direction": direction,
                    "invoice_number": number,
                    "invoice_date": ago(day),
                    "due_date": ago(day - 30),
                    "currency_code": "THB",
                    "amount_subtotal": f"{sub:.2f}",
                    "tax_amount": f"{vat:.2f}",
                    "amount_total": f"{sub + vat:.2f}",
                    "retention_amount": "0",
                    "payment_terms_days": "30",
                    "status": "draft",
                    "notes": note,
                    "line_items": [
                        {
                            "description": desc,
                            "quantity": str(q),
                            "unit": u,
                            "unit_rate": str(r),
                            "amount": f"{q * r:.2f}",
                            "vat_rate": "7",
                        }
                        for desc, q, u, r in lines
                    ],
                    "metadata": meta,
                },
            )

        paid = invoice(
            "payable", sup[0], "AP-S-0001", 45, [("คอนกรีตผสมเสร็จ 280 ksc", 120, "ลบ.ม.", 2750)], "ค่าคอนกรีตงานพื้นชั้น 3"
        )
        self._pay_invoice(paid, ago(15), "จ่ายเช็ค กรุงเทพ #0045812", retention="0")
        approved = invoice(
            "payable",
            sup[1],
            "AP-S-0002",
            20,
            [("เหล็กข้ออ้อย DB16", 12, "ตัน", 24500), ("ค่าแรงตัดและดัดเหล็ก", 12, "ตัน", 1500)],
            "ค่าเหล็กเสริมงานคานชั้น 4 หัก ณ ที่จ่าย 3% ค่าแรง",
            wht=0.0,
        )
        a.post(f"/api/v1/finance/{approved['id']}/approve/")
        pending = invoice("payable", sup[2], "AP-S-0003", 8, [("ปูนซีเมนต์ 50 กก.", 400, "ถุง", 139)], "ค่าปูนซีเมนต์งานฉาบ")
        a.post("/api/v1/approval-routes/queue/submit", {"target_kind": "invoice", "target_id": pending["id"]})
        invoice(
            "payable",
            sup[2],
            "AP-S-0004",
            2,
            [("ค่าขนส่งวัสดุเข้าหน้างาน", 6, "เที่ยว", 3500)],
            "ค่าขนส่ง (หัก ณ ที่จ่าย 1%)",
            wht=0.01,
        )

    def change_orders(self, approver: Api | None) -> None:
        a, pid = self.api, self.ctx["pid"]
        meta = {"contract_id": self.ctx["contract"]} if self.ctx.get("contract") else {}
        rows = [
            (
                "เพิ่มห้องประชุมใหญ่ชั้น 5",
                "client_request",
                14,
                [
                    ("ผนังเบากั้นห้อง", "added", "0", "180", "0", "1450", "ตร.ม."),
                    ("ระบบไฟฟ้าและแสงสว่างเพิ่ม", "added", "0", "1", "0", "185000", "งาน"),
                ],
                "approve",
            ),
            (
                "เปลี่ยนวัสดุพื้นโถงต้อนรับเป็นหินแกรนิต",
                "design_change",
                7,
                [("กระเบื้องแกรนิตโต้ → หินแกรนิต", "modified", "320", "320", "950", "2850", "ตร.ม.")],
                "submit",
            ),
            (
                "งานเสริมฐานรากเนื่องจากชั้นดินอ่อน",
                "unforeseen",
                10,
                [("เสาเข็มเจาะเพิ่ม", "added", "0", "6", "0", "28500", "ต้น")],
                "draft",
            ),
        ]
        for title, reason, days, items, end in rows:
            co = a.post(
                "/api/v1/changeorders/",
                {
                    "project_id": pid,
                    "title": title,
                    "description": title,
                    "reason_category": reason,
                    "variation_type": "works_change",
                    "schedule_impact_days": days,
                    "currency": "THB",
                    "metadata": meta,
                },
            )
            for desc, kind, oq, nq, orate, nrate, unit in items:
                a.post(
                    f"/api/v1/changeorders/{co['id']}/items/",
                    {
                        "description": desc,
                        "change_type": kind,
                        "original_quantity": oq,
                        "new_quantity": nq,
                        "original_rate": orate,
                        "new_rate": nrate,
                        "unit": unit,
                    },
                )
            if end in ("approve", "submit"):
                a.post(f"/api/v1/changeorders/{co['id']}/submit/")
            if end == "approve":
                if approver is None:
                    raise ApiError("no second approver available for the change order")
                params = {"boq_id": self.ctx["vo_boq"]} if self.ctx.get("vo_boq") else None
                approver.call("POST", f"/api/v1/changeorders/{co['id']}/approve/", params=params)

    # workforce, equipment ---------------------------------------------------

    def equipment(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        for code, name, cat in (
            ("crane", "รถเครน", "lifting"),
            ("excavator", "รถขุด", "earthmoving"),
            ("pump", "รถปั๊มคอนกรีต", "concrete"),
        ):
            try:
                a.post(
                    "/api/v1/equipment/types/",
                    {
                        "code": f"s-{code}",
                        "name": name,
                        "category": cat,
                        "default_service_interval_hours": 250,
                        "default_inspection_interval_days": 90,
                    },
                )
            except ApiError:
                pass  # type already there
        machines = [
            ("S-EQ-001", "รถเครน 25 ตัน", "s-crane", "Tadano", "GR-250N", 2021, "owned", 3250, 8500000, 6000, 750),
            ("S-EQ-002", "รถขุด PC200", "s-excavator", "Komatsu", "PC200-10", 2019, "owned", 8120, 4200000, 3500, 450),
            ("S-EQ-003", "รถปั๊มคอนกรีต 36 ม.", "s-pump", "Putzmeister", "M36-4", 2020, "rented", 5400, 0, 9000, 1200),
        ]
        ids = []
        for code, name, type_code, mfr, model, year, own, hours, value, per_day, per_hour in machines:
            eq = a.post(
                "/api/v1/equipment/equipment/",
                {
                    "code": code,
                    "name": name,
                    "type_code": type_code,
                    "manufacturer": mfr,
                    "model": model,
                    "serial": f"{code}-SN",
                    "year": year,
                    "ownership": own,
                    "status": "active",
                    "location_lat": 13.8091,
                    "location_lng": 100.6112,
                    "hour_meter": hours,
                    **(
                        {
                            "purchase_date": f"{year}-03-15",
                            "purchase_value": value,
                            "useful_life_years": 10,
                            "residual_value": value * 0.15,
                        }
                        if value
                        else {}
                    ),
                    "currency": "THB",
                    "notes": "ประจำโครงการตัวอย่าง",
                },
            )
            ids.append(eq["id"])
            a.post(
                "/api/v1/equipment/rentals/",
                {
                    "equipment_id": eq["id"],
                    "project_id": pid,
                    "start_date": ago(60),
                    "internal_rate_per_day": per_day,
                    "internal_rate_per_hour": per_hour,
                    "currency": "THB",
                    "status": "active",
                },
            )
            for i in range(3):
                a.post(
                    "/api/v1/equipment/fuel-logs/",
                    {
                        "equipment_id": eq["id"],
                        "logged_at": ago(14 - i * 5),
                        "fuel_liters": 90 + i * 15,
                        "hour_meter_at_fill": hours - 30 + i * 12,
                        "cost": (90 + i * 15) * 31.5,
                        "currency": "THB",
                        "supplier": "ปตท.",
                        "fuel_type": "diesel",
                    },
                )
            a.post(
                f"/api/v1/equipment/equipment/{eq['id']}/telemetry",
                {
                    "recorded_at": ts(ago(1), "17:00"),
                    "hour_meter": hours + 6,
                    "fuel_level": 62,
                    "engine_status": "off",
                    "lat": 13.8091,
                    "lng": 100.6112,
                },
            )
        self.ctx["equipment"] = ids
        sched = a.post(
            "/api/v1/equipment/maintenance-schedules/",
            {
                "equipment_id": ids[0],
                "trigger_type": "hours",
                "trigger_threshold": 250,
                "description": "เปลี่ยนน้ำมันเครื่องและไส้กรอง",
                "next_due_meter": 3500,
            },
        )
        done = a.post(
            "/api/v1/equipment/maintenance-work-orders/",
            {
                "equipment_id": ids[0],
                "schedule_id": sched["id"],
                "scheduled_for": ago(20),
                "status": "scheduled",
                "work_summary": "เซอร์วิส 3,000 ชม.",
                "cost": 12500,
                "currency": "THB",
            },
        )
        a.post(
            "/api/v1/equipment/parts-logs/",
            {
                "equipment_id": ids[0],
                "work_order_id": done["id"],
                "part_number": "FLT-001",
                "description": "ไส้กรองน้ำมันเครื่อง",
                "quantity": 2,
                "unit_cost": 850,
                "currency": "THB",
                "logged_at": ago(20),
            },
        )
        a.post(f"/api/v1/equipment/maintenance-work-orders/{done['id']}/complete", params={"completed_at": ago(19)})
        a.post(
            "/api/v1/equipment/maintenance-work-orders/",
            {
                "equipment_id": ids[1],
                "scheduled_for": (TODAY + timedelta(days=9)).isoformat(),
                "status": "scheduled",
                "work_summary": "ตรวจเช็คระบบไฮดรอลิก",
                "cost": 8000,
                "currency": "THB",
            },
        )
        for eq_id, kind, when, until, result in (
            (ids[0], "quarterly", 70, -20, "pass"),
            (ids[1], "annual", 300, 65, "pass"),
            (ids[2], "pre_use", 3, -365, "conditional"),
        ):
            a.post(
                "/api/v1/equipment/inspections/",
                {
                    "equipment_id": eq_id,
                    "inspection_type": kind,
                    "inspected_at": ago(when),
                    "valid_until": (TODAY - timedelta(days=until)).isoformat(),
                    "inspector_name": "วิศวกรเครื่องกล",
                    "result": result,
                },
            )
        a.post(
            "/api/v1/equipment/damage-reports/",
            {
                "equipment_id": ids[1],
                "reported_at": ago(4),
                "severity": "minor",
                "description": "กระจกห้องคนขับร้าว",
                "repair_cost_estimate": 4500,
                "currency": "THB",
            },
        )

    def workforce(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        workers = []
        for code, name, trade, wage in WORKERS:
            r = a.post(
                "/api/v1/resources/resources/",
                {
                    "code": f"S-{code}",
                    "name": name,
                    "resource_type": "person",
                    "home_project_id": pid,
                    "default_cost_rate": wage / 8,
                    "currency": "THB",
                    "capacity_percent": 100,
                    "status": "active",
                    "notes": f"{trade} ค่าแรงรายวัน {wage} บาท",
                    "metadata": {"trade": trade, "daily_wage": wage},
                },
            )
            workers.append(r["id"])
            a.post(
                "/api/v1/resources/assignments/",
                {
                    "resource_id": r["id"],
                    "project_id": pid,
                    "start_at": ts(ago(60), "08:00"),
                    "end_at": ts(FINISH.isoformat(), "17:00"),
                    "allocation_percent": 100,
                    "status": "confirmed",
                    "cost_rate": wage / 8,
                    "currency": "THB",
                    "notes": trade,
                },
            )
        crew = a.post(
            "/api/v1/resources/resources/",
            {
                "code": "S-CREW-01",
                "name": "ทีมไม้แบบ (8 คน)",
                "resource_type": "crew",
                "home_project_id": pid,
                "default_cost_rate": 500,
                "currency": "THB",
                "status": "active",
                "notes": "ทีมรับเหมาค่าแรง",
            },
        )
        a.post(
            "/api/v1/resources/certifications/",
            {
                "resource_id": workers[0],
                "cert_type": "ช่างปูนฝีมือแรงงานระดับ 2",
                "cert_number": "TH-MS-2207",
                "issued_by": "กรมพัฒนาฝีมือแรงงาน",
                "issue_date": "2025-01-10",
                "valid_until": "2028-01-10",
                "status": "valid",
            },
        )
        a.post(
            "/api/v1/resources/availability/",
            {
                "resource_id": workers[4],
                "window_type": "sick",
                "start_at": ts(ago(2), "00:00"),
                "end_at": ts(ago(1), "23:59"),
                "note": "ลาป่วย",
            },
        )
        a.post(
            "/api/v1/resources/requests/",
            {
                "project_id": pid,
                "title": "ต้องการช่างเหล็กเพิ่ม 4 คน งานหลังคา",
                "start_at": ts(ago(-7), "08:00"),
                "end_at": ts(ago(-40), "17:00"),
                "quantity": 4,
                "priority": "high",
            },
        )
        self.ctx["workers"], self.ctx["crew"] = workers, crew["id"]
        # Ten working days of timesheets; cost codes are BOQ ordinals so they resolve.
        eq = self.ctx.get("equipment") or []
        day, made = TODAY - timedelta(days=1), 0
        while made < 10:
            if day.weekday() < 6:  # Monday-Saturday
                lines = [
                    {
                        "resource_id": w,
                        "hours": 8,
                        "cost_code": "02.001" if i < 3 else "03.001",
                        "started_at": ts(day.isoformat(), "08:00"),
                        "ended_at": ts(day.isoformat(), "17:00"),
                        "break_minutes": 60,
                        "note": WORKERS[i][2],
                    }
                    for i, w in enumerate(workers)
                    if not (i == 4 and made < 2)
                ]
                if made % 3 == 0:
                    lines.append({"resource_id": workers[1], "hours": 2, "cost_code": "02.002", "note": "ล่วงเวลา"})
                if eq:
                    lines.append({"equipment_id": eq[0], "hours": 6, "cost_code": "02.001", "note": "ยกเหล็กและแบบ"})
                sheet = a.post(
                    "/api/v1/field-time/timesheets/",
                    {
                        "project_id": pid,
                        "date": day.isoformat(),
                        "note": "บันทึกเวลาทำงานประจำวัน",
                        "lines": lines,
                    },
                )
                if made >= 1:
                    a.post(f"/api/v1/field-time/timesheets/{sheet['id']}/submit/", {})
                if made >= 2:
                    a.post(f"/api/v1/field-time/timesheets/{sheet['id']}/approve/", {})
                made += 1
            day -= timedelta(days=1)
        self.ctx["timesheet_from"] = (day + timedelta(days=1)).isoformat()

    def payroll(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        start = self.ctx.get("timesheet_from") or ago(14)
        batch = a.post(
            f"/api/v1/payroll/projects/{pid}/batches/",
            {
                "date_from": start,
                "date_to": ago(3),
                "period_label": "ค่าแรงงวดล่าสุด",
                "notes": "ค่าแรงรายวัน",
            },
        )
        detail = a.get(f"/api/v1/payroll/batches/{batch['id']}")
        for entry in (
            items_of(detail.get("entries") if isinstance(detail, dict) else [])[:40] or detail.get("entries", [])[:40]
        ):
            a.post(
                f"/api/v1/payroll/batches/{batch['id']}/entries/{entry['id']}/deductions/",
                {
                    "label": "ประกันสังคม 5%",
                    "deduction_type": "social",
                    "mode": "percentage",
                    "value": "5",
                },
            )
        a.patch(f"/api/v1/payroll/batches/{batch['id']}/submit/")
        a.patch(f"/api/v1/payroll/batches/{batch['id']}/finalize/")

    # documents and reports --------------------------------------------------

    def documents(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        docs = [
            (
                "สัญญาจ้างก่อสร้าง MC-2569-001.pdf",
                "contract",
                "Construction contract MC-2569-001",
                None,
                {"description": "สัญญาจ้างก่อสร้างหลัก ฉบับลงนาม", "tags": ["สัญญา"], "cde_state": "published"},
            ),
            (
                "แบบสถาปัตยกรรม A-101 ผังพื้นชั้น 1.pdf",
                "drawing",
                "A-101 Ground floor plan",
                "A-101",
                {"description": "ผังพื้นชั้น 1", "discipline": "architectural", "cde_state": "published"},
            ),
            (
                "แบบโครงสร้าง S-201 คานชั้น 2.pdf",
                "drawing",
                "S-201 Level 2 beams",
                "S-201",
                {"description": "แบบขยายคานชั้น 2", "discipline": "structural", "cde_state": "shared"},
            ),
            (
                "รายการประกอบแบบ งานระบบไฟฟ้า.pdf",
                "specification",
                "Electrical specification",
                None,
                {"description": "รายการประกอบแบบงานระบบไฟฟ้า", "discipline": "electrical", "cde_state": "published"},
            ),
            (
                "หนังสือขออนุมัติวัสดุ ผนังกระจก.pdf",
                "correspondence",
                "Material submittal - curtain wall",
                None,
                {"description": "ขออนุมัติตัวอย่างวัสดุผนังกระจก", "cde_state": "wip"},
            ),
        ]
        for filename, category, title, drawing, meta in docs:
            params = {"project_id": pid, "category": category, "revision_code": "A"}
            if drawing:
                params["drawing_number"] = drawing
            doc = a.call(
                "POST",
                "/api/v1/documents/upload/",
                params=params,
                files={"file": (filename, tiny_pdf(title), "application/pdf")},
            )
            target = meta.pop("cde_state", "wip")
            a.patch(f"/api/v1/documents/{doc['id']}", meta)
            # Documents move wip → shared → published, one step at a time.
            for state in ("shared", "published"):
                if target == "wip":
                    break
                body = {"cde_state": state}
                if state == "published":  # gate B: shared → published needs an approver's sign-off
                    body["approver_signature"] = "วิศวกรผู้ควบคุมงาน"
                a.patch(f"/api/v1/documents/{doc['id']}", body)
                if state == target:
                    break
        for caption, rgb, day in (
            ("เทคอนกรีตพื้นชั้น 5 โซน A", (150, 150, 140), 3),
            ("ผูกเหล็กเสาชั้น 5", (120, 90, 70), 5),
            ("งานก่ออิฐชั้น 2", (190, 170, 150), 8),
        ):
            a.call(
                "POST",
                "/api/v1/documents/photos/upload/",
                params={"project_id": pid},
                data={
                    "category": "site",
                    "caption": caption,
                    "taken_at": ts(ago(day), "10:00"),
                    "gps_lat": "13.8091",
                    "gps_lon": "100.6112",
                    "tags": "ความคืบหน้า,ตัวอย่าง",
                },
                files={"file": (f"photo-{day}.png", tiny_png(rgb), "image/png")},
            )

    def reports(self) -> None:
        a, pid = self.api, self.ctx["pid"]
        for i, weeks in enumerate((8, 4, 0)):
            a.post(
                "/api/v1/reporting/kpi/snapshot/",
                {
                    "project_id": pid,
                    "snapshot_date": ago(weeks * 7 + 1),
                    "cpi": ["0.99", "0.98", "0.97"][i],
                    "spi": ["0.98", "0.96", "0.95"][i],
                    "budget_consumed_pct": ["31.0", "37.5", "44.2"][i],
                    "schedule_progress_pct": ["30", "36", "41"][i],
                    "open_defects": 5 - i,
                    "open_rfis": 3,
                    "open_submittals": 2,
                    "risk_score_avg": "2.4",
                },
            )
        tpl = a.post(
            "/api/v1/reporting/templates/",
            {
                "name": "รายงานความคืบหน้าประจำเดือน (ตัวอย่าง)",
                "report_type": "progress_report",
                "description": "สรุปความคืบหน้า งบประมาณ และปัญหาประจำเดือน",
            },
        )
        a.post(
            "/api/v1/reporting/generate/",
            {
                "project_id": pid,
                "template_id": tpl["id"],
                "report_type": "progress_report",
                "title": "รายงานความคืบหน้าประจำเดือน",
                "format": "pdf",
            },
        )
        a.post(
            "/api/v1/reporting/generate/",
            {"project_id": pid, "report_type": "cost_report", "title": "รายงานต้นทุนโครงการ", "format": "excel"},
        )

    # second approver --------------------------------------------------------

    def make_approver(self) -> Api | None:
        a = self.api
        temp = "Tmp-" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(14)) + "9"
        own = "Own-" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(14)) + "7"
        try:
            user = a.post(
                "/api/v1/users/",
                {"employee_code": APPROVER_CODE, "full_name": "ผู้อนุมัติ (บัญชีตัวอย่าง)", "password": temp, "role": "admin"},
            )
        except ApiError as exc:
            if "409" not in str(exc):
                raise
            users = [u for u in items_of(a.get("/api/v1/users/", limit=200)) if u.get("employee_code") == APPROVER_CODE]
            if not users:
                raise
            user = users[0]
            a.patch(f"/api/v1/users/{user['id']}", {"is_active": True})
            a.post(f"/api/v1/users/{user['id']}/reset-password/", {"new_password": temp})
        self.ctx["approver_id"] = user["id"]
        c = httpx.Client(base_url=self.base, timeout=60)
        tok = c.post("/api/v1/users/auth/login/", json={"email": APPROVER_CODE, "password": temp})
        if not tok.is_success:
            raise ApiError(f"approver login failed: {tok.status_code} {tok.text[:200]}")
        access = tok.json()["access_token"]
        # An admin-set password must be replaced before anything else works.
        changed = c.post(
            "/api/v1/users/me/change-password/",
            headers={"Authorization": f"Bearer {access}"},
            json={"current_password": temp, "new_password": own},
        )
        if changed.is_success:
            access = changed.json()["access_token"]
        return Api(self.base, access)

    def retire_approver(self) -> None:
        if self.ctx.get("approver_id"):
            self.api.patch(f"/api/v1/users/{self.ctx['approver_id']}", {"is_active": False})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--token", help="admin access token (or use --login/--password)")
    ap.add_argument("--login", help="admin employee ID or email")
    ap.add_argument("--password")
    args = ap.parse_args()

    token = args.token
    if not token:
        if not args.login:
            ap.error("give --token, or --login (the password is asked for if --password is left out)")
        if args.password is None:
            args.password = getpass.getpass(f"Password for {args.login}: ")
        r = httpx.post(
            f"{args.base}/api/v1/users/auth/login/", json={"email": args.login, "password": args.password or ""}
        )
        if not r.is_success:
            print("login failed:", r.status_code, r.text[:200])
            return 1
        token = r.json()["access_token"]

    api = Api(args.base, token)
    existing = [p for p in items_of(api.get("/api/v1/projects/", limit=500)) if p.get("project_code") == PROJECT_CODE]
    if existing:
        print(f"The sample project already exists ({existing[0]['id']}). Nothing created.")
        return 0

    s = Seeder(api, args.base)
    s.section("โครงการและลูกค้า", s.project)
    if "pid" not in s.ctx:
        print("Could not create the project; stopping.")
        return 1
    approver = None
    try:
        approver = s.make_approver()
    except Exception as exc:  # noqa: BLE001
        s.failed.append(("บัญชีผู้อนุมัติชั่วคราว", str(exc)))
    s.section("BOQ และงบประมาณ", s.boq)
    s.section("งบประมาณการเงินและ EVM", s.finance_budget)
    s.section("แผนงานหลัก", s.schedule)
    s.section("ความคืบหน้า", s.progress)
    s.section("งานที่ต้องทำ", s.tasks)
    s.section("บันทึกประจำวัน", s.site_logs)
    s.section("สายอนุมัติ", s.approval_routes)
    s.section("ผู้ขายและผู้รับเหมาช่วง", s.contacts)
    s.section("แคตตาล็อกผู้ขาย", s.catalog)
    s.section("ใบขอซื้อ (PR)", s.requisitions)
    s.section("ใบสั่งซื้อ (PO) และรับของ", s.purchase_orders)
    s.section("ประกวดราคา (RFQ)", s.rfq)
    s.section("คลังวัสดุหน้างาน", s.inventory)
    s.section("สัญญาและงวดงาน", s.contract)
    s.section("ผู้รับเหมาช่วง", s.subcontractor)
    s.section("ใบแจ้งหนี้และการจ่ายเงิน", s.finance_invoices)
    s.section("ใบสั่งเปลี่ยนแปลงงาน (VO)", lambda: s.change_orders(approver))
    s.section("เครื่องจักร", s.equipment)
    s.section("แรงงานและบันทึกเวลา", s.workforce)
    s.section("ค่าแรง (Payroll)", s.payroll)
    s.section("เอกสารและรูปถ่าย", s.documents)
    s.section("รายงาน", s.reports)
    try:
        s.retire_approver()
    except Exception as exc:  # noqa: BLE001
        s.failed.append(("ปิดบัญชีผู้อนุมัติชั่วคราว", str(exc)))

    print()
    print(f"Project: {PROJECT_NAME} ({s.ctx['pid']})")
    print(f"Done: {len(s.ok)} sections")
    for name, err in s.failed:
        print(f"FAILED {name}: {err}")
    return 1 if s.failed else 0


if __name__ == "__main__":
    sys.exit(main())
