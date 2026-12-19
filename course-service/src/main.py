from src.bootstrap import create_app
from src.config import settings

app = create_app(settings())
