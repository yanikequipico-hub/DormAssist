"""Helpers used only while running the automated tests."""
from django.contrib.auth.hashers import BCryptSHA256PasswordHasher


class FastBCryptHasher(BCryptSHA256PasswordHasher):
    rounds = 4
