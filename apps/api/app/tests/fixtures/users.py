"""
Factory Boy factories for User and UserSession test data.
Usage in integration tests:
    user = await UserFactory.create(session=session, role="IDS_SALES")
"""
from __future__ import annotations

import uuid

import factory
from factory import LazyFunction


class UserFactory(factory.Factory):
    """
    Provides test User instances.
    In integration tests, persist via the repository directly:
        repo = UserRepository(session)
        user = await repo.create(**UserFactory.build_kwargs())
    """

    class Meta:
        exclude = ["_password"]

    id = LazyFunction(uuid.uuid4)
    organization_id = LazyFunction(uuid.uuid4)
    email = factory.Sequence(lambda n: f"user{n}@test.ids.tn")
    first_name = factory.Faker("first_name", locale="fr_FR")
    last_name = factory.Faker("last_name", locale="fr_FR")
    role = "CUSTOMER_BUYER"
    phone = None
    job_title = None
    site_id = None
    is_active = True
    is_email_verified = True
    mfa_enabled = False
    preferred_language = "fr"

    # Internal helper — not a model field
    _password = "TestPassword1!"

    @classmethod
    def build_kwargs(cls, **kwargs) -> dict:
        """Return kwargs suitable for passing to UserRepository.create()."""
        from app.core.security import hash_password

        data = cls.build(**kwargs)
        return {
            "organization_id": data.organization_id,
            "email": data.email,
            "hashed_password": hash_password(cls._password),
            "first_name": data.first_name,
            "last_name": data.last_name,
            "role": data.role,
            "is_active": data.is_active,
            "is_email_verified": data.is_email_verified,
            "preferred_language": data.preferred_language,
        }
