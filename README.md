# Measuring Behavioral Fingerprints of Users in Mouse Trajectories for Continuous Authentication

Undergraduate thesis repository: the written research and the experiment that tests whether the shape of short mouse
strokes identifies a user (Balabit Mouse Dynamics Challenge data).

## Layout

```
experiment_earl/
├── datasets/balabit/            raw data: users/<user>/<session> (no extension), public_labels.csv
├── notebooks/
│   ├── earl_simulation.ipynb    the whole pipeline: raw sessions -> strokes -> DTW matching -> Experiments 1 and 2
│   ├── HOW_TO_RUN.md            how to run it and what every setting means
│   └── status.sh                progress of a background run
└── server/                      the same notebook set up for the server (simulation.ipynb, HOW_TO_RUN.md, ...)
paper/                           chapters, references, adviser log, defense material, figures, writing tools
chapter3.md, Chapter 3.md, chapter4.md, TIMELINE.md
```

## Pipeline (one notebook)

1. **Raw data:** every session of a user's Balabit folder (`public_labels.csv` can drop sessions marked `is_illegal`).
2. **Strokes:** a session is cut at pauses longer than 0.5 s and at clicks; short strokes are dropped; each stroke is
   resampled to 64 evenly spaced points.
3. **Matching:** a stroke matches a legitimate user's library when its banded DTW distance per point is at most the
   sensitivity; a session passes when at least 20% of its strokes match.
4. **Experiment 1:** 1 session per user, sensitivity 0.01 to 1.00 in 0.01 steps, over four splits (1 x 5, 5 x 1,
   3 x 2, 2 x 3 impostors x legitimate users); the best sensitivity has the highest accuracy over all splits.
5. **Experiment 2:** that sensitivity, 5 to 40 sessions per user in steps of 5; best number of sessions.
6. **Output:** `experiment_earl/runs/<hash>/experiments/`: per-point CSVs, `exp1.png`, `exp2.png` (each point's
   accuracy for legitimate and impostor users, red arrow at the best point) and the confusion matrices
   (`exp1_confusion.csv`, `exp2_confusion.csv`, every iteration added).

## Quick start

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/jupyter lab experiment_earl/notebooks/earl_simulation.ipynb   # .venv kernel, edit Settings, Run All
```

See `experiment_earl/notebooks/HOW_TO_RUN.md` for the settings, background runs and outputs, and
`experiment_earl/server/HOW_TO_RUN.md` for the server.

Older scripts (`experiment_earl/src/`), their docs and old results are on the `chrjym1` branch and in git history.
