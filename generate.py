
import sys
from pipeline import Pipeline

def main():
    if len(sys.argv) < 2:
        print("Usage: python generate.py \"Your story prompt here\"")
        sys.exit(1)
    prompt = sys.argv[1]
    p = Pipeline()
    result = p.process_and_generate(prompt)
    print("=== Memory Summary ===")
    print(result["memory_summary"])
    print("\n=== Continuation ===")
    print(result["continuation"])

if __name__ == "__main__":
    main()
