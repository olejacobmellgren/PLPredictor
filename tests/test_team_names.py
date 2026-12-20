import pandas as pd
import pytest

from src import config as C
from src.teams import UnknownTeamError, canonical_names, load_mapping, to_canonical


def test_known_and_alias_names_map():
    assert to_canonical(["Man Utd", "Spurs", "Arsenal", "Ipswich Town"], "test") == ["Man United", "Tottenham", "Arsenal", "Ipswich"]


def test_unknown_name_fails_loudly_and_lists_all_unknowns():
    with pytest.raises(UnknownTeamError) as e:
        to_canonical(["Arsenal", "Atlantis FC", "Springfield United"], "unit-test-source")
    msg = str(e.value)
    assert "Atlantis FC" in msg and "Springfield United" in msg and "unit-test-source" in msg


def test_mapping_file_is_consistent():
    df = pd.read_csv(C.TEAM_NAMES_FILE)
    assert not df["alias"].duplicated().any()
    assert set(df["canonical"]) <= set(df["alias"]), "every canonical name must also map to itself"
    assert len(canonical_names()) == 46 and len(load_mapping()) == 83  # 55 + the 28 Transfermarkt spellings added 2026-12-20
