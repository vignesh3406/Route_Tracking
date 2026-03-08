from django.apps import AppConfig


class TrackingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "tracking"

    def ready(self):
        # Ensure geospatial indexes exist when the app starts
        from tracking.db import ensure_indexes
        try:
            ensure_indexes()
        except Exception:
            # Don't crash startup if Mongo isn't available yet (e.g. during collectstatic)
            pass
