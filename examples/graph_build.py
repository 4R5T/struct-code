"""Example: Build repository graph from Git URL."""

import json

from struct_code.graph import RepoGraph

REPO_URL = "https://github.com/ulab-uiuc/tiny-scientist.git"


def main():
    # Build graph from Git repository
    print(f"Cloning and analyzing: {REPO_URL}")
    graph = RepoGraph.from_git(url=REPO_URL, branch="main", cleanup=True)

    # Show basic statistics
    print(f"\n{graph}")
    print(f"Files: {len(graph.nodes['file'])}")
    print(f"Functions: {len(graph.nodes['function'])}")
    print(f"Classes: {len(graph.nodes['class'])}")
    print(f"Import edges: {len(graph.edges['imports'])}")
    print(f"Call edges: {len(graph.edges['calls'])}")

    # Export to JSON
    with open("graph.json", "w") as f:
        json.dump(graph.to_dict(), f, indent=2)
    print("\n✓ Saved to graph.json")


if __name__ == "__main__":
    main()
