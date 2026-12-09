from datetime import date

from marshmallow import (
    Schema,
    ValidationError,
    fields,
    validate,
    validates,
    validates_schema,
)

from models import CATEGORIES


class ExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    category = fields.Str(required=True, validate=validate.OneOf(CATEGORIES))
    equipment_needed = fields.Bool(load_default=False)
    # Each workout this exercise appears in, with its sets/reps/duration
    workout_exercises = fields.List(
        fields.Nested(lambda: WorkoutExerciseSchema(exclude=("exercise",))),
        dump_only=True,
    )


class WorkoutSchema(Schema):
    id = fields.Int(dump_only=True)
    date = fields.Date(required=True)
    duration_minutes = fields.Int(
        required=True, strict=True, validate=validate.Range(min=1, max=600)
    )
    notes = fields.Str(allow_none=True, validate=validate.Length(max=1000))
    # Each exercise in this workout, with its sets/reps/duration
    workout_exercises = fields.List(
        fields.Nested(lambda: WorkoutExerciseSchema(exclude=("workout",))),
        dump_only=True,
    )

    @validates("date")
    def validate_date(self, value):
        if value > date.today():
            raise ValidationError("Workout date cannot be in the future.")


class WorkoutExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    workout_id = fields.Int(dump_only=True)
    exercise_id = fields.Int(dump_only=True)
    reps = fields.Int(strict=True, allow_none=True, validate=validate.Range(min=0))
    sets = fields.Int(strict=True, allow_none=True, validate=validate.Range(min=0))
    duration_seconds = fields.Int(
        strict=True, allow_none=True, validate=validate.Range(min=0)
    )
    # Summaries of the related records (not full objects, to avoid loops)
    workout = fields.Nested(
        lambda: WorkoutSchema(only=("id", "date", "duration_minutes")), dump_only=True
    )
    exercise = fields.Nested(
        lambda: ExerciseSchema(only=("id", "name", "category")), dump_only=True
    )

    @validates_schema
    def validate_amount(self, data, **kwargs):
        """Require either reps and sets together, or a duration."""
        has_reps_sets = data.get("reps") is not None and data.get("sets") is not None
        has_duration = data.get("duration_seconds") is not None
        if not (has_reps_sets or has_duration):
            raise ValidationError(
                "Provide both reps and sets, or duration_seconds."
            )


# Schema instances used by the routes
exercise_schema = ExerciseSchema()
exercises_schema = ExerciseSchema(many=True, exclude=("workout_exercises",))
workout_schema = WorkoutSchema()
workouts_schema = WorkoutSchema(many=True, exclude=("workout_exercises",))
workout_exercise_schema = WorkoutExerciseSchema()
