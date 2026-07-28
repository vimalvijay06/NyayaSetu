"""
Member 3 repository — authority directory, timeline, SLA, notifications.

Uses an in-memory store by default so the AI service and tests run without
PostgreSQL. When DATABASE_URL is reachable, SQLAlchemy persistence is used.
"""

from __future__ import annotations

import threading
from copy import deepcopy
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from app.agents.member3.schemas import (
    AuthorityInfo,
    CaseType,
    DeliveryStatus,
    SlaStatus,
    TimelineEntry,
    TrackingSnapshot,
)
from app.agents.member3.utils import (
    CASE_TYPE_AUTHORITY_MAP,
    CASE_TYPE_NEXT_STEPS,
    haversine_km,
    normalize_district,
    normalize_state,
    try_geocode,
)
from app.core.config import settings


# ------------------------------------------------------------
# Seed data — Tamil Nadu districts (MVP)
# ------------------------------------------------------------

_TN_AUTHORITIES: List[Dict[str, Any]] = [
    # Kallakurichi
    {
        "case_type": "consumer_complaint",
        "authority_type": "consumer_commission",
        "name": "District Consumer Disputes Redressal Commission, Kallakurichi",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "Collectorate Campus, Kallakurichi, Tamil Nadu",
        "phone": "04151-222100",
        "email": "dcdrc.kallakurichi@tn.gov.in",
        "jurisdiction": "Kallakurichi District",
        "latitude": 11.7380,
        "longitude": 78.9621,
    },
    {
        "case_type": "salary_issue",
        "authority_type": "labour_department",
        "name": "Office of the Labour Officer, Kallakurichi",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "Labour Department, Kallakurichi",
        "phone": "04151-222200",
        "email": "labour.kallakurichi@tn.gov.in",
        "jurisdiction": "Kallakurichi District",
        "latitude": 11.7400,
        "longitude": 78.9650,
    },
    {
        "case_type": "pf_issue",
        "authority_type": "epfo",
        "name": "EPFO Regional Office (Villupuram / Kallakurichi jurisdiction)",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "EPFO, Villupuram Region",
        "phone": "1800118005",
        "email": "ro.viluppuram@epfindia.gov.in",
        "jurisdiction": "Kallakurichi / Villupuram",
        "latitude": 11.9400,
        "longitude": 79.4900,
    },
    {
        "case_type": "rti",
        "authority_type": "information_commission",
        "name": "Tamil Nadu State Information Commission",
        "district": "Chennai",
        "state": "Tamil Nadu",
        "address": "No.2, Thiyagaraya Road, Teynampet, Chennai – 600018",
        "phone": "044-24357580",
        "email": "scic@tn.gov.in",
        "jurisdiction": "Tamil Nadu",
        "latitude": 13.0400,
        "longitude": 80.2500,
    },
    {
        "case_type": "domestic_abuse",
        "authority_type": "protection_officer",
        "name": "Protection Officer / District Social Welfare Office, Kallakurichi",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "District Social Welfare Office, Kallakurichi",
        "phone": "181",
        "email": "dsw.kallakurichi@tn.gov.in",
        "jurisdiction": "Kallakurichi District",
        "latitude": 11.7385,
        "longitude": 78.9610,
    },
    {
        "case_type": "undertrial_bail",
        "authority_type": "dlsa",
        "name": "District Legal Services Authority, Kallakurichi",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "District Court Complex, Kallakurichi",
        "phone": "15100",
        "email": "dlsa.kallakurichi@tnlsa.gov.in",
        "jurisdiction": "Kallakurichi District",
        "latitude": 11.7390,
        "longitude": 78.9630,
    },
    {
        "case_type": "property_dispute",
        "authority_type": "revenue_court",
        "name": "Revenue Divisional Office / Sub-Registrar, Kallakurichi",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "RDO Office, Kallakurichi",
        "phone": "04151-222300",
        "email": "rdo.kallakurichi@tn.gov.in",
        "jurisdiction": "Kallakurichi District",
        "latitude": 11.7370,
        "longitude": 78.9600,
    },
    {
        "case_type": "rental_dispute",
        "authority_type": "rent_controller",
        "name": "Rent Controller / Civil Court, Kallakurichi",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "District Court Complex, Kallakurichi",
        "phone": "04151-222400",
        "email": "court.kallakurichi@tn.gov.in",
        "jurisdiction": "Kallakurichi District",
        "latitude": 11.7395,
        "longitude": 78.9640,
    },
    {
        "case_type": "elderly_support",
        "authority_type": "protection_officer",
        "name": "Maintenance Tribunal / District Social Welfare, Kallakurichi",
        "district": "Kallakurichi",
        "state": "Tamil Nadu",
        "address": "District Social Welfare Office, Kallakurichi",
        "phone": "14567",
        "email": "dsw.kallakurichi@tn.gov.in",
        "jurisdiction": "Kallakurichi District",
        "latitude": 11.7382,
        "longitude": 78.9615,
    },
    # Chennai DLSA fallback + common forums
    {
        "case_type": "undertrial_bail",
        "authority_type": "dlsa",
        "name": "District Legal Services Authority, Chennai",
        "district": "Chennai",
        "state": "Tamil Nadu",
        "address": "High Court Campus / District Court, Chennai",
        "phone": "15100",
        "email": "dlsa.chennai@tnlsa.gov.in",
        "jurisdiction": "Chennai District",
        "latitude": 13.0878,
        "longitude": 80.2785,
    },
    {
        "case_type": "consumer_complaint",
        "authority_type": "consumer_commission",
        "name": "District Consumer Disputes Redressal Commission, Chennai (South)",
        "district": "Chennai",
        "state": "Tamil Nadu",
        "address": "Chennai South, Tamil Nadu",
        "phone": "044-24321234",
        "email": "dcdrc.chennai@tn.gov.in",
        "jurisdiction": "Chennai District",
        "latitude": 13.0600,
        "longitude": 80.2500,
    },
    {
        "case_type": "salary_issue",
        "authority_type": "labour_department",
        "name": "Commissionerate of Labour, Chennai",
        "district": "Chennai",
        "state": "Tamil Nadu",
        "address": "DMS Campus, Teynampet, Chennai",
        "phone": "044-24321200",
        "email": "col.tn@nic.in",
        "jurisdiction": "Tamil Nadu",
        "latitude": 13.0450,
        "longitude": 80.2480,
    },
    {
        "case_type": "other",
        "authority_type": "dlsa",
        "name": "Tamil Nadu State Legal Services Authority (TNSLSA)",
        "district": "Chennai",
        "state": "Tamil Nadu",
        "address": "High Court Buildings, Chennai",
        "phone": "15100",
        "email": "tnslsa@tn.gov.in",
        "jurisdiction": "Tamil Nadu",
        "latitude": 13.0878,
        "longitude": 80.2785,
    },
]

_DEFAULT_SLA: Dict[str, Dict[str, Any]] = {
    "consumer_complaint": {"response_days": 30, "reminder_days_before": 5, "description": "Consumer forum first response window"},
    "salary_issue": {"response_days": 30, "reminder_days_before": 5, "description": "Labour department grievance window"},
    "pf_issue": {"response_days": 30, "reminder_days_before": 5, "description": "EPFO grievance response window"},
    "rti": {"response_days": 30, "reminder_days_before": 5, "description": "RTI appeal / commission window"},
    "domestic_abuse": {"response_days": 7, "reminder_days_before": 2, "description": "Urgent protection-officer follow-up"},
    "undertrial_bail": {"response_days": 15, "reminder_days_before": 3, "description": "Bail-review / DLSA routing SLA"},
    "property_dispute": {"response_days": 45, "reminder_days_before": 7, "description": "Revenue / property dispute follow-up"},
    "rental_dispute": {"response_days": 30, "reminder_days_before": 5, "description": "Rental dispute follow-up"},
    "elderly_support": {"response_days": 15, "reminder_days_before": 3, "description": "Senior citizen maintenance tribunal window"},
    "other": {"response_days": 30, "reminder_days_before": 5, "description": "Default SLA"},
}


class Member3Repository:
    """Thread-safe in-memory repository with optional SQLAlchemy sync later."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._authorities: List[Dict[str, Any]] = deepcopy(_TN_AUTHORITIES)
        self._timelines: Dict[str, List[TimelineEntry]] = {}
        self._meta: Dict[str, Dict[str, Any]] = {}
        self._notifications: List[Dict[str, Any]] = []
        self._sla = deepcopy(_DEFAULT_SLA)
        self._use_db = False
        self._engine = None
        self._session_factory = None
        self._try_init_db()

    def _try_init_db(self) -> None:
        """Attempt SQLAlchemy connection; fall back silently to memory."""
        url = getattr(settings, "DATABASE_URL", "") or ""
        if not url or "sqlite" not in url and "postgresql" not in url:
            # Still allow postgresql attempts
            pass
        if not url:
            return
        try:
            from sqlalchemy import create_engine
            from sqlalchemy.orm import sessionmaker
            from app.agents.member3.db.models import Base

            self._engine = create_engine(url, pool_pre_ping=True)
            # Only create member3 tables; do not wipe shared schema
            Base.metadata.create_all(self._engine)
            self._session_factory = sessionmaker(bind=self._engine)
            self._use_db = True
            self._seed_db_if_empty()
        except Exception:
            self._use_db = False
            self._engine = None
            self._session_factory = None

    def _seed_db_if_empty(self) -> None:
        if not self._session_factory:
            return
        from app.agents.member3.db.models import AuthorityDirectory, SlaConfig

        session = self._session_factory()
        try:
            if session.query(AuthorityDirectory).count() == 0:
                for row in self._authorities:
                    session.add(AuthorityDirectory(**row))
            if session.query(SlaConfig).count() == 0:
                for case_type, cfg in self._sla.items():
                    session.add(
                        SlaConfig(
                            case_type=case_type,
                            response_days=cfg["response_days"],
                            reminder_days_before=cfg["reminder_days_before"],
                            description=cfg.get("description"),
                        )
                    )
            session.commit()
        except Exception:
            session.rollback()
        finally:
            session.close()

    # --------------------------------------------------------
    # Authority matching
    # --------------------------------------------------------

    def list_authorities(self) -> List[Dict[str, Any]]:
        with self._lock:
            if self._use_db and self._session_factory:
                from app.agents.member3.db.models import AuthorityDirectory

                session = self._session_factory()
                try:
                    rows = session.query(AuthorityDirectory).filter_by(is_active=True).all()
                    return [
                        {
                            "case_type": r.case_type,
                            "authority_type": r.authority_type,
                            "name": r.name,
                            "district": r.district,
                            "state": r.state,
                            "address": r.address,
                            "phone": r.phone,
                            "email": r.email,
                            "jurisdiction": r.jurisdiction,
                            "latitude": r.latitude,
                            "longitude": r.longitude,
                        }
                        for r in rows
                    ]
                finally:
                    session.close()
            return deepcopy(self._authorities)

    def find_authority(
        self,
        case_type: CaseType,
        district: Optional[str],
        state: Optional[str] = "Tamil Nadu",
        user_lat: Optional[float] = None,
        user_lon: Optional[float] = None,
    ) -> AuthorityInfo:
        district_n = normalize_district(district)
        state_n = normalize_state(state)
        case_key = case_type.value if isinstance(case_type, CaseType) else str(case_type)
        authority_type = CASE_TYPE_AUTHORITY_MAP.get(
            case_type if isinstance(case_type, CaseType) else CaseType(case_key),
            "dlsa",
        )

        rows = self.list_authorities()

        # 1) Exact district + case_type
        exact = [
            r
            for r in rows
            if r["case_type"] == case_key
            and normalize_district(r["district"]) == district_n
            and normalize_state(r["state"]) == state_n
        ]
        if exact:
            return self._to_authority(exact[0], user_lat, user_lon)

        # 2) Same case_type + state (any district)
        same_type = [
            r
            for r in rows
            if r["case_type"] == case_key and normalize_state(r["state"]) == state_n
        ]
        if same_type:
            best = self._nearest(same_type, district_n, state_n, user_lat, user_lon)
            return self._to_authority(best, user_lat, user_lon)

        # 3) Same authority_type in state
        same_atype = [
            r
            for r in rows
            if r["authority_type"] == authority_type and normalize_state(r["state"]) == state_n
        ]
        if same_atype:
            best = self._nearest(same_atype, district_n, state_n, user_lat, user_lon)
            return self._to_authority(best, user_lat, user_lon)

        # 4) Fallback DLSA / generic
        fallback = next(
            (r for r in rows if r["case_type"] == "other" and normalize_state(r["state"]) == state_n),
            None,
        )
        if fallback:
            return self._to_authority(fallback, user_lat, user_lon)

        return AuthorityInfo(
            name=f"District Legal Services Authority ({district_n or 'District HQ'})",
            type="dlsa",
            address=None,
            phone="15100",
            email=None,
            jurisdiction=f"{district_n or 'District'} / {state_n}",
            distance_km=None,
        )

    def recommended_next_step(self, case_type: CaseType) -> str:
        return CASE_TYPE_NEXT_STEPS.get(case_type, CASE_TYPE_NEXT_STEPS[CaseType.OTHER])

    def _nearest(
        self,
        rows: List[Dict[str, Any]],
        district: str,
        state: str,
        user_lat: Optional[float],
        user_lon: Optional[float],
    ) -> Dict[str, Any]:
        if user_lat is None or user_lon is None:
            # Try geocode district for distance ranking
            coords = try_geocode(f"{district}, {state}", getattr(settings, "OPENSTREETMAP_USER_AGENT", "nyayasetu-app"))
            if coords:
                user_lat, user_lon = coords

        if user_lat is not None and user_lon is not None:
            scored = []
            for r in rows:
                if r.get("latitude") is not None and r.get("longitude") is not None:
                    dist = haversine_km(user_lat, user_lon, float(r["latitude"]), float(r["longitude"]))
                else:
                    dist = 9999.0
                scored.append((dist, r))
            scored.sort(key=lambda x: x[0])
            return scored[0][1]

        # Prefer matching district name substring, else first
        for r in rows:
            if district and district.lower() in normalize_district(r["district"]).lower():
                return r
        return rows[0]

    def _to_authority(
        self,
        row: Dict[str, Any],
        user_lat: Optional[float],
        user_lon: Optional[float],
    ) -> AuthorityInfo:
        distance = None
        if (
            user_lat is not None
            and user_lon is not None
            and row.get("latitude") is not None
            and row.get("longitude") is not None
        ):
            distance = haversine_km(user_lat, user_lon, float(row["latitude"]), float(row["longitude"]))
        return AuthorityInfo(
            name=row["name"],
            type=row["authority_type"],
            address=row.get("address"),
            phone=row.get("phone"),
            email=row.get("email"),
            jurisdiction=row.get("jurisdiction"),
            distance_km=distance,
        )

    # --------------------------------------------------------
    # Timeline / SLA
    # --------------------------------------------------------

    def get_sla(self, case_type: str) -> Dict[str, Any]:
        return deepcopy(self._sla.get(case_type, self._sla["other"]))

    def append_timeline(
        self,
        case_id: str,
        state: str,
        actor: str = "system",
        notes: Optional[str] = None,
        case_type: Optional[str] = None,
        next_deadline: Optional[datetime] = None,
    ) -> TrackingSnapshot:
        with self._lock:
            entry = TimelineEntry(
                state=state,
                timestamp=datetime.utcnow(),
                actor=actor,
                notes=notes,
            )
            self._timelines.setdefault(case_id, []).append(entry)

            meta = self._meta.setdefault(
                case_id,
                {
                    "current_state": state,
                    "next_deadline": None,
                    "sla_status": SlaStatus.ON_TRACK.value,
                    "escalation_count": 0,
                    "case_type": case_type or "other",
                },
            )
            meta["current_state"] = state
            if case_type:
                meta["case_type"] = case_type
            if next_deadline is not None:
                meta["next_deadline"] = next_deadline
            elif meta.get("next_deadline") is None and case_type:
                days = self.get_sla(case_type)["response_days"]
                meta["next_deadline"] = datetime.utcnow() + timedelta(days=days)

            if state.lower() in {"escalated", "escalation recommended"}:
                meta["escalation_count"] = int(meta.get("escalation_count", 0)) + 1

            meta["sla_status"] = self._compute_sla_status(meta.get("next_deadline"), meta.get("case_type")).value

            if self._use_db and self._session_factory:
                self._persist_timeline(case_id, entry, meta)

            return self.get_tracking(case_id)

    def _persist_timeline(self, case_id: str, entry: TimelineEntry, meta: Dict[str, Any]) -> None:
        from app.agents.member3.db.models import CaseTimelineRow, CaseTrackingMeta

        session = self._session_factory()
        try:
            session.add(
                CaseTimelineRow(
                    case_id=case_id,
                    state=entry.state,
                    timestamp=entry.timestamp,
                    actor=entry.actor,
                    notes=entry.notes,
                )
            )
            existing = session.query(CaseTrackingMeta).filter_by(case_id=case_id).one_or_none()
            if existing:
                existing.current_state = meta["current_state"]
                existing.next_deadline = meta.get("next_deadline")
                existing.sla_status = meta.get("sla_status")
                existing.escalation_count = meta.get("escalation_count", 0)
                existing.case_type = meta.get("case_type")
                existing.updated_at = datetime.utcnow()
            else:
                session.add(
                    CaseTrackingMeta(
                        case_id=case_id,
                        current_state=meta["current_state"],
                        next_deadline=meta.get("next_deadline"),
                        sla_status=meta.get("sla_status"),
                        escalation_count=meta.get("escalation_count", 0),
                        case_type=meta.get("case_type"),
                    )
                )
            session.commit()
        except Exception:
            session.rollback()
        finally:
            session.close()

    def get_tracking(self, case_id: str) -> TrackingSnapshot:
        with self._lock:
            timeline = deepcopy(self._timelines.get(case_id, []))
            meta = self._meta.get(case_id, {})
            sla = self._compute_sla_status(meta.get("next_deadline"), meta.get("case_type"))
            return TrackingSnapshot(
                case_id=case_id,
                timeline=timeline,
                next_deadline=meta.get("next_deadline"),
                sla_status=sla,
                escalation_count=int(meta.get("escalation_count", 0)),
                current_state=meta.get("current_state"),
            )

    def list_cases_for_sla_scan(self) -> List[Dict[str, Any]]:
        with self._lock:
            out = []
            for case_id, meta in self._meta.items():
                out.append({"case_id": case_id, **deepcopy(meta)})
            return out

    def update_sla_status(self, case_id: str, status: SlaStatus) -> None:
        with self._lock:
            if case_id in self._meta:
                self._meta[case_id]["sla_status"] = status.value

    def _compute_sla_status(self, next_deadline: Optional[datetime], case_type: Optional[str]) -> SlaStatus:
        if not next_deadline:
            return SlaStatus.ON_TRACK
        now = datetime.utcnow()
        if next_deadline < now:
            return SlaStatus.BREACHED
        reminder_days = self.get_sla(case_type or "other")["reminder_days_before"]
        if next_deadline <= now + timedelta(days=reminder_days):
            return SlaStatus.AT_RISK
        return SlaStatus.ON_TRACK

    # --------------------------------------------------------
    # Notifications
    # --------------------------------------------------------

    def log_notification(self, payload: Dict[str, Any]) -> None:
        with self._lock:
            self._notifications.append(deepcopy(payload))
            if self._use_db and self._session_factory:
                from app.agents.member3.db.models import NotificationLog

                session = self._session_factory()
                try:
                    session.add(
                        NotificationLog(
                            case_id=payload.get("case_id"),
                            channel=payload.get("channel"),
                            language=payload.get("language"),
                            message=payload.get("message"),
                            explanation_of=payload.get("explanation_of"),
                            delivery_status=payload.get("delivery_status", DeliveryStatus.QUEUED.value),
                            sent_at=payload.get("sent_at") or datetime.utcnow(),
                        )
                    )
                    session.commit()
                except Exception:
                    session.rollback()
                finally:
                    session.close()

    def list_notifications(self, case_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if case_id:
                return [n for n in self._notifications if n.get("case_id") == case_id]
            return deepcopy(self._notifications)

    def reset_memory(self) -> None:
        """Test helper — clear mutable in-memory state."""
        with self._lock:
            self._timelines.clear()
            self._meta.clear()
            self._notifications.clear()


# Process-wide singleton
repository = Member3Repository()
