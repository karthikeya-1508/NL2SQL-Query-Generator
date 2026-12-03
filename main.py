import argparse

import json

from core.workflow import prepare_request


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the hospital NL2SQL workflow.")
    parser.add_argument(
        "question",
        nargs="*",
        help="Natural-language question to convert into SQL.",
    )
    parser.add_argument(
        "--show-trace",
        action="store_true",
        help="Print the concise workflow trace after the answer.",
    )
    parser.add_argument("--role", default="General analyst", help="Demo role; not authentication")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    question = " ".join(args.question).strip()
    if not question:
        question = input("Ask a hospital database question: ").strip()

    if not question:
        raise SystemExit("No question provided.")

    response = prepare_request(question, args.role)
    print(response.error or response.summary)
    if response.approval.status == "pending":
        print("Approval is pending. Review and approve this request in Streamlit.")
    elif response.results:
        print(json.dumps(response.results[:10], default=str, indent=2))

    if args.show_trace:
        print("\nAgent Trace")
        print("===========")
        print(json.dumps(response.trace, indent=2))


if __name__ == "__main__":
    main()
