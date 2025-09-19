#!/usr/bin/env python3
import csv, math, sys, argparse
from collections import defaultdict
import heapq

# ---------- geo helpers ----------
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dlmb/2)**2
    return 2 * R * math.asin(math.sqrt(a))

# ---------- load GTFS minimal ----------
def load_stops(path="stops.txt"):
    stops = {}  # stop_id -> (name, lat, lon)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            sid = row["stop_id"].strip()
            name = row.get("stop_name", "").strip()
            lat = float(row["stop_lat"])
            lon = float(row["stop_lon"])
            stops[sid] = (name, lat, lon)
    return stops

def load_stop_times(path="stop_times.txt"):
    trips = defaultdict(list)  # trip_id -> list[(seq, stop_id)]
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            tid = row["trip_id"].strip()
            sid = row["stop_id"].strip()
            seq = int(row["stop_sequence"])
            trips[tid].append((seq, sid))
    # ensure ordered
    for tid in trips:
        trips[tid].sort(key=lambda x: x[0])
    return trips

def load_transfers(path="transfers.txt"):
    """Load transfer information from transfers.txt"""
    transfers = defaultdict(list)  # from_stop_id -> [(to_stop_id, transfer_time)]
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                from_stop = row["from_stop_id"].strip()
                to_stop = row["to_stop_id"].strip()
                transfer_type = int(row.get("transfer_type", "2"))
                min_time = int(row.get("min_transfer_time", "60"))
                
                # Only process timed transfers (type 2) and same-station transfers (type 1)
                if transfer_type in [1, 2]:
                    transfers[from_stop].append((to_stop, min_time))
    except FileNotFoundError:
        print(f"Warning: {path} not found, no transfer data loaded")
    return transfers

# ---------- graph build ----------
def build_graph(stops, trips, transfers, walk_radius_m=200.0, transfer_penalty_m=120.0):
    """
    walk_radius_m: create walking edges between any two stops within this radius.
    transfer_penalty_m: added to the walking edge weight to mildly penalize transfers.
    """
    graph = defaultdict(list)  # stop_id -> [(neighbor_id, weight_m, kind)]
    
    # edges from trips (ride edges)
    for tid, arr in trips.items():
        for (seq1, s1), (seq2, s2) in zip(arr, arr[1:]):
            if s1 in stops and s2 in stops:
                _, lat1, lon1 = stops[s1]
                _, lat2, lon2 = stops[s2]
                w = haversine(lat1, lon1, lat2, lon2)
                graph[s1].append((s2, w, "ride"))
                graph[s2].append((s1, w, "ride"))  # treat as undirected
    
    # transfer edges from transfers.txt
    for from_stop, transfer_list in transfers.items():
        if from_stop in stops:
            for to_stop, transfer_time in transfer_list:
                if to_stop in stops:
                    # Convert transfer time (seconds) to distance equivalent
                    # Assume walking speed of 1.4 m/s (5 km/h)
                    transfer_distance = transfer_time * 1.4
                    graph[from_stop].append((to_stop, transfer_distance, "transfer"))
    
    # walking transfer edges (proximity-based)
    # naive O(n^2) is fine for a few thousand stops
    stop_ids = list(stops.keys())
    for i in range(len(stop_ids)):
        s1 = stop_ids[i]
        _, lat1, lon1 = stops[s1]
        for j in range(i+1, len(stop_ids)):
            s2 = stop_ids[j]
            _, lat2, lon2 = stops[s2]
            d = haversine(lat1, lon1, lat2, lon2)
            if d <= walk_radius_m:
                w = d + transfer_penalty_m
                graph[s1].append((s2, w, "walk"))
                graph[s2].append((s1, w, "walk"))
    
    return graph

# ---------- dijkstra ----------
def dijkstra(graph, stops, start, end):
    if start not in stops or end not in stops:
        raise ValueError("Start or end stop_id not present in stops.txt")

    dist = {sid: math.inf for sid in stops}
    prev = {}
    edge_kind = {}  # v -> "ride"/"walk" used to reach v
    dist[start] = 0.0
    pq = [(0.0, start)]
    visited = set()

    while pq:
        d, u = heapq.heappop(pq)
        if u in visited: 
            continue
        visited.add(u)
        if u == end:
            break
        for v, w, kind in graph.get(u, []):
            alt = d + w
            if alt < dist[v]:
                dist[v] = alt
                prev[v] = u
                edge_kind[v] = kind
                heapq.heappush(pq, (alt, v))

    if dist[end] == math.inf:
        return None

    # reconstruct
    path = []
    kinds = []  # edge kinds between nodes
    cur = end
    while True:
        path.append(cur)
        if cur == start:
            break
        kinds.append(edge_kind.get(cur, "?"))
        cur = prev[cur]
    path.reverse()
    kinds.reverse()
    return {"path": path, "kinds": kinds, "distance_m": dist[end]}

# ---------- pretty print ----------
def summarize(stops, res):
    path = res["path"]
    kinds = res["kinds"]

    total_km = res["distance_m"] / 1000.0
    transfers = sum(1 for k in kinds if k in ["walk", "transfer"])

    print("\nRoute summary:")

    segment_start = path[0]
    current_kind = None

    for i in range(1, len(path)):
        step_kind = kinds[i-1]
        if current_kind is None:
            current_kind = step_kind
            segment_start = path[i-1]

        if step_kind != current_kind or i == len(path)-1:
            # close previous segment
            start_name = stops[segment_start][0]
            end_stop = path[i-1] if step_kind != current_kind else path[i]
            end_name = stops[end_stop][0]

            if current_kind == "ride":
                print(f"RIDE: {start_name} → {end_name}")
            elif current_kind == "walk":
                print(f"TRANSFER: walk to {end_name}")
            elif current_kind == "transfer":
                print(f"TRANSFER: {start_name} → {end_name}")

            # start new segment
            current_kind = step_kind
            segment_start = end_stop

    print(f"\nTotal distance: {total_km:.2f} km   (transfers: {transfers})")


# ---------- main ----------
def main():
    ap = argparse.ArgumentParser(description="GTFS shortest path with walking transfers")
    ap.add_argument("start", nargs="?", help="start stop_id")
    ap.add_argument("end", nargs="?", help="end stop_id")
    ap.add_argument("--stops", default="stops.txt")
    ap.add_argument("--stop_times", default="stop_times.txt")
    ap.add_argument("--transfers", default="transfers.txt")
    ap.add_argument("--walk", type=float, default=200.0, help="walking transfer radius in meters (default 200)")
    ap.add_argument("--transfer_penalty", type=float, default=120.0, help="extra meters added to each transfer (default 120)")
    args = ap.parse_args()

    stops = load_stops(args.stops)
    trips = load_stop_times(args.stop_times)
    transfers = load_transfers(args.transfers)
    graph = build_graph(stops, trips, transfers, args.walk, args.transfer_penalty)

    start = args.start or input("Enter start stop_id: ").strip()
    end = args.end or input("Enter end stop_id: ").strip()

    res = dijkstra(graph, stops, start, end)
    if not res:
        print("No route found. Try increasing --walk (e.g., 350 or 500).")
        return
    summarize(stops, res)

if __name__ == "__main__":
    main()
