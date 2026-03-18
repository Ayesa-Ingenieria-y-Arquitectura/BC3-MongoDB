from src.database.connection import MongoDBConnection
from src.database.repository_arbol import BC3ArbolRepository
from src.config.settings import settings

from typing import Optional, Any


class UpdateService:
    """Servicio que actualiza la estructura de arbol jerarquico"""

    def __init__(
        self,
        mongo_uri: str = None,
        database: str = None
    ):
        self.mongo_uri = mongo_uri or settings.MONGO_URI
        self.database = database or settings.MONGO_DATABASE
        self.connection: Optional[MongoDBConnection] = None

    def actualizar_solo_arbol(
        self,
        arbol: Any,
        archivo_name: str
    ) -> bool:
        try:
            self.connection = MongoDBConnection(self.mongo_uri, self.database)

            if not self.connection.connect():
                return False

            repository = BC3ArbolRepository(self.connection)

            resultado_arbol = repository.save_estructura_json(
                proyecto=archivo_name,
                estructura_json=arbol
            )
            if resultado_arbol.get('error'):
                return False

            return True

        except Exception as e:
            print(f"Error al actualizar arbol: {e}")
            return False

        finally:
            if self.connection:
                self.connection.disconnect()
