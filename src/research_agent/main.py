import sys

from research_agent.graph import build_graph


def main() -> None:
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        print('usage: python -m research_agent.main "your question"')
        raise SystemExit(1)

    graph = build_graph()
    result = graph.invoke(
        {"question": question},
        {"configurable": {"thread_id": "cli"}},
    )

    print("Trace:")
    for line in result.get("trace", []):
        print(f"  {line}")

    print("\nAccepted:")
    for hit in result.get("accepted", []):
        print(f"  {hit['proof_score']:.2f}  {hit['url']}")

    print("\nRejected:")
    for hit in result.get("rejected", []):
        print(f"  {hit['proof_score']:.2f}  {hit['url']}")

    print("\n" + result.get("answer", ""))
    print(f"\nconfidence: {result.get('confidence', 0.0):.2f}")
    print(f"abstained: {result.get('abstained')}")


if __name__ == "__main__":
    main()
