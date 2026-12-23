"""Business logic for managing service categories and service providers."""

from database.category_repository import CategoryRepository
from database.provider_repository import ProviderRepository
from models.category import ServiceCategory
from models.provider import ServiceProvider


class LookupService:
    """Coordinates validation and CRUD for categories and workshops."""

    def __init__(
        self,
        category_repo: CategoryRepository,
        provider_repo: ProviderRepository,
    ) -> None:
        self.category_repo = category_repo
        self.provider_repo = provider_repo

    # ---- Service Categories ----

    def list_categories(self) -> list[ServiceCategory]:
        return self.category_repo.get_all()

    def get_category(self, category_id: int) -> ServiceCategory:
        return self.category_repo.get_by_id(category_id)

    def add_category(self, name: str, description: str | None = None) -> ServiceCategory:
        category = ServiceCategory(name=name, description=description, is_default=False)
        return self.category_repo.create(category)

    def update_category(
        self,
        category_id: int,
        name: str,
        description: str | None = None,
    ) -> ServiceCategory:
        existing = self.category_repo.get_by_id(category_id)
        existing.name = name
        existing.description = description
        return self.category_repo.update(existing)

    def delete_category(self, category_id: int) -> None:
        self.category_repo.delete(category_id)

    # ---- Service Providers ----

    def list_providers(self) -> list[ServiceProvider]:
        return self.provider_repo.get_all()

    def search_providers(self, query_text: str) -> list[ServiceProvider]:
        return self.provider_repo.search(query_text)

    def get_provider(self, provider_id: int) -> ServiceProvider:
        return self.provider_repo.get_by_id(provider_id)

    def add_provider(
        self,
        name: str,
        phone: str | None = None,
        address: str | None = None,
        notes: str | None = None,
    ) -> ServiceProvider:
        provider = ServiceProvider(name=name, phone=phone, address=address, notes=notes)
        return self.provider_repo.create(provider)

    def update_provider(
        self,
        provider_id: int,
        name: str,
        phone: str | None = None,
        address: str | None = None,
        notes: str | None = None,
    ) -> ServiceProvider:
        existing = self.provider_repo.get_by_id(provider_id)
        existing.name = name
        existing.phone = phone
        existing.address = address
        existing.notes = notes
        return self.provider_repo.update(existing)

    def delete_provider(self, provider_id: int) -> None:
        self.provider_repo.delete(provider_id)
