import os
import multiprocessing

port = os.environ.get("PORT", "8000")
bind = f"0.0.0.0:{port}"

workers = 2
worker_class = "sync"
timeout = 120
keepalive = 5

# Логи в stdout/stderr — journald подхватывает через systemd
accesslog = "-"
errorlog = "-"
loglevel = "info"

proc_name = "dissertation"
preload_app = True
