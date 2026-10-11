from src.core.config import settings
from src.web.app import create_app

app = create_app(settings())
