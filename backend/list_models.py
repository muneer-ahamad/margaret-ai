from openai import OpenAI
from backend.config import get_settings

settings = get_settings()

client = OpenAI(
    api_key=settings.openai_api_key
)

models = sorted(
    model.id for model in client.models.list()
)

for model in models:
    if model.startswith("gpt-"):
        print(model)