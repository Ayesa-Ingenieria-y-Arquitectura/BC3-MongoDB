from src.database.connection import MongoDBConnection
from src.models.descomposicion import Descomposicion
from src.models.texto import Texto, TextoPliego
from src.models.medicion import Medicion
from src.models.concepto import Concepto
from src.config.settings import settings

from typing import Dict, Any, List, Optional
from pymongo.errors import BulkWriteError
from datetime import datetime
from decimal import Decimal

import logging

logger = logging.getLogger(__name__)


class BC3Repository:
    """Repositorio para poder gestionar las querys"""

    def __init__(
        self,
        connection: MongoDBConnection
    ):
        self.connection = connection
        self.stats = {
            'conceptos_insertados': 0,
            'descomposiciones_insertadas': 0,
            'mediciones_insertadas': 0,
            'textos_insertados': 0,
            'errores': []
        }



    def _convert_decimals(self, obj: Any) -> Any:
        """Convierte recursivamente todos los Decimal a float"""
        if isinstance(obj, Decimal):
            return float(obj)
        elif isinstance(obj, dict):
            return {k: self._convert_decimals(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_decimals(item) for item in obj]
        return obj
