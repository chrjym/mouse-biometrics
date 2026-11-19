# 20_count_datapoints.py — how many data points a session has

User request 2026-11-19 (the adviser asked how many data points one session has). The script counts the recorded mouse
events of every Balabit session, sums them per user, and counts the data points of the sessions one experiment
actually reads at *k* sessions per user, over every split. It reads only the raw files; it runs no matching.

## What a data point is

One **data point** is one row of a raw Balabit session file: `record timestamp, client timestamp, button, state, x, y`
(one mouse event: a move, a drag, a press, a release or a scroll). Two kinds of rows never reach the matching, so
they are counted separately:

- **glitch rows**: x or y = 65535, a logging error, not a position;
- **scroll rows**: `button = Scroll`, which carry no path.

`usable_points` = the rows left after dropping both (and rows with no time or position), exactly what
`00_config.load_session` hands to the segmentation (script 03 / the notebook).

## Steps

1. **Settings.** `config.yaml`, or with a hash argument (e.g. `19399f`) that run's `config.yaml` snapshot: its `seed`,
   `labels_file` and `dataset_dir`. The splits are `config.yaml`'s `splits` (1 x 5, 5 x 1, 3 x 2, 2 x 3 as I x L).
2. **Every session.** Each file of every user folder is read once:
   $$\text{data points} = \text{rows}, \qquad \text{duration} = \max(t_{\text{client}}) - \min(t_{\text{client}})$$
   `is_illegal` says whether `public_labels.csv` marks the session as recorded by someone else; `in_pool` says whether
   the experiment draws from it (`false` only when `labels_file` drops illegal sessions).
3. **Per user.** Over the pool: number of sessions, median, mean, min, max and total data points, median minutes.
4. **Sessions used at k sessions per user** (`--sessions`, default 1 = experiment 1). For each split the notebook's
   own draw (`08.draw_users`, from `seed`) fixes the users and each user's shuffled session order, then:
   - a legitimate user's **profile** = their first *k* sessions,
   - a legitimate user's **test** = the sessions after the profile, the last *k* at most (`order[max(k, n - k):]`),
   - an impostor's **test** = their first *k* sessions.

   The same session can appear in several splits (the splits share users), so the summary gives both the total over
   all splits and the **distinct** sessions.

The median is reported first because a few very long sessions (up to 83,091 rows) pull the mean up. user7, user9 and
user20 log an event every ~16 ms, the others every ~110 ms, so their sessions have more points for the same movement.

## Outputs (`runs/datapoints/`, rewritten on every call)

| File | One row per | Columns |
|---|---|---|
| `sessions.csv` | session file (all 1,676) | `user`, `session`, `data_points`, `glitch_rows`, `scroll_rows`, `usable_points`, `duration_s`, `is_illegal`, `in_pool` |
| `users.csv` | user (pool only) | `sessions`, `median`, `mean`, `min`, `max`, `total` data points, `median_minutes` |
| `used_seed<seed>_k<k>.csv` | session read by one split | `split` (I x L), `n_legitimate`, `n_impostor`, `role` (profile / legitimate test / impostor test), `user`, `session`, `data_points` |

```bash
.venv/bin/python experiment_earl/src/20_count_datapoints.py                       # config.yaml's settings
.venv/bin/python experiment_earl/src/20_count_datapoints.py 19399f                # the manuscript run (seed 945, labels file)
.venv/bin/python experiment_earl/src/20_count_datapoints.py 19399f --sessions 5   # experiment 2's best (5 sessions)
```

About 20 s (every session file is read once).

## Result (checked 2026-11-19 on `19399f`: seed 945, `labels_file: public_labels.csv`)

- All 1,676 session files: median 1,182 data points (mean 2,751, min 114, max 83,091), 4,609,929 in total.
- Pool without `is_illegal` (1,271 sessions): median **1,239** (mean 3,285, min 114, max 83,091), 4,175,464 in total;
  median 5.5 minutes per session. Only 262 rows of the whole dataset are glitches.
- Experiment 1 (1 session per user): 33 sessions read over the four splits (11 profile, 11 legitimate test,
  11 impostor test) = **67,302** data points (1 x 5: 22,164; 5 x 1: 12,912; 3 x 2: 13,795; 2 x 3: 18,431); 13 distinct
  sessions = 29,628.
- 5 sessions per user (experiment 2's best): 165 sessions = 318,997 data points; 65 distinct = 129,191.

Checks: the users of every split equal those in `runs/19399f/<L>_<I>_0.05_1/results/accuracy.csv`; at 5 sessions the
script picks 55 legitimate and 55 impostor test sessions, the same as `exp2_points.csv` (TN + FP = 55, TP + FN = 55).

## References

No external method: counting rows. The data is the Balabit Mouse Dynamics Challenge data set (see
[REFERENCES.md](REFERENCES.md)).
