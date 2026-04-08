"""
Analytics service for aggregating and computing agent performance metrics.
"""

from datetime import datetime, date, timedelta
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, extract
from app.models import TicketTrace, DailyMetrics, HourlyMetrics
import json


class AnalyticsService:
    """Service for computing and retrieving analytics metrics."""

    @staticmethod
    def calculate_daily_metrics(db: Session, target_date: date) -> Optional[Dict]:
        """
        Calculate all metrics for a given day.
        Aggregates data from TicketTrace table.
        """
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())

        # Query all tickets for the day
        tickets = db.query(TicketTrace).filter(
            and_(
                TicketTrace.created_at >= start_of_day,
                TicketTrace.created_at <= end_of_day,
            )
        ).all()

        if not tickets:
            return None

        total_count = len(tickets)
        successful = len([t for t in tickets if t.status not in ["failed", "escalated"]])
        failed = len([t for t in tickets if t.status == "failed"])
        escalated = len([t for t in tickets if t.status == "escalated"])
        automatic = successful - escalated  # Successfully processed without escalation
        
        # Calculate latency if we have timestamp data
        latencies = []
        ocr_scores = []
        categories = {}
        languages = {}

        for ticket in tickets:
            # Latency approximation (if no explicit latency field, use time difference)
            # For now, we'll calculate from created_at to updated_at
            if ticket.updated_at and ticket.created_at:
                latency = (ticket.updated_at - ticket.created_at).total_seconds()
                if latency > 0:
                    latencies.append(latency)

            # OCR scores
            if ticket.ocr_score is not None:
                ocr_scores.append(ticket.ocr_score)

            # Category breakdown
            if ticket.classification:
                categories[ticket.classification] = categories.get(ticket.classification, 0) + 1

            # Language breakdown
            if ticket.language:
                languages[ticket.language] = languages.get(ticket.language, 0) + 1

        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        max_latency = max(latencies) if latencies else 0
        min_latency = min(latencies) if latencies else 0
        ocr_avg = sum(ocr_scores) / len(ocr_scores) if ocr_scores else None
        auto_rate = (automatic / total_count * 100) if total_count > 0 else 0

        return {
            "metric_date": target_date,
            "total_emails_processed": total_count,
            "emails_successful": successful,
            "emails_failed": failed,
            "automatic_processing_count": automatic,
            "escalated_count": escalated,
            "resync_count": 0,  # TODO: Track resync events in TicketTrace
            "avg_response_latency": round(avg_latency, 2),
            "max_response_latency": round(max_latency, 2),
            "min_response_latency": round(min_latency, 2),
            "ocr_confidence_avg": round(ocr_avg, 4) if ocr_avg else None,
            "classification_accuracy": None,  # TODO: Calculate from validation results
            "category_breakdown": categories,
            "language_breakdown": languages,
            "automatic_processing_rate": round(auto_rate, 2),
        }

    @staticmethod
    def get_metrics_range(
        db: Session,
        start_date: date,
        end_date: date,
        grouping: str = "daily"  # daily, weekly, monthly
    ) -> List[Dict]:
        """
        Fetch metrics for a date range with specified grouping.
        Returns aggregated data grouped by day/week/month.
        """

        if grouping == "daily":
            return AnalyticsService._get_daily_metrics(db, start_date, end_date)
        elif grouping == "weekly":
            return AnalyticsService._get_weekly_metrics(db, start_date, end_date)
        elif grouping == "monthly":
            return AnalyticsService._get_monthly_metrics(db, start_date, end_date)
        else:
            return AnalyticsService._get_daily_metrics(db, start_date, end_date)

    @staticmethod
    def _get_daily_metrics(db: Session, start_date: date, end_date: date) -> List[Dict]:
        """Get daily aggregated metrics."""
        metrics = db.query(DailyMetrics).filter(
            and_(
                DailyMetrics.metric_date >= start_date,
                DailyMetrics.metric_date <= end_date,
            )
        ).order_by(DailyMetrics.metric_date).all()

        return [AnalyticsService._metric_to_dict(m) for m in metrics]

    @staticmethod
    def _get_weekly_metrics(db: Session, start_date: date, end_date: date) -> List[Dict]:
        """Get weekly aggregated metrics."""
        daily_metrics = AnalyticsService._get_daily_metrics(db, start_date, end_date)

        # Group by week
        weekly_data = {}
        for metric in daily_metrics:
            week_start = metric["metric_date"] - timedelta(days=metric["metric_date"].weekday())
            week_key = week_start.isoformat()

            if week_key not in weekly_data:
                weekly_data[week_key] = {
                    "week_start": week_start,
                    "total_emails_processed": 0,
                    "emails_successful": 0,
                    "emails_failed": 0,
                    "automatic_processing_count": 0,
                    "escalated_count": 0,
                    "avg_response_latency": 0,
                    "ocr_confidence_avg": 0,
                    "automatic_processing_rate": 0,
                    "count": 0,
                }

            weekly_data[week_key]["total_emails_processed"] += metric.get("total_emails_processed", 0)
            weekly_data[week_key]["emails_successful"] += metric.get("emails_successful", 0)
            weekly_data[week_key]["emails_failed"] += metric.get("emails_failed", 0)
            weekly_data[week_key]["automatic_processing_count"] += metric.get("automatic_processing_count", 0)
            weekly_data[week_key]["escalated_count"] += metric.get("escalated_count", 0)
            weekly_data[week_key]["avg_response_latency"] += metric.get("avg_response_latency", 0)
            weekly_data[week_key]["ocr_confidence_avg"] += metric.get("ocr_confidence_avg", 0)
            weekly_data[week_key]["automatic_processing_rate"] += metric.get("automatic_processing_rate", 0)
            weekly_data[week_key]["count"] += 1

        # Average out the aggregated values
        result = []
        for week_key in sorted(weekly_data.keys()):
            data = weekly_data[week_key]
            count = data.pop("count")
            data["avg_response_latency"] = round(data["avg_response_latency"] / count, 2) if count > 0 else 0
            data["ocr_confidence_avg"] = round(data["ocr_confidence_avg"] / count, 4) if count > 0 else 0
            data["automatic_processing_rate"] = round(data["automatic_processing_rate"] / count, 2) if count > 0 else 0
            data["metric_date"] = data.pop("week_start")
            result.append(data)

        return result

    @staticmethod
    def _get_monthly_metrics(db: Session, start_date: date, end_date: date) -> List[Dict]:
        """Get monthly aggregated metrics."""
        daily_metrics = AnalyticsService._get_daily_metrics(db, start_date, end_date)

        # Group by month
        monthly_data = {}
        for metric in daily_metrics:
            month_key = metric["metric_date"].strftime("%Y-%m")
            month_start = date(metric["metric_date"].year, metric["metric_date"].month, 1)

            if month_key not in monthly_data:
                monthly_data[month_key] = {
                    "month_start": month_start,
                    "total_emails_processed": 0,
                    "emails_successful": 0,
                    "emails_failed": 0,
                    "automatic_processing_count": 0,
                    "escalated_count": 0,
                    "avg_response_latency": 0,
                    "ocr_confidence_avg": 0,
                    "automatic_processing_rate": 0,
                    "count": 0,
                }

            monthly_data[month_key]["total_emails_processed"] += metric.get("total_emails_processed", 0)
            monthly_data[month_key]["emails_successful"] += metric.get("emails_successful", 0)
            monthly_data[month_key]["emails_failed"] += metric.get("emails_failed", 0)
            monthly_data[month_key]["automatic_processing_count"] += metric.get("automatic_processing_count", 0)
            monthly_data[month_key]["escalated_count"] += metric.get("escalated_count", 0)
            monthly_data[month_key]["avg_response_latency"] += metric.get("avg_response_latency", 0)
            monthly_data[month_key]["ocr_confidence_avg"] += metric.get("ocr_confidence_avg", 0)
            monthly_data[month_key]["automatic_processing_rate"] += metric.get("automatic_processing_rate", 0)
            monthly_data[month_key]["count"] += 1

        # Average out the aggregated values
        result = []
        for month_key in sorted(monthly_data.keys()):
            data = monthly_data[month_key]
            count = data.pop("count")
            data["avg_response_latency"] = round(data["avg_response_latency"] / count, 2) if count > 0 else 0
            data["ocr_confidence_avg"] = round(data["ocr_confidence_avg"] / count, 4) if count > 0 else 0
            data["automatic_processing_rate"] = round(data["automatic_processing_rate"] / count, 2) if count > 0 else 0
            data["metric_date"] = data.pop("month_start")
            result.append(data)

        return result

    @staticmethod
    def get_kpi_summary(db: Session, days: int = 7) -> Dict:
        """
        Get summary KPIs for the last N days.
        Returns current performance indicators.
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        metrics = AnalyticsService._get_daily_metrics(db, start_date, end_date)

        if not metrics:
            return {
                "total_emails_processed": 0,
                "automatic_processing_rate": 0,
                "avg_response_latency": 0,
                "ocr_confidence_avg": 0,
                "escalation_rate": 0,
                "success_rate": 0,
            }

        # Aggregate all metrics
        total_processed = sum(m.get("total_emails_processed", 0) for m in metrics)
        total_successful = sum(m.get("emails_successful", 0) for m in metrics)
        total_escalated = sum(m.get("escalated_count", 0) for m in metrics)
        total_automatic = sum(m.get("automatic_processing_count", 0) for m in metrics)

        avg_latency = sum(m.get("avg_response_latency", 0) for m in metrics) / len(metrics) if metrics else 0
        ocr_avg = sum(m.get("ocr_confidence_avg", 0) for m in metrics) / len(metrics) if metrics else 0

        auto_rate = (total_automatic / total_processed * 100) if total_processed > 0 else 0
        escalation_rate = (total_escalated / total_processed * 100) if total_processed > 0 else 0
        success_rate = (total_successful / total_processed * 100) if total_processed > 0 else 0

        return {
            "total_emails_processed": total_processed,
            "automatic_processing_rate": round(auto_rate, 2),
            "avg_response_latency": round(avg_latency, 2),
            "ocr_confidence_avg": round(ocr_avg, 4),
            "escalation_rate": round(escalation_rate, 2),
            "success_rate": round(success_rate, 2),
            "period_days": days,
        }

    @staticmethod
    def get_category_breakdown(db: Session, days: int = 7) -> Dict[str, int]:
        """Get breakdown of tickets by category."""
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())

        results = db.query(
            TicketTrace.classification,
            func.count(TicketTrace.email_id).label("count")
        ).filter(
            and_(
                TicketTrace.created_at >= start_datetime,
                TicketTrace.created_at <= end_datetime,
            )
        ).group_by(TicketTrace.classification).all()

        return {result[0] or "Unknown": result[1] for result in results}

    @staticmethod
    def _metric_to_dict(metric) -> Dict:
        """Convert metric object to dictionary."""
        return {
            "metric_date": metric.metric_date,
            "total_emails_processed": metric.total_emails_processed,
            "emails_successful": metric.emails_successful,
            "emails_failed": metric.emails_failed,
            "automatic_processing_count": metric.automatic_processing_count,
            "escalated_count": metric.escalated_count,
            "avg_response_latency": metric.avg_response_latency,
            "ocr_confidence_avg": metric.ocr_confidence_avg,
            "automatic_processing_rate": metric.automatic_processing_rate,
            "category_breakdown": json.loads(metric.category_breakdown or "{}"),
        }
