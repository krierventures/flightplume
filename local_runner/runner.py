#!/usr/bin/env python3
"""
FlightPlume Local Runner
========================
Downloads your saved config from the web app, runs the analysis
on your local flight data, then uploads results back to the app.

Usage:
    python runner.py

First time: it will ask for your API URL, email, and password.
These are saved to runner_config.json so you only enter them once.
"""

import os
import sys
import json
import zipfile
import math
import ast
import base64
import io
import getpass

import numpy as np
import pandas as pd
from pyproj import Transformer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    import requests
except ImportError:
    print("ERROR: 'requests' not installed. Run: pip install requests")
    sys.exit(1)

RUNNER_CONFIG_FILE = "runner_config.json"
CHUNK_SIZE = 100_000

# ── Aircraft type → category ──────────────────────────────────────────────────
AC_TYPE_TO_CATEGORY = {
    "A119":"Light GA","A124":"Business Jet","A20N":"Narrow Body Jet","A21N":"Narrow Body Jet",
    "A319":"Narrow Body Jet","A320":"Narrow Body Jet","A321":"Narrow Body Jet",
    "A332":"Narrow Body Jet","A333":"Narrow Body Jet","A346":"Narrow Body Jet",
    "AA1":"Light GA","AA5":"Light GA","AC11":"Light GA","AC90":"Light GA","AC95":"Light GA",
    "AEST":"Light GA","AS50":"Light GA","ASTR":"Business Jet","AT72":"Light GA","AT8T":"Light GA",
    "B06":"Light GA","B190":"Light GA","B25":"Light GA","B350":"Light GA","B36T":"Light GA",
    "B38M":"Business Jet","B39M":"Business Jet","B407":"Light GA","B412":"Light GA",
    "B462":"Business Jet","B505":"Light GA","B58T":"Light GA","B60T":"Light GA",
    "B722":"Narrow Body Jet","B733":"Narrow Body Jet","B734":"Narrow Body Jet",
    "B735":"Narrow Body Jet","B737":"Narrow Body Jet","B738":"Narrow Body Jet",
    "B739":"Narrow Body Jet","B742":"Narrow Body Jet","B744":"Narrow Body Jet",
    "B748":"Narrow Body Jet","B752":"Narrow Body Jet","B753":"Narrow Body Jet",
    "B762":"Narrow Body Jet","B763":"Narrow Body Jet","B772":"Narrow Body Jet",
    "B788":"Narrow Body Jet","B789":"Narrow Body Jet","BCS3":"Narrow Body Jet",
    "BE10":"Light GA","BE17":"Light GA","BE18":"Light GA","BE20":"Light GA","BE23":"Light GA",
    "BE30":"Light GA","BE33":"Light GA","BE35":"Light GA","BE36":"Light GA","BE40":"Business Jet",
    "BE55":"Light GA","BE58":"Light GA","BE60":"Light GA","BE76":"Light GA","BE95":"Light GA",
    "BE99":"Light GA","BE9L":"Light GA","BE9T":"Light GA","BL17":"Light GA","BL8":"Light GA",
    "BT36":"Light GA","C10T":"Light GA","C120":"Light GA","C130":"Light GA","C150":"Light GA",
    "C152":"Light GA","C17":"Business Jet","C170":"Light GA","C172":"Light GA","C175":"Light GA",
    "C177":"Light GA","C180":"Light GA","C182":"Light GA","C185":"Light GA","C188":"Light GA",
    "C205":"Light GA","C206":"Light GA","C208":"Light GA","C210":"Light GA","C240":"Light GA",
    "C25A":"Business Jet","C25B":"Business Jet","C25C":"Business Jet","C25M":"Business Jet",
    "C30J":"Light GA","C310":"Light GA","C320":"Light GA","C335":"Light GA","C337":"Light GA",
    "C340":"Light GA","C402":"Light GA","C414":"Light GA","C421":"Light GA","C425":"Light GA",
    "C441":"Light GA","C500":"Business Jet","C501":"Business Jet","C510":"Business Jet",
    "C525":"Business Jet","C550":"Business Jet","C551":"Business Jet","C55B":"Business Jet",
    "C560":"Business Jet","C56X":"Business Jet","C650":"Business Jet","C680":"Business Jet",
    "C68A":"Business Jet","C700":"Business Jet","C72R":"Light GA","C750":"Business Jet",
    "C77R":"Light GA","C82R":"Light GA","C82S":"Light GA","C82T":"Light GA","CH7B":"Light GA",
    "CL30":"Business Jet","CL35":"Business Jet","CL60":"Business Jet","COL4":"Light GA",
    "CRJ":"Light GA","CRJ2":"Narrow Body Jet","CRJ7":"Narrow Body Jet","CRJ9":"Narrow Body Jet",
    "DA40":"Light GA","DA42":"Light GA","DA50":"Light GA","DA62":"Light GA",
    "DC10":"Narrow Body Jet","DC3T":"Light GA","DC91":"Business Jet","DG15":"Light GA",
    "DHC6":"Light GA","DIMO":"Light GA","DV20":"Light GA","E120":"Light GA",
    "E135":"Narrow Body Jet","E145":"Narrow Body Jet","E170":"Narrow Body Jet","E300":"Light GA",
    "E35L":"Business Jet","E50P":"Business Jet","E545":"Business Jet","E550":"Business Jet",
    "E55P":"Business Jet","E75L":"Business Jet","EA50":"Business Jet","EPIC":"Light GA",
    "EV97":"Light GA","EVOT":"Light GA","F15":"Business Jet","F16":"Business Jet",
    "F2TH":"Business Jet","F406":"Light GA","F900":"Business Jet","FA10":"Business Jet",
    "FA20":"Business Jet","FA50":"Business Jet","FA7X":"Business Jet","FA8X":"Business Jet",
    "FDCT":"Light Sport","G150":"Business Jet","G280":"Business Jet","GA5C":"Business Jet",
    "GA6C":"Business Jet","GA7C":"Light GA","GA8C":"Light GA","GALX":"Business Jet",
    "GC1":"Light GA","GL5T":"Business Jet","GL7T":"Business Jet","GLAS":"Light GA",
    "GLEX":"Business Jet","GLF3":"Business Jet","GLF4":"Business Jet","GLF5":"Business Jet",
    "GLF6":"Business Jet","H25B":"Business Jet","H25C":"Business Jet","H47":"Light GA",
    "HA4T":"Business Jet","HDJT":"Business Jet","J3":"Light GA","K100":"Light GA",
    "KODI":"Light GA","L39":"Business Jet","LJ23":"Business Jet","LJ24":"Business Jet",
    "LJ31":"Business Jet","LJ35":"Business Jet","LJ40":"Business Jet","LJ45":"Business Jet",
    "LJ55":"Business Jet","LJ60":"Business Jet","LJ70":"Business Jet","LJ75":"Business Jet",
    "LNC4":"Light GA","LNCE":"Light GA","LNP4":"Light GA","M20P":"Light GA","M20T":"Light GA",
    "M5":"Light GA","M600":"Light GA","M7":"Light GA","M700":"Light GA","MD87":"Business Jet",
    "MU2":"Light GA","NAVI":"Light GA","P06T":"Light GA","P180":"Light GA","P210":"Light GA",
    "P28A":"Light GA","P28B":"Light GA","P28R":"Light GA","P28S":"Light GA","P28U":"Light GA",
    "P32R":"Light GA","P32T":"Light GA","P337":"Light GA","P46T":"Light GA","P47":"Light GA",
    "P51":"Light GA","PA18":"Light GA","PA22":"Light GA","PA24":"Light GA","PA27":"Light GA",
    "PA30":"Light GA","PA31":"Light GA","PA32":"Light GA","PA34":"Light GA","PA44":"Light GA",
    "PA46":"Light GA","PAY1":"Light GA","PAY2":"Light GA","PAY4":"Light GA","PC12":"Light GA",
    "PC24":"Business Jet","PIAT":"Light GA","PRM1":"Business Jet","R22":"Light GA",
    "R44":"Light GA","R66":"Light GA","RJ85":"Narrow Body Jet","RV10":"Light GA",
    "RV12":"Light Sport","RV14":"Light GA","RV6":"Light GA","RV7":"Light GA","S108":"Light GA",
    "S22T":"Light GA","SB20":"Light GA","SF34":"Light GA","SF50":"Business Jet",
    "SR20":"Light GA","SR22":"Light GA","ST75":"Light GA","SW3":"Light GA","SW4":"Light GA",
    "T206":"Light GA","T210":"Light GA","T38":"Light GA","T6":"Light GA","TBM7":"Light GA",
    "TBM8":"Light GA","TBM9":"Light GA","TEX2":"Light GA","TUCA":"Light GA","TUCR":"Light GA",
    "TWEN":"Light GA","UH1":"Light GA","VELO":"Light GA","VTRA":"Light GA","W135":"Light GA",
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def load_envelopes(text_content, ground_elev_msl):
    raw = text_content.replace("\u00a0", " ")
    agl_dict = ast.literal_eval("{\n" + raw + "\n}")
    envelopes_msl = {}
    for prob, pts in agl_dict.items():
        msl_pts = sorted(
            [(ground_elev_msl + float(h), float(r)) for h, r in pts],
            key=lambda x: x[0]
        )
        envelopes_msl[str(prob)] = msl_pts
    prob_levels = sorted(envelopes_msl.keys(), key=lambda s: float(s), reverse=True)
    return envelopes_msl, prob_levels


def radius_from_envelope(env, alt):
    if not env or alt < env[0][0] or alt > env[-1][0]:
        return 0.0
    for i in range(len(env) - 1):
        h0, r0 = env[i]; h1, r1 = env[i+1]
        if h0 <= alt <= h1:
            return r0 if h1 == h0 else r0 + (alt - h0) / (h1 - h0) * (r1 - r0)
    return 0.0


def segment_closest(x1, y1, x2, y2, cx, cy):
    x1c, y1c = x1-cx, y1-cy
    dx, dy = x2-x1, y2-y1
    denom = dx*dx + dy*dy
    if denom == 0:
        return math.sqrt(x1c**2 + y1c**2), 0.0
    t = max(0.0, min(1.0, -(x1c*dx + y1c*dy) / denom))
    px, py = x1c + t*dx, y1c + t*dy
    return math.sqrt(px**2 + py**2), t


def run_analysis(config):
    data_dir        = config["data_dir"]
    envelope_text   = config["envelope_text"]
    cx              = float(config["center_easting"])
    cy              = float(config["center_northing"])
    ground_elev     = float(config["ground_elev_msl"])
    arp_lat         = float(config["arp_lat"])
    arp_lon         = float(config["arp_lon"])
    category_filter = config.get("category_filter") or None
    zoom_range      = float(config.get("zoom_range", 30000))

    col_fid  = config.get("col_flight_id", "Flight ID")
    col_lat  = config.get("col_lat", "Latitude")
    col_lon  = config.get("col_lon", "Longitude")
    col_alt  = config.get("col_alt", "Altitude (ft)")
    col_time = config.get("col_time", "Time (UTC)")
    col_ac   = config.get("col_ac_type", "Type")

    print("Loading envelopes...")
    envelopes, prob_levels = load_envelopes(envelope_text, ground_elev)
    print(f"  Prob levels: {', '.join(prob_levels)}")

    transformer = Transformer.from_crs("EPSG:4326", "EPSG:2232", always_xy=True)
    arp_e, arp_n = transformer.transform(arp_lon, arp_lat)

    zip_files = sorted(f for f in os.listdir(data_dir) if f.lower().endswith(".zip"))
    if not zip_files:
        raise RuntimeError(f"No .zip files found in: {data_dir}")
    print(f"Found {len(zip_files)} zip file(s)\n")

    # ── Pass 1 ────────────────────────────────────────────────────────────────
    intersections = {p: {} for p in envelopes}
    unique_flights = {p: set() for p in envelopes}
    multi_flights  = {p: set() for p in envelopes}
    t_min_map, t_max_map = {}, {}
    last_pt = {}

    for fi, fname in enumerate(zip_files):
        print(f"[Pass 1] {fname} ({fi+1}/{len(zip_files)})...")
        with zipfile.ZipFile(os.path.join(data_dir, fname)) as zf:
            for chunk in pd.read_csv(
                zf.open(zf.namelist()[0]),
                usecols=[col_fid, col_lat, col_lon, col_alt, col_time, col_ac],
                chunksize=CHUNK_SIZE,
            ):
                chunk = chunk.dropna(subset=[col_fid, col_lat, col_lon, col_alt, col_time, col_ac])
                if chunk.empty: continue
                times = pd.to_datetime(chunk[col_time], errors="coerce")
                chunk = chunk[times.notna()]; times = times[times.notna()]
                if chunk.empty: continue

                fids = chunk[col_fid].to_numpy()
                lons = chunk[col_lon].to_numpy(); lats = chunk[col_lat].to_numpy()
                alts = chunk[col_alt].to_numpy()
                acts = chunk[col_ac].astype(str).str.strip().to_numpy()
                tarr = times.to_numpy()
                xs, ys = transformer.transform(lons, lats)

                for fid, t, x, y, alt, ac in zip(fids, tarr, xs, ys, alts, acts):
                    if category_filter and AC_TYPE_TO_CATEGORY.get(ac) != category_filter:
                        continue
                    if t_min_map.get(fid) is None or t < t_min_map[fid]: t_min_map[fid] = t
                    if t_max_map.get(fid) is None or t > t_max_map[fid]: t_max_map[fid] = t

                    if fid in last_pt:
                        xp, yp, ap = last_pt[fid]
                        d, st = segment_closest(xp, yp, x, y, cx, cy)
                        ac2 = float(ap + st * (alt - ap))
                        for prob in prob_levels:
                            r = radius_from_envelope(envelopes[prob], ac2)
                            if r > 0 and d <= r:
                                cnt = intersections[prob].get(fid, 0) + 1
                                intersections[prob][fid] = cnt
                                unique_flights[prob].add(fid)
                                if cnt >= 2: multi_flights[prob].add(fid)
                    last_pt[fid] = (x, y, alt)

    flights_for = {p: set(intersections[p].keys()) for p in envelopes}

    # ── Pass 2 ────────────────────────────────────────────────────────────────
    segments = {p: [] for p in envelopes}
    last_pt2 = {}
    MAX_SEGS = 300_000

    for fi, fname in enumerate(zip_files):
        print(f"[Pass 2] {fname} ({fi+1}/{len(zip_files)})...")
        with zipfile.ZipFile(os.path.join(data_dir, fname)) as zf:
            for chunk in pd.read_csv(
                zf.open(zf.namelist()[0]),
                usecols=[col_fid, col_lat, col_lon, col_ac],
                chunksize=CHUNK_SIZE,
            ):
                chunk = chunk.dropna(subset=[col_fid, col_lat, col_lon, col_ac])
                if chunk.empty: continue
                fids = chunk[col_fid].to_numpy()
                lons = chunk[col_lon].to_numpy(); lats = chunk[col_lat].to_numpy()
                acts = chunk[col_ac].astype(str).str.strip().to_numpy()
                xs, ys = transformer.transform(lons, lats)

                for fid, x, y, ac in zip(fids, xs, ys, acts):
                    if category_filter and AC_TYPE_TO_CATEGORY.get(ac) != category_filter:
                        continue
                    if fid in last_pt2:
                        xp, yp = last_pt2[fid]
                        for prob in prob_levels:
                            if fid in flights_for[prob] and len(segments[prob]) < MAX_SEGS:
                                segments[prob].append((xp, yp, x, y))
                    last_pt2[fid] = (x, y)

    # ── Stats ─────────────────────────────────────────────────────────────────
    print("\nComputing statistics and generating maps...")
    stats = []
    for prob in sorted(prob_levels, key=lambda s: float(s), reverse=True):
        durations = []
        for fid in flights_for[prob]:
            t0, t1 = t_min_map.get(fid), t_max_map.get(fid)
            if t0 and t1:
                dt = float((t1 - t0) / np.timedelta64(1, "h"))
                if dt >= 0: durations.append(dt)
        stats.append({
            "prob": prob,
            "unique_flights": len(unique_flights[prob]),
            "multi_flights": len(multi_flights[prob]),
            "total_intersections": sum(intersections[prob].values()),
            "avg_duration_hr": round(sum(durations)/len(durations), 2) if durations else None,
        })

    # ── Maps ──────────────────────────────────────────────────────────────────
    map_images = {}
    colors = plt.cm.tab10.colors

    for pi, prob in enumerate(prob_levels):
        segs = segments[prob]
        fig, ax = plt.subplots(figsize=(9, 9), facecolor="#0d1117")
        ax.set_facecolor("#0d1117")
        color = colors[pi % len(colors)]
        for x1, y1, x2, y2 in segs:
            ax.plot([x1, x2], [y1, y2], color=color, linewidth=0.25, alpha=0.6)
        env = envelopes.get(prob, [])
        if env:
            max_r = max(r for _, r in env)
            thetas = [2*math.pi*k/360 for k in range(361)]
            ax.plot([cx + max_r*math.cos(t) for t in thetas],
                    [cy + max_r*math.sin(t) for t in thetas],
                    color="#ff4444", linewidth=2.5, zorder=10,
                    label=f"Plume radius ({max_r:,.0f} ft)")
            ax.plot(cx, cy, "o", color="#ff4444", markersize=6, zorder=11)
        ax.set_aspect("equal"); ax.set_xlim(arp_e-zoom_range, arp_e+zoom_range)
        ax.set_ylim(arp_n-zoom_range, arp_n+zoom_range)
        ax.set_xlabel("Easting (ft)", color="#8b949e", fontsize=9)
        ax.set_ylabel("Northing (ft)", color="#8b949e", fontsize=9)
        ax.tick_params(colors="#8b949e")
        for sp in ax.spines.values(): sp.set_edgecolor("#30363d")
        cat = category_filter or "All"
        ax.set_title(f"Prob {prob}  |  {cat}  |  {len(flights_for[prob]):,} flights",
                     color="#e6edf3", fontsize=10, pad=10)
        if env: ax.legend(loc="upper right", fontsize=8,
                          facecolor="#161b22", edgecolor="#30363d", labelcolor="#e6edf3")
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        map_images[prob] = base64.b64encode(buf.read()).decode()
        print(f"  Map generated for prob {prob} ({len(segs):,} segments)")

    return {
        "stats": stats,
        "map_images": map_images,
        "prob_levels": prob_levels,
        "category_filter": category_filter or "All",
    }


# ── Auth / API helpers ────────────────────────────────────────────────────────

def load_runner_config():
    if os.path.exists(RUNNER_CONFIG_FILE):
        with open(RUNNER_CONFIG_FILE) as f:
            return json.load(f)
    return {}

def save_runner_config(rc):
    with open(RUNNER_CONFIG_FILE, "w") as f:
        json.dump(rc, f, indent=2)

def api(method, url, token=None, **kwargs):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = getattr(requests, method)(url, headers=headers, **kwargs)
    r.raise_for_status()
    return r.json()


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 52)
    print("  FlightPlume Local Runner")
    print("=" * 52)

    rc = load_runner_config()

    # ── Step 1: Connect to server ─────────────────────────────────────────────
    api_url = rc.get("api_url")
    if not api_url:
        api_url = input("\nEnter your FlightPlume app URL (e.g. https://flightplume-api.onrender.com): ").strip().rstrip("/")
        rc["api_url"] = api_url
        save_runner_config(rc)

    # ── Step 2: Login ─────────────────────────────────────────────────────────
    token = rc.get("token")
    if token:
        try:
            user = api("get", f"{api_url}/api/auth/me", token=token)
            print(f"\nLogged in as {user['name']} ({user['email']})")
        except Exception:
            token = None

    if not token:
        print("\nLog in to your FlightPlume account:")
        email    = input("  Email: ").strip()
        password = getpass.getpass("  Password: ")
        try:
            resp  = api("post", f"{api_url}/api/auth/login",
                        json={"email": email, "password": password})
            token = resp["token"]
            rc["token"] = token
            save_runner_config(rc)
            print(f"  ✓ Logged in as {resp['user']['name']}")
        except Exception as e:
            print(f"  ✗ Login failed: {e}")
            sys.exit(1)

    # ── Step 3: Pick a config ─────────────────────────────────────────────────
    print("\nFetching your saved configs...")
    configs = api("get", f"{api_url}/api/configs", token=token)

    if not configs:
        print("No configs found. Create one in the web app first.")
        sys.exit(1)

    print("\nAvailable configs:")
    for i, c in enumerate(configs):
        print(f"  [{i+1}] {c['name']}  (saved {c['updated_at'][:10]})")

    choice = input("\nEnter config number to run: ").strip()
    try:
        cfg_meta = configs[int(choice) - 1]
    except (ValueError, IndexError):
        print("Invalid choice.")
        sys.exit(1)

    full_cfg = api("get", f"{api_url}/api/configs/{cfg_meta['id']}", token=token)
    config = full_cfg["config"]

    # ── Step 4: Confirm / override data directory ─────────────────────────────
    saved_dir = config.get("data_dir", "")
    print(f"\nConfig: {cfg_meta['name']}")
    print(f"  Category: {config.get('category_filter') or 'All'}")
    print(f"  Data dir: {saved_dir or '(not set)'}")

    data_dir = input(f"\nData directory path [{saved_dir}]: ").strip()
    if not data_dir:
        data_dir = saved_dir
    if not os.path.isdir(data_dir):
        print(f"ERROR: Directory not found: {data_dir}")
        sys.exit(1)

    zip_count = len([f for f in os.listdir(data_dir) if f.lower().endswith(".zip")])
    print(f"  ✓ Found {zip_count} zip file(s)")
    config["data_dir"] = data_dir

    # ── Step 5: Run ───────────────────────────────────────────────────────────
    print(f"\nStarting analysis... (this may take several minutes)\n")
    try:
        result = run_analysis(config)
    except Exception as e:
        print(f"\nERROR during analysis: {e}")
        import traceback; traceback.print_exc()
        sys.exit(1)

    # ── Step 6: Print summary ─────────────────────────────────────────────────
    print("\n" + "=" * 52)
    print("  RESULTS")
    print("=" * 52)
    print(f"{'Prob':<8} {'Unique Flights':<16} {'Total Ints':<14} {'Avg Duration (hr)'}")
    print("-" * 60)
    for row in result["stats"]:
        print(f"{row['prob']:<8} {row['unique_flights']:<16} "
              f"{row['total_intersections']:<14} {row['avg_duration_hr'] or 'N/A'}")

    # ── Step 7: Upload results ────────────────────────────────────────────────
    result_name = f"{cfg_meta['name']} — {config.get('category_filter') or 'All'}"
    print(f"\nUploading results to web app as '{result_name}'...")
    try:
        resp = api("post", f"{api_url}/api/results", token=token,
                   json={"name": result_name, "config_id": cfg_meta["id"], "result": result})
        print(f"  ✓ Results saved (id: {resp['id']})")
        print(f"\n  View at: {api_url.replace('-api', '')}")
    except Exception as e:
        print(f"  ✗ Upload failed: {e}")
        print("  (Results were computed — saving locally as last_result.json)")
        with open("last_result.json", "w") as f:
            r2 = {k: v for k, v in result.items() if k != "map_images"}
            json.dump(r2, f, indent=2)

    print("\nDone!")


if __name__ == "__main__":
    main()
