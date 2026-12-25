from app.database import Database
from app.security import hash_password, verify_password


def test_password_hashing_uses_salt_and_verifies() -> None:
    first = hash_password("sample-passphrase")
    second = hash_password("sample-passphrase")
    assert first != second
    assert verify_password("sample-passphrase", first)
    assert not verify_password("wrong-passphrase", first)


def test_ball_sequence_prediction_settlement_and_replay(tmp_path) -> None:
    database = Database(str(tmp_path / "test.db"))
    database.initialize()
    user = database.create_user(
        "fan@example.com", "Test Fan", hash_password("test-password")
    )

    prediction = database.add_prediction("demo", user["id"], 1, 1, "6-10")
    assert prediction["points"] is None

    delivery = {
        "batter": "Batter One",
        "bowler": "Bowler One",
        "batter_runs": 1,
        "extra_runs": 0,
        "extra_type": None,
        "legal": True,
        "wicket": False,
        "wicket_type": None,
    }
    emitted = [database.create_ball("demo", delivery, max_overs=20) for _ in range(6)]

    assert [item["seq"] for item in emitted] == [1, 2, 3, 4, 5, 6]
    assert emitted[-1]["scoreboard"]["runs"] == 6
    assert emitted[-1]["scoreboard"]["overs"] == "1.0"
    assert database.list_balls("demo", since=3)[0]["seq"] == 4
    assert len(database.list_balls("demo", since=3)) == 3
    assert database.leaderboard("demo")[0]["points"] == 10


def test_prediction_locks_when_over_starts(tmp_path) -> None:
    database = Database(str(tmp_path / "test-lock.db"))
    database.initialize()
    user = database.create_user(
        "fan2@example.com", "Second Fan", hash_password("test-password")
    )
    database.create_ball(
        "demo",
        {
            "batter": "Batter One", "bowler": "Bowler One",
            "batter_runs": 0, "extra_runs": 1, "extra_type": "wide",
            "legal": False, "wicket": False, "wicket_type": None,
        },
        max_overs=20,
    )
    try:
        database.add_prediction("demo", user["id"], 1, 1, "0-5")
    except ValueError as error:
        assert "locked" in str(error)
    else:
        raise AssertionError("A prediction must lock as soon as the over starts")
