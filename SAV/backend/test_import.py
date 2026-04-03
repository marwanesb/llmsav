import sys
import traceback

try:
    import app.main
    with open("out.txt", "w", encoding="utf-8") as f:
        f.write("Success\n")
except Exception as e:
    with open("out.txt", "w", encoding="utf-8") as f:
        traceback.print_exc(file=f)
