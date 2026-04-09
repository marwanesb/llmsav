import json
from datetime import date, timedelta, datetime
from app.core.database import SessionLocal
from app.models import DailyMetrics, TicketTrace
from sqlalchemy import func

def populate():
    db = SessionLocal()
    try:
        print("Starting data population...")
        today = date.today()
        
        # 1. Clean up existing but empty metrics for the last 7 days
        start_date = today - timedelta(days=7)
        db.query(DailyMetrics).filter(DailyMetrics.metric_date >= start_date).delete()
        
        # 2. Add realistic daily metrics for the last 7 days
        # We simulate a "ramp up" or consistent performance
        for i in range(7, -1, -1):
            target_date = today - timedelta(days=i)
            
            # Simulated base numbers
            total = 5 + (i % 3)  # 5, 6, or 7 emails/day
            success = total - (1 if i == 2 else 0) # occasional failure
            auto = int(success * 0.85) # ~85% automation
            latency = 22 + (i * 1.5) # varying latency
            ocr = 0.92 - (i * 0.01) # varying OCR
            
            # Mock category breakdown
            categories = {
                "Software": int(total * 0.4),
                "Maintenance": int(total * 0.3),
                "Other": total - int(total * 0.4) - int(total * 0.3)
            }
            
            new_metric = DailyMetrics(
                metric_date=target_date,
                total_emails_processed=total,
                emails_successful=success,
                emails_failed=total - success,
                automatic_processing_count=auto,
                escalated_count=success - auto,
                avg_response_latency=latency,
                ocr_confidence_avg=ocr,
                automatic_processing_rate=round((auto / total) * 100, 2) if total > 0 else 0,
                category_breakdown=categories, # SQLAlchemy handles serialization
                resync_count=1 if i == 3 else 0,
                classification_accuracy=0.95
            )
            db.add(new_metric)
            print(f"Added metrics for {target_date}")
            
        db.commit()
        print("Successfully populated 7 days of historical data.")
        
        count = db.query(DailyMetrics).count()
        print(f"Total entries in DailyMetrics: {count}")
        
    except Exception as e:
        db.rollback()
        print(f"Error during population: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    populate()
