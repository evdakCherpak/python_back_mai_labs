import logging


class HealthCheckFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.name != "uvicorn.access":
            return True

        # Uvicorn passes client, method, path, HTTP version and status.
        match record.args:
            case (_, "GET", "/service", _, int() as status) if 200 <= status < 300:
                return False
            case _:
                return True
