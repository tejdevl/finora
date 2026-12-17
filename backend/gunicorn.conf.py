import os

bind = "0.0.0.0:8001"
workers = 3
timeout = 75
max_requests = 600
max_requests_jitter = 50
accesslog = None
errorlog = "-"
loglevel = "critical"
forwarded_allow_ips = os.getenv("TRUSTED_PROXY", "")
secure_scheme_headers = {"X-FORWARDED-PROTO": "https"}
limit_request_line = 4096
limit_request_field_size = 8190
limit_request_fields = 60

