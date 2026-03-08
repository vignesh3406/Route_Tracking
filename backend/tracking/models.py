"""
Django models — domain data lives in MongoDB (via pymongo),
so this file only contains a placeholder model for Django's
built-in admin/auth to work with the default SQLite database.
"""

from django.db import models

# No Django ORM models needed — all domain data (buses, routes)
# is stored in MongoDB and accessed through tracking.db helpers.
