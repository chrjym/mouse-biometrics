#!/usr/bin/env python3
"""Data points (recorded mouse events) per Balabit session, per user, and in the sessions an experiment uses at k sessions per user (every split of config.yaml, the notebook's draw) -> runs/datapoints/."""

import argparse
from importlib import import_module
from pathlib import Path

import pandas as pd

cfg_mod = import_module("00_config")
draw_mod = import_module("08_plot_matches")

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "datapoints"
DEFAULT_SPLITS = [[1, 5], [5, 1], [3, 2], [2, 3]]  # [legitimate, impostor], the notebook's experiments 1 and 2


def settings(hash_folder: str | None) -> dict:
    """config.yaml, or the snapshot of a hash folder (its seed, labels_file, dataset_dir); splits from config.yaml."""
    config = cfg_mod.load_config()
    if hash_folder:
        snapshots = sorted((cfg_mod.RUNS / hash_folder).glob("*/config.yaml"))
        if not snapshots:
            raise SystemExit(f"no config.yaml snapshot under runs/{hash_folder}/")
        snapshot = cfg_mod.load_config(snapshots[0])
        config = {**snapshot, "splits": snapshot.get("splits") or config.get("splits")}
    config["splits"] = config.get("splits") or DEFAULT_SPLITS
    return config


def labelled_illegal() -> set[str]:
    """Sessions public_labels.csv marks is_illegal = 1 (whether or not labels_file drops them)."""
    path = ROOT / "datasets/balabit/public_labels.csv"
    return cfg_mod.illegal_sessions({"labels_file": "datasets/balabit/public_labels.csv"}) if path.exists() else set()


def count_session(path: Path) -> dict:
    """Raw rows of one session file, the rows the matching drops, and its length in time."""
    raw = pd.read_csv(path)
    glitch = (raw["x"] >= cfg_mod.INVALID_COORDINATE) | (raw["y"] >= cfg_mod.INVALID_COORDINATE)
    t = raw["client timestamp"]
    return {"data_points": len(raw), "glitch_rows": int(glitch.sum()),
            "scroll_rows": int((raw["button"] == "Scroll").sum()),
            "usable_points": len(cfg_mod.load_session(path)),  # what segmentation sees (glitch and scroll rows dropped)
            "duration_s": round(float(t.max() - t.min()), 1)}


def session_table(config: dict) -> pd.DataFrame:
    """One row per session file of every user; in_pool = kept by labels_file (what the experiment draws from)."""
    illegal, pool_illegal = labelled_illegal(), cfg_mod.illegal_sessions(config)
    rows = []
    for user in cfg_mod.list_users(config):
        for path in sorted(p for p in (ROOT / config["dataset_dir"] / user).iterdir() if p.is_file()):
            rows.append({"user": user, "session": path.name, **count_session(path),
                         "is_illegal": path.name in illegal, "in_pool": path.name not in pool_illegal})
    return pd.DataFrame(rows)


def used_sessions(config: dict, k: int, points: dict) -> pd.DataFrame:
    """Sessions one experiment reads at k sessions per user, per split: a legitimate user's first k (profile) and the
    sessions after them, at most k (legitimate test); an impostor's first k (impostor test)."""
    rows = []
    for legit_n, impostor_n in config["splits"]:
        legit, impostor, order = draw_mod.draw_users({**config, "n_legitimate": legit_n, "n_impostor": impostor_n},
                                                     config["seed"])
        roles = [(u, "profile", order[u][:k]) for u in legit]
        roles += [(u, "legitimate test", order[u][max(k, len(order[u]) - k):]) for u in legit]
        roles += [(u, "impostor test", order[u][:k]) for u in impostor]
        for user, role, sessions in roles:
            rows += [{"split": f"{impostor_n} x {legit_n}", "n_legitimate": legit_n, "n_impostor": impostor_n,
                      "role": role, "user": user, "session": name, "data_points": points[(user, name)]}
                     for _, name in sessions]
    return pd.DataFrame(rows)


def describe(values: pd.Series) -> str:
    return (f"median {values.median():,.0f}, mean {values.mean():,.0f}, min {values.min():,}, max {values.max():,}, "
            f"total {values.sum():,}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hash", nargs="?", help="use the seed, labels_file and data of runs/<hash>/ (default: "
                                                "config.yaml), e.g. 19399f")
    parser.add_argument("--sessions", type=int, default=1, help="sessions per user for the used-sessions count "
                                                                "(default 1 = experiment 1)")
    args = parser.parse_args()
    config = settings(args.hash)

    sessions = session_table(config)
    pool = sessions[sessions["in_pool"]]
    users = pool.groupby("user").agg(sessions=("data_points", "size"), median=("data_points", "median"),
                                     mean=("data_points", "mean"), min=("data_points", "min"),
                                     max=("data_points", "max"), total=("data_points", "sum"),
                                     median_minutes=("duration_s", lambda s: s.median() / 60)).round(1).reset_index()
    points = dict(zip(zip(sessions["user"], sessions["session"]), sessions["data_points"]))
    used = used_sessions(config, args.sessions, points)

    OUT.mkdir(parents=True, exist_ok=True)
    name = f"used_seed{config['seed']}_k{args.sessions}.csv"
    sessions.to_csv(OUT / "sessions.csv", index=False)
    users.to_csv(OUT / "users.csv", index=False)
    used.to_csv(OUT / name, index=False)

    print(f"labels_file: {config.get('labels_file')}; seed {config['seed']}")
    print(f"All {len(sessions):,} session files: data points per session {describe(sessions['data_points'])}")
    print(f"Pool ({len(pool):,} sessions): data points per session {describe(pool['data_points'])}; "
          f"median {pool['duration_s'].median() / 60:.1f} min")
    per_split = used.groupby("split", sort=False)["data_points"].agg(["size", "sum"])
    print(f"\nUsed at {args.sessions} session(s) per user:")
    for split, row in per_split.iterrows():
        print(f"  {split} (I x L): {row['size']} sessions, {row['sum']:,} data points")
    distinct = used.drop_duplicates(["user", "session"])
    print(f"  all splits: {len(used)} sessions, {used['data_points'].sum():,} data points; "
          f"distinct {len(distinct)} sessions, {distinct['data_points'].sum():,} data points")
    print(f"Output: {OUT}/ (sessions.csv, users.csv, {name})")


if __name__ == "__main__":
    main()
