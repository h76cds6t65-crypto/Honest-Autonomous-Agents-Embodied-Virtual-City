# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Quarter-hour synthetic boundaries for a sealed offline trial. No civil-time inference."""
from ledger import Conflict, digest

DT = 900
PEERS = ('A', 'B', 'C', 'D')
MODEL = 'room-balance-1'
C_J_K = 2_000_000
UA_W_K = 80


def require(ok, reason):
    if not ok:
        raise Conflict(reason)


def integer(x, low, high):
    return type(x) is int and low <= x <= high


def boundary(step):
    # Linear ramps sample the midpoint of each simulated interval.
    q = (2 * step + 1) % 192
    sun = max(0, 48 - abs(q - 96))
    overcast = 112 <= q < 136
    return dict(source='synthetic-window-v1', start_s=step * DT, duration_s=DT,
                weather='cloudy' if overcast else 'clear',
                outdoor_mC=16_000 + 180 * sun,
                irradiance_W_m2=sun * (4 if overcast else 10))


def init_room():
    return dict(energy_mJ=20_000 * C_J_K, battery_J=216_000,
                soil_mg=80_000, vapour_mg=0)


def advance(s, step, w):
    require(type(w) is dict and set(w) == set(boundary(step)), 'unknown boundary')
    require(type(w['source']) is str and w['source'].strip() and
            w['weather'] in ('clear', 'cloudy') and
            type(w['start_s']) is int and w['start_s'] == step * DT and
            type(w['duration_s']) is int and w['duration_s'] == DT and
            integer(w['outdoor_mC'], -40_000, 60_000) and
            integer(w['irradiance_W_m2'], 0, 1400), 'unknown boundary')
    light = w['irradiance_W_m2']
    # A 1 m² effective window. Sensible heat relative to 0 C.
    before = s['energy_mJ']
    envelope = (w['outdoor_mC'] - before // C_J_K) * UA_W_K * DT
    solar = light * DT * 1000
    lamp = min(5 * DT, s['battery_J']) if light < 20 else 0
    water = min(s['soil_mg'], 12 + light)
    latent = 2450 * water     # mJ, assumed 2450 J/g
    s['battery_J'] -= lamp
    s['soil_mg'] -= water
    s['vapour_mg'] += water
    s['energy_mJ'] += envelope + solar + lamp * 1000 - latent
    return dict(model=MODEL, input_id=digest(w), weather=w['weather'],
                daylight_W_m2=light, room_temp_mC=s['energy_mJ'] // C_J_K,
                device_state=dict(lamp_J=lamp, battery_J=s['battery_J']),
                plant_state=dict(soil_mg=s['soil_mg'], vapour_mg=s['vapour_mg']),
                heat_mJ=dict(before=before, wall=envelope, sun=solar, latent=latent,
                             lamp=lamp * 1000, after=s['energy_mJ']))


def allocate(state, budget):
    """Fixed four queues, equal cost. Bound counts granted opportunities, never wall time."""
    require(integer(budget, 0, len(PEERS)), 'unknown budget')
    i = state['slots']
    chosen = [PEERS[(i + j) % len(PEERS)] for j in range(budget)]
    state['slots'] += budget
    for p in PEERS:
        state['served'][p] += int(p in chosen)
        state['wait'][p] = 0 if p in chosen else state['wait'][p] + 1
    return dict(resident_slot=chosen, backpressure=len(PEERS) - budget,
                first_slot=i, starvation_proof=dict(served=state['served'].copy(),
                unserved_windows=state['wait'].copy(), opportunity_bound=len(PEERS)))
