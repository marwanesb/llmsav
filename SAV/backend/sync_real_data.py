from datetime import date, timedelta
from app.core.database import SessionLocal
from app.models import DailyMetrics, TicketTrace
from app.services.analytics import AnalyticsService
from sqlalchemy import func

def sync_real_data():
    db = SessionLocal()
    try:
        print("Cleaning up simulated data...")
        db.query(DailyMetrics).delete()
        db.commit()
        print("DailyMetrics table wiped.")

        # Find all unique dates where we have tickets
        print("Scanning TicketTrace for real interaction dates...")
        dates = db.query(func.date(TicketTrace.created_at)).distinct().all()
        dates_to_sync = [d[0] for d in dates if d[0]]
        
        if not dates_to_sync:
            print("No real tickets found in TicketTrace. Dashboard will be empty until tickets are processed.")
            return

        print(f"Found tickets on {len(dates_to_sync)} distinct dates: {dates_to_sync}")
        
        for sync_date in dates_to_sync:
            print(f"Aggregating real metrics for {sync_date}...")
            metrics_data = AnalyticsService.calculate_daily_metrics(db, sync_date)
            
            if metrics_data:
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
            
        print("Real data synchronization complete!")
        
    except Exception as e:
        db.rollback()
        print(f"Error during real data sync: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    sync_real_data()
