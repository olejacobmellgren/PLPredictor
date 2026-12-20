import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import predict as P


def _squad():
    rows = [dict(team="Arsenal", web_name=n, second_name=n, status=s, chance_of_playing_next_round=c, starts=st, minutes=m, total_points=tp, etype=e)
            for n, s, c, st, m, tp, e in [("Star", "i", 0, 15, 1300, 150, 4), ("Bench", "i", 0, 2, 100, 5, 3), ("Keeper", "d", 50, 15, 1350, 90, 1),
                                          ("Fit", "a", np.nan, 15, 1300, 140, 3), ("Gone", "u", 0, 0, 0, 0, 3), ("Mid", "i", 25, 14, 1200, 120, 3), ("Def", "a", np.nan, 15, 1300, 60, 2)]]
    return pd.DataFrame(rows)


def test_key_absence_rules():
    out = P.key_absences(_squad(), "Arsenal", {"age_hours": 0.0})
    assert "Star (injured, 0%)" in out and "Keeper (doubtful, 50%)" in out and "Mid (injured, 25%)" in out
    assert "Bench" not in out and "Gone" not in out          # fringe injured player and a departed player ('u') are not key absences
    assert "stale" not in out


def test_old_team_news_is_flagged():
    assert "stale" in P.key_absences(_squad(), "Arsenal", {"age_hours": 100.0})
    assert "stale" in P.key_absences(_squad(), "Arsenal", {"age_hours": None})


def test_manual_lineup_never_guesses_unmatched_players(tmp_path):
    f = tmp_path / "xi.csv"
    f.write_text("team,player\nArsenal,Star\nArsenal,Fït\nArsenal,Totally Unknown Person\n")
    got, unmatched = P.read_manual_lineups(str(f), _squad())
    assert got["Arsenal"] == ["Star", "Fit"]                  # accent-insensitive match
    assert unmatched == ["Arsenal: Totally Unknown Person"]


def test_unknown_team_in_lineup_file_fails_loudly(tmp_path):
    f = tmp_path / "xi.csv"; f.write_text("team,player\nAtlantis FC,Someone\n")
    with pytest.raises(Exception):
        P.read_manual_lineups(str(f), _squad())


@pytest.mark.skipif(not (C.MODELS_DIR / "main_model.joblib").exists(), reason="run src.train first")
def test_model_probabilities_sum_to_one_for_scheduled_fixtures():
    model, _ = P.load_model()
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    up = f[~f.finished].head(30)
    p = model.predict_proba(up)
    assert np.allclose(p.sum(1), 1) and (p > 0).all()
    assert P.reasons(model, up.iloc[0])          # reasons come from real feature values
