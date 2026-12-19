"""UserService - Gebruikersbeheer operaties."""

import logging

from saldoboek.core.database import DatabaseManager

logger = logging.getLogger(__name__)


class UserService:
    """Service-laag voor gebruiker-operaties (selecteren, aanmaken, verwijderen).

    De GUI hoortNOOIT direct tegen de database aan te lopen; alle
    gebruiker-acties gaan via deze service.
    """

    def __init__(self, db_manager: DatabaseManager):
        self._db = db_manager

    def get_all_users(self) -> list:
        """Geef alle gebruikers terug als lijst van (id, naam) tuples."""
        return self._db.get_all_users()

    def create_user(self, naam: str) -> None:
        """Maak een nieuwe gebruiker aan (met standaardcategorieën)."""
        self._db.create_user(naam)
        logger.info("Gebruiker aangemaakt: %s", naam)

    def delete_user(self, naam: str) -> None:
        """Verwijder een gebruiker op naam."""
        self._db.delete_user(naam)
        logger.info("Gebruiker verwijderd: %s", naam)