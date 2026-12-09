from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from stategraph.nodes import (
    actuate_pump,
    actuate_vent,
    apply_external_weather,
    compute_circadian_cycle,
    compute_dew_point,
    compute_energy_consume,
    compute_leaf_and_vpd,
    compute_new_humidity,
    compute_new_temperature,
    compute_ppfd,
    compute_substrate_moisture,
    curtain_action,
    inject_graph_passive_diffusion,
    log_error_node,
    on_air_quality_data,
    on_light_data,
    pump_action,
    vent_action,
)
from stategraph.state.state import State


def build_stategraph():
    graph_builder = StateGraph(State)

    apply_passive_diffusion, set_graph = inject_graph_passive_diffusion()

    nodes = [
        apply_passive_diffusion,
        compute_circadian_cycle,
        apply_external_weather,
        on_light_data,
        on_air_quality_data,
        compute_new_temperature,
        compute_new_humidity,
        compute_substrate_moisture,
        compute_leaf_and_vpd,
        compute_dew_point,
        compute_ppfd,
        vent_action,
        actuate_vent,
        curtain_action,
        pump_action,
        actuate_pump,
        compute_energy_consume,
        log_error_node,
    ]

    for node in nodes:
        graph_builder.add_node(node.__name__, node)

    # --- Fully sequential chain ---
    graph_builder.add_edge(START, "apply_passive_diffusion")
    graph_builder.add_edge("apply_passive_diffusion", "compute_circadian_cycle")
    graph_builder.add_edge("compute_circadian_cycle", "apply_external_weather")
    graph_builder.add_edge("apply_external_weather", "on_light_data")
    graph_builder.add_edge("on_light_data", "on_air_quality_data")
    graph_builder.add_edge("on_air_quality_data", "compute_new_temperature")
    graph_builder.add_edge("compute_new_temperature", "compute_new_humidity")
    graph_builder.add_edge("compute_new_humidity", "compute_substrate_moisture")
    graph_builder.add_edge("compute_substrate_moisture", "compute_leaf_and_vpd")
    graph_builder.add_edge("compute_leaf_and_vpd", "compute_dew_point")
    graph_builder.add_edge("compute_dew_point", "compute_ppfd")
    graph_builder.add_edge("compute_ppfd", "vent_action")
    graph_builder.add_edge("vent_action", "actuate_vent")
    graph_builder.add_edge("actuate_vent", "curtain_action")
    graph_builder.add_edge("curtain_action", "pump_action")
    graph_builder.add_edge("pump_action", "actuate_pump")
    graph_builder.add_edge("actuate_pump", "compute_energy_consume")
    graph_builder.add_edge("compute_energy_consume", "log_error_node")
    graph_builder.add_edge("log_error_node", END)

    checkpointer = MemorySaver()
    graph = graph_builder.compile(checkpointer=checkpointer)
    set_graph(graph)
    return graph
