def merge_sorted(a, b, key=lambda x: x):
    merged = []
    i = 0
    j = 0
    while i < len(a) and j < len(b):
        if key(a[i]) <= key(b[j]):
            merged.append(a[i])
            i += 1
        else:
            merged.append(b[j])
            j += 1
    merged.extend(a[i:])
    merged.extend(b[j:])
    return merged


def second_highest_fare(fares):
    first = None
    second = None
    for fare in fares:
        if first is None or fare > first:
            second = first
            first = fare
        elif fare != first and (second is None or fare > second):
            second = fare
    return second


def duplicate_bookings(bookings):
    counts = {}
    for booking in bookings:
        pair = (booking["passenger_id"], booking["trip_id"])
        counts[pair] = counts.get(pair, 0) + 1
    return sorted((pid, tid) for (pid, tid), count in counts.items() if count > 1)


def pairs_for_budget_nested(fares, budget):
    pairs = []
    comparisons = 0
    n = len(fares)
    for i in range(n - 1):
        for j in range(i + 1, n):
            comparisons += 1
            if fares[i] + fares[j] == budget:
                pairs.append((i, j))
    return pairs, comparisons


def pairs_for_budget_hashed(fares, budget):
    seen: dict[int, list[int]] = {}
    pairs = []
    lookups = 0
    for j, fare in enumerate(fares):
        lookups += 1
        for i in seen.get(budget - fare, []):
            pairs.append((i, j))
        seen.setdefault(fare, []).append(j)
    return sorted(pairs), lookups
