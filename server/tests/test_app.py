import os
import sys
from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

# Use an in-memory database so tests never touch app.db
os.environ["DATABASE_URI"] = "sqlite:///:memory:"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402
from models import Exercise, Workout, WorkoutExercise, db  # noqa: E402


@pytest.fixture
def client():
    with app.app_context():
        db.create_all()
        squat = Exercise(name="Squat", category="strength", equipment_needed=True)
        workout = Workout(date=date(2026, 12, 1), duration_minutes=45, notes="Legs")
        db.session.add_all([
            squat, workout,
            WorkoutExercise(workout=workout, exercise=squat, sets=3, reps=10),
        ])
        db.session.commit()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


# ---------- Endpoints ----------

def test_get_workouts(client):
    res = client.get("/workouts")
    assert res.status_code == 200
    assert res.get_json()[0]["duration_minutes"] == 45


def test_get_workout_includes_exercise_details(client):
    data = client.get("/workouts/1").get_json()
    entry = data["workout_exercises"][0]
    assert entry["exercise"]["name"] == "Squat"
    assert entry["sets"] == 3 and entry["reps"] == 10


def test_get_missing_workout_returns_404(client):
    assert client.get("/workouts/999").status_code == 404


def test_create_workout(client):
    res = client.post("/workouts", json={"date": "2026-12-05", "duration_minutes": 30})
    assert res.status_code == 201
    assert res.get_json()["id"] == 2


def test_delete_workout_removes_workout_exercises(client):
    assert client.delete("/workouts/1").status_code == 204
    with app.app_context():
        assert WorkoutExercise.query.count() == 0


def test_get_exercise_includes_workouts(client):
    data = client.get("/exercises/1").get_json()
    assert data["workout_exercises"][0]["workout"]["id"] == 1


def test_create_and_delete_exercise(client):
    res = client.post("/exercises", json={"name": "Rowing", "category": "cardio", "equipment_needed": True})
    assert res.status_code == 201
    assert client.get("/exercises").get_json()[-1]["name"] == "Rowing"
    assert client.delete(f"/exercises/{res.get_json()['id']}").status_code == 204


def test_add_exercise_to_workout(client):
    client.post("/exercises", json={"name": "Plank", "category": "balance"})
    res = client.post("/workouts/1/exercises/2/workout_exercises", json={"duration_seconds": 60})
    assert res.status_code == 201
    assert res.get_json()["exercise"]["name"] == "Plank"


# ---------- Schema validations ----------

def test_schema_rejects_unknown_category(client):
    res = client.post("/exercises", json={"name": "Yoga", "category": "fun"})
    assert res.status_code == 400 and "category" in res.get_json()["errors"]


def test_schema_rejects_non_positive_duration(client):
    res = client.post("/workouts", json={"date": "2026-12-05", "duration_minutes": 0})
    assert res.status_code == 400


def test_schema_requires_reps_and_sets_or_duration(client):
    res = client.post("/workouts/1/exercises/1/workout_exercises", json={"reps": 10})
    assert res.status_code == 400


# ---------- Model validations ----------

def test_model_rejects_blank_name(client):
    with pytest.raises(ValueError):
        Exercise(name="   ", category="cardio")


def test_model_rejects_future_date(client):
    with pytest.raises(ValueError):
        Workout(date=date(2999, 1, 1), duration_minutes=30)


def test_model_rejects_negative_reps(client):
    with pytest.raises(ValueError):
        WorkoutExercise(reps=-1)


# ---------- Table constraints ----------

def test_unique_exercise_name(client):
    res = client.post("/exercises", json={"name": "Squat", "category": "strength"})
    assert res.status_code == 400


def test_exercise_only_once_per_workout(client):
    res = client.post("/workouts/1/exercises/1/workout_exercises", json={"sets": 1, "reps": 1})
    assert res.status_code == 400


def test_check_constraint_blocks_bad_duration_in_database(client):
    # Bypass the model and schema to prove the database itself refuses it
    with app.app_context():
        with pytest.raises(IntegrityError):
            db.session.execute(text(
                "INSERT INTO workouts (date, duration_minutes) VALUES ('2026-12-01', -5)"
            ))
            db.session.commit()
        db.session.rollback()



# ---------- Filtering exercises ----------

def test_filter_exercises_by_category(client):
    client.post("/exercises", json={"name": "Rowing", "category": "cardio"})
    names = [e["name"] for e in client.get("/exercises?category=cardio").get_json()]
    assert names == ["Rowing"]


def test_filter_with_no_matches_returns_empty_list(client):
    assert client.get("/exercises?category=balance").get_json() == []