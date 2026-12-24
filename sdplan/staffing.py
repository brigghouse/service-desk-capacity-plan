"""Agents needed per hour (Erlang C) and what they cost."""
import math


def erlang_c(agents, load):
    """Probability that a contact has to wait. `load` is in erlangs."""
    if agents <= load:
        return 1.0
    b = 1.0
    for n in range(1, agents + 1):          # Erlang B by recursion, stable for large n
        b = load * b / (n + load * b)
    return b / (1 - (load / agents) * (1 - b))


def service_level(agents, per_hour, aht_min, target_s):
    load = per_hour * aht_min / 60
    if agents <= load:
        return 0.0
    return 1 - erlang_c(agents, load) * math.exp(-(agents - load) * target_s / (aht_min * 60))


def agents_needed(per_hour, aht_min=12, target_s=60, target=0.80):
    if per_hour <= 0:
        return 0
    n = max(1, math.ceil(per_hour * aht_min / 60))
    while service_level(n, per_hour, aht_min, target_s) < target:
        n += 1
    return n


def annual_cost(agent_hours_week, shrinkage=0.30, hours_week=37.5, salary=27000, on_cost=0.20):
    """Paid headcount and yearly cost for the rostered hours. Shrinkage covers leave, training and breaks."""
    fte = agent_hours_week / (1 - shrinkage) / hours_week
    return fte, fte * salary * (1 + on_cost)
