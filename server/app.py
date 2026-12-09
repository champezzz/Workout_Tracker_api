import os

from flask import Flask, make_response, request
from flask_migrate import Migrate
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from models import Exercise, Workout, WorkoutExercise, db
from schemas import (
    exercise_schema,
    exercises_schema,
    workout_exercise_schema,
    workout_schema,
    workouts_schema,
)

app = Flask(__name__)
# DATABASE_URI can be overridden (the tests use an in-memory database)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URI", "sqlite:///app.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.json.sort_keys = False

migrate = Migrate(app, db)
db.init_app(app)


def error(message, status):
    return make_response({"error": message}, status)


def save(record):
    """Add and commit a record, turning database errors into a clear message."""
    try:
        db.session.add(record)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("Record violates a database constraint (duplicate or invalid value).", 400)
    return None


@app.errorhandler(ValidationError)
def handle_schema_error(err):
    return make_response({"errors": err.messages}, 400)


@app.errorhandler(ValueError)
def handle_model_error(err):
    db.session.rollback()
    return error(str(err), 400)


@app.errorhandler(404)
def handle_not_found(err):
    return error("Resource not found.", 404)

# ---------- Index ----------

@app.get("/")
def index():
    """Welcome message with a list of the available endpoints."""
    return make_response({
        "message": "Welcome to the Workout Tracker API",
        "endpoints": sorted(
            f"{','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))} {rule.rule}"
            for rule in app.url_map.iter_rules()
            if rule.endpoint != "static"
        ),
    }, 200)


# ---------- Workouts ----------

@app.get("/workouts")
def get_workouts():
    return make_response(workouts_schema.dump(Workout.query.all()), 200)


@app.get("/workouts/<int:id>")
def get_workout(id):
    workout = db.get_or_404(Workout, id)
    return make_response(workout_schema.dump(workout), 200)


@app.post("/workouts")
def create_workout():
    data = workout_schema.load(request.get_json() or {})
    workout = Workout(**data)
    return save(workout) or make_response(workout_schema.dump(workout), 201)


@app.delete("/workouts/<int:id>")
def delete_workout(id):
    workout = db.get_or_404(Workout, id)
    db.session.delete(workout)  # cascade removes its WorkoutExercises
    db.session.commit()
    return make_response("", 204)


# ---------- Exercises ----------

@app.get("/exercises")
def get_exercises():
    # Optional filter, e.g. /exercises?category=cardio
    category = request.args.get("category")
    query = Exercise.query
    if category:
        query = query.filter_by(category=category.strip().lower())
    return make_response(exercises_schema.dump(query.all()), 200)

@app.get("/exercises/<int:id>")
def get_exercise(id):
    exercise = db.get_or_404(Exercise, id)
    return make_response(exercise_schema.dump(exercise), 200)


@app.post("/exercises")
def create_exercise():
    data = exercise_schema.load(request.get_json() or {})
    exercise = Exercise(**data)
    return save(exercise) or make_response(exercise_schema.dump(exercise), 201)


@app.delete("/exercises/<int:id>")
def delete_exercise(id):
    exercise = db.get_or_404(Exercise, id)
    db.session.delete(exercise)  # cascade removes its WorkoutExercises
    db.session.commit()
    return make_response("", 204)


# ---------- Adding an exercise to a workout ----------

@app.post("/workouts/<int:workout_id>/exercises/<int:exercise_id>/workout_exercises")
def add_exercise_to_workout(workout_id, exercise_id):
    workout = db.get_or_404(Workout, workout_id)
    exercise = db.get_or_404(Exercise, exercise_id)
    data = workout_exercise_schema.load(request.get_json() or {})
    workout_exercise = WorkoutExercise(workout=workout, exercise=exercise, **data)
    return save(workout_exercise) or make_response(
        workout_exercise_schema.dump(workout_exercise), 201
    )


if __name__ == "__main__":
    app.run(port=5555, debug=True)
