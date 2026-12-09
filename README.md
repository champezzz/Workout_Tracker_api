# Workout Tracker API

## Description

A Flask REST API for personal trainers to track workouts and the exercises in them. Each workout can include several exercises, each with its own reps, sets or duration. Exercises are reusable, so the same exercise can be added to many workouts.

Built with Flask, Flask-SQLAlchemy, Flask-Migrate and Marshmallow.

### Data model

| Model | Fields |
|---|---|
| **Exercise** | `id`, `name`, `category`, `equipment_needed` |
| **Workout** | `id`, `date`, `duration_minutes`, `notes` |
| **WorkoutExercise** (join table) | `id`, `workout_id`, `exercise_id`, `reps`, `sets`, `duration_seconds` |

A Workout has many Exercises through WorkoutExercises, and an Exercise has many Workouts through WorkoutExercises. Deleting a workout or an exercise also deletes its WorkoutExercise rows.

### Validations

**Table constraints** (enforced by the database):
- Exercise `name` is required and unique.
- Exercise `category` must be one of `strength`, `cardio`, `flexibility`, `balance`, `mobility`.
- Workout `duration_minutes` must be greater than 0.
- An exercise can appear only once per workout (unique `workout_id` + `exercise_id`).
- `reps`, `sets` and `duration_seconds` cannot be negative.

**Model validations** (SQLAlchemy `@validates`):
- Exercise name cannot be blank.
- Exercise category must be an allowed value.
- Workout duration must be a positive whole number.
- Workout date cannot be in the future.
- Reps, sets and duration must be non-negative whole numbers.

**Schema validations** (Marshmallow):
- Exercise name must be 2–100 characters, and category must be an allowed value.
- Workout duration must be between 1 and 600 minutes, and the date cannot be in the future.
- Workout notes are limited to 1000 characters.
- Adding an exercise to a workout requires either both `reps` and `sets`, or `duration_seconds`.

## Installation

Requires Python 3.8.13+ and Pipenv.

```bash
git clone <your-repo-url>
cd <your-repo-folder>
pipenv install
pipenv shell
```

Set up the database and load the example data:

```bash
cd server
export FLASK_APP=app.py      # Windows PowerShell: $env:FLASK_APP="app.py"
flask db upgrade head
python seed.py
```

Run `python seed.py` again at any time to reset the data.

## Running the app

From the `server/` folder:

```bash
flask run --port 5555
```

or

```bash
python app.py
```

The API runs at `http://localhost:5555`.

## Running the tests

From the `server/` folder:

```bash
pytest
```

The tests use an in-memory database, so they don't change `app.db`.

## Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/workouts` | List all workouts. |
| GET | `/workouts/<id>` | Show one workout with its exercises, including reps, sets and duration for each. |
| POST | `/workouts` | Create a workout. Body: `date` (YYYY-MM-DD), `duration_minutes`, optional `notes`. |
| DELETE | `/workouts/<id>` | Delete a workout and its WorkoutExercises. |
| GET | `/exercises` | List all exercises. |
| GET | `/exercises/<id>` | Show one exercise with the workouts it appears in. |
| POST | `/exercises` | Create an exercise. Body: `name`, `category`, optional `equipment_needed`. |
| DELETE | `/exercises/<id>` | Delete an exercise and its WorkoutExercises. |
| POST | `/workouts/<workout_id>/exercises/<exercise_id>/workout_exercises` | Add an exercise to a workout. Body: `reps` and `sets`, or `duration_seconds`. |

### Example requests

```bash
curl -X POST http://localhost:5555/workouts \
  -H "Content-Type: application/json" \
  -d '{"date": "2026-12-05", "duration_minutes": 45, "notes": "Upper body"}'

curl -X POST http://localhost:5555/workouts/1/exercises/2/workout_exercises \
  -H "Content-Type: application/json" \
  -d '{"sets": 3, "reps": 12}'
```

### Responses

- `200 OK` for successful reads
- `201 Created` for successful creates
- `204 No Content` for successful deletes
- `400 Bad Request` with an `error` or `errors` message when validation fails
- `404 Not Found` when a workout or exercise doesn't exist
