"""Passive diffusion between neighboring zones, including external weather
gradient.  Synchronous version: reads neighbor states from a shared store
populated by the main loop after each zone step."""

from __future__ import annotations

# Shared store: zone_id -> latest state dict (populated by main loop)
zone_state_store: dict = {}


def register_zone_state(zone_id: str, state: dict):
    zone_state_store[zone_id] = state


def get_zone_state(zone_id: str) -> dict:
    return zone_state_store.get(zone_id, {})


from stategraph.state.state import State


def inject_graph_passive_diffusion():
    graph_ref = {}

    def apply_passive_diffusion(state: State) -> State:
        events = []
        steps = []
        delta_temp = 0.0
        delta_rh = 0.0
        delta_co2 = 0.0

        steps.append(f"[apply_passive_diffusion] zone {state.get('zone')}")

        # Neighbor-to-zone diffusion from shared store
        neighbor_states = []
        for nid in state.get("neighbors", []):
            ns = get_zone_state(nid)
            if ns:
                neighbor_states.append(ns)

        for ns in neighbor_states:
            delta_temp += ns.get("air_temp_c", 0.0) - state.get("air_temp_c", 22.0)
            delta_rh += ns.get("relative_humidity_pct", 65.0) - state.get(
                "relative_humidity_pct", 65.0
            )
            delta_co2 += ns.get("co2_ppm", 600.0) - state.get("co2_ppm", 600.0)

        n = len(neighbor_states)
        if n > 0:
            delta_temp /= n
            delta_rh /= n
            delta_co2 /= n

        # External weather gradient
        env = state.get("env", {})
        ext_temp = env.get("external_temp_c", 18.0)
        ext_rh = env.get("external_rh_pct", 60.0)
        ext_co2 = env.get("external_co2_ppm", 420.0)

        ext_weight = 0.3
        delta_temp += ext_weight * (ext_temp - state.get("air_temp_c", 22.0))
        delta_rh += ext_weight * (ext_rh - state.get("relative_humidity_pct", 65.0))
        delta_co2 += ext_weight * (ext_co2 - state.get("co2_ppm", 600.0))

        k_temp = env.get("k_temp", 0.4)
        evap_coeff = env.get("evap_coeff", 0.10)
        k_air = env.get("k_air", 0.03)

        new_temp = state.get("air_temp_c", 22.0) + delta_temp * k_temp
        new_rh = state.get("relative_humidity_pct", 65.0) + delta_rh * evap_coeff
        new_co2 = state.get("co2_ppm", 600.0) + delta_co2 * k_air

        steps.append(
            f"[apply_passive_diffusion] dT={delta_temp:.3f} dRH={delta_rh:.3f} dCO2={delta_co2:.3f}"
        )

        return {
            "air_temp_c": new_temp,
            "relative_humidity_pct": new_rh,
            "co2_ppm": new_co2,
            "external_temp_c": ext_temp,
            "external_rh_pct": ext_rh,
            "external_co2_ppm": ext_co2,
            "steps": steps,
            "events": events,
        }

    def set_graph(graph):
        graph_ref["graph"] = graph

    return apply_passive_diffusion, set_graph
