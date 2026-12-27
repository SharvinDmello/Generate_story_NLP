import argparse
import sys

from dotenv import load_dotenv

from generators import GenerationError
from pipeline import Pipeline


def main():
    parser = argparse.ArgumentParser(description="Continue a story from the terminal.")
    parser.add_argument("prompt")
    parser.add_argument("--engine", choices=["local", "gemini"], default="local")
    parser.add_argument("--model", help="override the default model for that engine")
    args = parser.parse_args()

    load_dotenv()
    try:
        result = Pipeline().process_and_generate(args.prompt, args.engine, args.model)
    except GenerationError as e:
        sys.exit(f"Error: {e}")
    print("=== Memory Summary ===")
    print(result["memory_summary"])
    print("\n=== Continuation ===")
    print(result["continuation"])


if __name__ == "__main__":
    main()
