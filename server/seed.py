#!/usr/bin/env python3
from datetime import date

from app import app
from models import Exercise, Workout, WorkoutExercise, db

with app.app_context():
    # Clear existing data (join table first, because of the foreign keys)
    WorkoutExercise.query.delete()
    Workout.query.delete()
    Exercise.query.delete()

    squat = Exercise(name="Back Squat", category="strength", equipment_needed=True)
    pushup = Exercise(name="Push-Up", category="strength", equipment_needed=False)
    run = Exercise(name="Treadmill Run", category="cardio", equipment_needed=True)
    plank = Exercise(name="Plank", category="balance", equipment_needed=False)
    stretch = Exercise(name="Hamstring Stretch", category="flexibility", equipment_needed=False)

    leg_day = Workout(date=date(2026, 11, 30), duration_minutes=60, notes="Leg day, heavy squats.")
    cardio_day = Workout(date=date(2026, 12, 2), duration_minutes=40, notes="Easy cardio and core.")
    recovery = Workout(date=date(2026, 12, 4), duration_minutes=25, notes="Recovery session.")

    links = [
        WorkoutExercise(workout=leg_day, exercise=squat, sets=5, reps=5),
        WorkoutExercise(workout=leg_day, exercise=pushup, sets=3, reps=15),
        WorkoutExercise(workout=leg_day, exercise=stretch, duration_seconds=120),
        WorkoutExercise(workout=cardio_day, exercise=run, duration_seconds=1800),
        WorkoutExercise(workout=cardio_day, exercise=plank, sets=3, duration_seconds=60),
        WorkoutExercise(workout=recovery, exercise=stretch, duration_seconds=300),
        WorkoutExercise(workout=recovery, exercise=plank, sets=2, duration_seconds=45),
    ]

    db.session.add_all([squat, pushup, run, plank, stretch, leg_day, cardio_day, recovery, *links])
    db.session.commit()

    print(f"Seeded {Exercise.query.count()} exercises, {Workout.query.count()} workouts, "
          f"{WorkoutExercise.query.count()} workout exercises.")
