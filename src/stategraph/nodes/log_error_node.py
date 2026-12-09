from stategraph.state.state import State
from stategraph.nodes.print_lock import print_lock


def log_error_node(state: State) -> State:
    steps = []

    if state.get("events"):
        steps.append("[ERRORS DETECTED]")
        for err in state["events"]:
            steps.append(f"-> [{err}]")
        state["events"].clear()

    with print_lock:
        for step in (state.get("steps", []) + steps):
            print(f"{step}")

    state["steps"].clear()

    return {
        "steps": state.get("steps", []),
        "events": state.get("events", []),
    }
