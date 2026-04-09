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
            # Reuse the high-quality aggregation logic in AnalyticsService
            AnalyticsService.calculate_daily_metrics(db, sync_date)
            
        print("Real data synchronization complete!")
        
    except Exception as e:
        db.rollback()
        print(f"Error during real data sync: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    sync_real_data()
