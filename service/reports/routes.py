"""
Report API routes — list, view, and configure weekly reports.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.auth.deps import get_current_brand
from service.db.crud import get_brand_by_id, list_reports, get_report_by_id

router = APIRouter()


class ReportSettingsRequest(BaseModel):
    enabled: bool = True
    frequency: str = "weekly"
    extra_emails: list[str] = []


@router.get("/reports")
async def list_brand_reports(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """List all past reports for the current brand."""
    reports = await list_reports(db, brand_id)
    return [
        {
            "id": str(r.id),
            "period_start": r.period_start.isoformat() if r.period_start else None,
            "period_end": r.period_end.isoformat() if r.period_end else None,
            "sent_at": r.sent_at.isoformat() if r.sent_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in reports
    ]


# Settings routes MUST come before {report_id} to avoid matching "settings" as a UUID
@router.get("/reports/settings")
async def get_report_settings(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Get current report settings."""
    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")
    return {
        "enabled": brand.report_enabled,
        "frequency": brand.report_frequency,
        "extra_emails": brand.report_emails or [],
    }


@router.put("/reports/settings")
async def update_report_settings(
    req: ReportSettingsRequest,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Update report preferences."""
    if req.frequency not in ("weekly", "biweekly", "monthly"):
        raise HTTPException(
            status_code=400,
            detail="Frequency must be: weekly, biweekly, or monthly",
        )

    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    brand.report_enabled = req.enabled
    brand.report_frequency = req.frequency
    brand.report_emails = req.extra_emails
    await db.commit()

    return {"status": "ok"}


@router.get("/reports/{report_id}")
async def get_report(
    report_id: str,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Get full report detail including HTML and summary."""
    report = await get_report_by_id(db, report_id, brand_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": str(report.id),
        "report_data": report.report_data,
        "summary": report.summary,
        "html": report.report_html,
        "period_start": report.period_start.isoformat() if report.period_start else None,
        "period_end": report.period_end.isoformat() if report.period_end else None,
        "sent_at": report.sent_at.isoformat() if report.sent_at else None,
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }
