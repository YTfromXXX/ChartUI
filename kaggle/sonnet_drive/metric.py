"""Kaggle custom metrics for the Sonnet Drive contest (a draft: check against Kaggle's current metric docs).

Kaggle's notebook metrics take ``score(solution, submission, row_id_column_name)`` and return a float.
Scoring has no internet and a 30-minute limit, so these use nothing but pandas and numpy.
The solution file's Usage column (Public / Private) is Kaggle's; whether it is passed in or already
split is to be confirmed, so both cases are handled (a Usage column is dropped if present).

  rmse_score    Track B: RMSE of target_sonnet_score (lower is better)
  quiz_score    Track A: share of the possible octane gain reached (higher is better), id order
"""

import numpy as np
import pandas as pd


class ParticipantVisibleError(Exception):
    """Kaggle shows this message to the participant. (Kaggle provides the class in its metric environment.)"""


def _prep(solution: pd.DataFrame, submission: pd.DataFrame, row_id_column_name: str) -> pd.DataFrame:
    solution = solution.drop(columns=[c for c in ("Usage",) if c in solution.columns])
    if row_id_column_name not in submission.columns:
        raise ParticipantVisibleError(f"missing column {row_id_column_name}")
    if submission[row_id_column_name].duplicated().any():
        raise ParticipantVisibleError(f"duplicate {row_id_column_name} in submission")
    merged = solution.merge(submission, on=row_id_column_name, how="left", suffixes=("_true", "_pred"))
    if len(merged) != len(solution):
        raise ParticipantVisibleError("submission rows do not match the test rows")
    return merged


def rmse_score(solution: pd.DataFrame, submission: pd.DataFrame, row_id_column_name: str) -> float:
    m = _prep(solution, submission, row_id_column_name)
    if "target_sonnet_score_pred" not in m or m["target_sonnet_score_pred"].isna().any():
        raise ParticipantVisibleError("target_sonnet_score is missing for some rows")
    pred = pd.to_numeric(m["target_sonnet_score_pred"], errors="coerce")
    if pred.isna().any() or not np.isfinite(pred).all() or ((pred < 0) | (pred > 1)).any():
        raise ParticipantVisibleError("target_sonnet_score must be numbers in [0, 1]")
    return float(np.sqrt(np.mean((pred - m["target_sonnet_score_true"]) ** 2)))


GAIN_X10 = {1: 20, 2: 30, 3: 45}      # tenths of an octane point by difficulty (ppc_sdk/quiz.py)
STREAK_STEPS = 5


def quiz_score(solution: pd.DataFrame, submission: pd.DataFrame, row_id_column_name: str) -> float:
    s = solution.drop(columns=[c for c in ("Usage",) if c in solution.columns]).sort_values(row_id_column_name)
    if submission[row_id_column_name].duplicated().any():
        raise ParticipantVisibleError(f"duplicate {row_id_column_name} in submission")
    given = dict(zip(submission[row_id_column_name], submission["answer"]))
    if set(given) - set(s[row_id_column_name]):
        raise ParticipantVisibleError("submission has ids that are not in the contest")
    streak = gain = top = 0
    for i, r in enumerate(s.itertuples(index=False)):
        d = int(r.difficulty)
        top += GAIN_X10[d] * (10 + min(i, STREAK_STEPS))
        g = given.get(getattr(r, row_id_column_name))
        ok = False
        try:
            if r.kind == "mcq":
                f = float(g)
                ok = f == int(f) and int(f) == int(float(r.answer))
            else:
                ok = abs(float(g) - float(r.answer)) <= float(r.tol) + 1e-9
        except (TypeError, ValueError):
            ok = False
        if ok:
            streak += 1
            gain += GAIN_X10[d] * (10 + min(streak - 1, STREAK_STEPS))
        else:
            streak = 0
    return round(gain / top, 4)
