from src.database.connection import MongoDBConnection
from src.database.repository_arbol import BC3ArbolRepository
from src.parsers.arbol_constructor import ArbolConstructor
from src.parsers.bc3_parser import BC3Parser
from src.config.settings import settings

from typing import Optional
from pathlib import Path


class UploadService:
    """Reader BC3 que únicamente guarda la estructura de árbol jerárquico"""

    def __init__(
        self,
        mongo_uri: str = None,
        database: str = None
    ):
        self.mongo_uri = mongo_uri or settings.MONGO_URI
        self.database = database or settings.MONGO_DATABASE
        self.connection: Optional[MongoDBConnection] = None

    def importar_solo_arbol(
        self,
        filepath: str,
        archivo_name: str
    ) -> bool:
        try:
            # Verificar archivo
            if not Path(filepath).exists():
                return False

            self.arbol_constructor = ArbolConstructor()
            self.parser = BC3Parser()

            # Verificar si ya existe el árbol
            with MongoDBConnection(self.mongo_uri, self.database) as conn:
                repo_temp = BC3ArbolRepository(conn)
                existente = repo_temp.verificar_estructura_existente(
                    archivo_name)

                if existente.get('existe'):
                    return False

            # Paso 1: Parsear archivo BC3
            datos = self.parser.parse_file(filepath)

            if not datos:
                return False

            arbol = self.arbol_constructor.construir_arbol(
                datos['conceptos'],
                datos['descomposiciones'],
                datos['mediciones']
            )

            # Paso 2: Conectar a MongoDB
            self.connection = MongoDBConnection(self.mongo_uri, self.database)

            if not self.connection.connect():
                return False

            repository = BC3ArbolRepository(self.connection)
            arbol.proyecto = archivo_name

            # Paso 3: Guardar solo el árbol
            resultado_arbol = repository.save_solo_estructura_arbol(arbol)
            if resultado_arbol.get('error'):
                return False

            return True

        except Exception as e:
            print(f"Error al importar árbol: {e}")
            return False

        # Cerramos conexión
        finally:
            if self.connection:
                self.connection.disconnect()
