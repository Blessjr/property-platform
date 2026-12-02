import multiprocessing

bind = "0.0.0.0:8000"
# SQLite handles concurrent readers well but a single writer: keep workers modest.
workers = min(multiprocessing.cpu_count() * 2 + 1, 5)
timeout = 30
accesslog = "-"
errorlog = "-"
