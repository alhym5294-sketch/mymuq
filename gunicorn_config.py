#!/usr/bin/env python
"""
Gunicorn configuration for Dalal Real Estate Platform
Production WSGI server settings
"""

import multiprocessing
import os

# Server socket
bind = "0.0.0.0:8000"
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 50
timeout = 300
keepalive = 2

# Process naming
proc_name = "dalal"

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Server mechanics
daemon = False
pidfile = "/tmp/gunicorn.pid"
umask = 0o007
user = None
group = None
tmp_upload_dir = None

# SSL (if using SSL directly with Gunicorn, otherwise use Nginx)
# keyfile = "/path/to/keyfile"
# certfile = "/path/to/certfile"

# Process naming
reload = False
