"""Factory Boy factories for Organization test data."""
from __future__ import annotations

import uuid

import factory
from factory import LazyFunction
from slugify import slugify


class OrganizationFactory(factory.Factory):
    """Test Organization instances."""

    class Meta:
        exclude = []

    id = LazyFunction(uuid.uuid4)
    name = factory.Sequence(lambda n: f"Organisation Démo {n}")
    slug = factory.LazyAttribute(lambda o: slugify(o.name)[:120])
    country = "TN"
    is_ids_tenant = False
    is_active = True

    @classmethod
    def build_kwargs(cls, **kwargs) -> dict:
        data = cls.build(**kwargs)
        return {
            "name": data.name,
            "slug": data.slug,
            "country": data.country,
            "is_ids_tenant": data.is_ids_tenant,
            "is_active": data.is_active,
        }
