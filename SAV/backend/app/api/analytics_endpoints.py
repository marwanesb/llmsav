from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.analytics import AnalyticsService
from datetime import date, timedelta
from typing import Optional, List, Dict

router = APIRouter()

@router.get("/kpis")
def get_kpis(days: int = Query(7, ge=1, le=90), db: Session = Depends(get_db)):
    """Get summary KPIs for the last N days."""
    return {"data": AnalyticsService.get_kpi_summary(db, days)}

@router.get("/charts")
def get_chart_data(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    grouping: str = Query("daily", enum=["daily", "weekly", "monthly"]),
    db: Session = Depends(get_db)
):
    """Get time-series data for analytics charts."""
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=30)
    
    return {"data": AnalyticsService.get_metrics_range(db, start_date, end_date, grouping)}

@router.get("/categories")
def get_categories(days: int = Query(7, ge=1, le=90), db: Session = Depends(get_db)):
    """Get incident category breakdown."""
    return {"data": AnalyticsService.get_category_breakdown(db, days)}

@router.get("/agents")
def get_agents(days: int = Query(7, ge=1, le=90), db: Session = Depends(get_db)):
    """Get individual performance metrics for each autonomous agent."""
    return {"data": AnalyticsService.get_agent_metrics(db, days)}


@router.post("/refresh")
def refresh_analytics(target_date: Optional[date] = None, db: Session = Depends(get_db)):
    """Manually trigger calculation of daily metrics."""
    from app.models import DailyMetrics
    import json

    if not target_date:
        target_date = date.today()
    
    metrics_data = AnalyticsService.calculate_daily_metrics(db, target_date)
    if not metrics_data:
        return {"message": "No data found for this date", "date": target_date}
    
    # Check if exists
    existing = db.query(DailyMetrics).filter(DailyMetrics.metric_date == target_date).first()
    if existing:
        for key, value in metrics_data.items():
            if key in ["category_breakdown", "language_breakdown"]:
                setattr(existing, key, value)
            else:
                setattr(existing, key, value)
    else:
        new_m = DailyMetrics(
            metric_date=metrics_data["metric_date"],
            total_emails_processed=metrics_data["total_emails_processed"],
            emails_successful=metrics_data["emails_successful"],
            emails_failed=metrics_data["emails_failed"],
            automatic_processing_count=metrics_data["automatic_processing_count"],
            escalated_count=metrics_data["escalated_count"],
            resync_count=metrics_data["resync_count"],
            avg_response_latency=metrics_data["avg_response_latency"],
            max_response_latency=metrics_data["max_response_latency"],
            min_response_latency=metrics_data["min_response_latency"],
            ocr_confidence_avg=metrics_data["ocr_confidence_avg"],
            classification_accuracy=metrics_data["classification_accuracy"],
            category_breakdown=metrics_data["category_breakdown"],
            language_breakdown=metrics_data["language_breakdown"],
            automatic_processing_rate=metrics_data["automatic_processing_rate"]
        )
        db.add(new_m)
    
    db.commit()
    return {"message": "Metrics refreshed", "date": target_date, "data": metrics_data}
