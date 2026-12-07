"""Start the review app: python -m app [--input data] [--output output] [--port 5000]

Folders can also be set with APP_INPUT_DIR / APP_OUTPUT_DIR environment variables.
"""
import argparse
import os

from app.app import create_app


def main():
    """Parse options and run the Flask development server on localhost."""
    parser = argparse.ArgumentParser(prog="python -m app")
    parser.add_argument("--input", default=os.environ.get("APP_INPUT_DIR", "data"))
    parser.add_argument("--output", default=os.environ.get("APP_OUTPUT_DIR", "output"))
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    create_app(args.input, args.output).run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
