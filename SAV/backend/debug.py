import traceback
try:
    from app.core.config import get_settings
    get_settings()
except Exception as e:
    with open("tb.txt", "w") as f:
        traceback.print_exc(file=f)
