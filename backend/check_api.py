import time

from openai import OpenAI
from backend.config import get_settings


settings = get_settings()

client = OpenAI(
    api_key=settings.openai_api_key,
    timeout=20.0,
    max_retries=0,
)


def check_api():
    print("\n=== Margaret API Check ===\n")

    try:
        models = {
            model.id for model in client.models.list()
        }

        print("API authentication: SUCCESS")

        required_models = [
            settings.openai_model,
            settings.openai_stt_model,
            settings.openai_tts_model,
        ]

        for model in required_models:
            status = (
                "AVAILABLE"
                if model in models
                else "NOT LISTED"
            )
            print(f"{model}: {status}")

        start = time.perf_counter()

        response = client.responses.create(
            model=settings.openai_model,
            input="Reply with exactly: Margaret is ready.",
            max_output_tokens=100,
            store=False,
        )

        elapsed = time.perf_counter() - start

        print(f"\nResponse: {response.output_text}")
        print(f"Latency: {elapsed:.2f} seconds")

        if response.usage:
            print(
                f"Input tokens: "
                f"{response.usage.input_tokens}"
            )
            print(
                f"Output tokens: "
                f"{response.usage.output_tokens}"
            )

        print("\nAPI check completed successfully.")

    except Exception as error:
        print(f"\nAPI check failed: {error}")


if __name__ == "__main__":
    check_api()