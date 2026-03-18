from src.models.arbol_conceptos import ArbolConceptos
from src.database.connection import MongoDBConnection
from src.database.repository import BC3Repository

from typing import Dict, Any, Optional, List
from datetime import datetime

import logging

logger = logging.getLogger(__name__)


class BC3ArbolRepository(BC3Repository):
    """Extensión del repositorio para manejar árboles de conceptos"""

    def __init__(
        self,
        connection: MongoDBConnection
    ):
        super().__init__(connection)
        self.ARBOL_COLLECTION = "arbol_conceptos"



    def _save_estructura_arbol(
        self,
        arbol: ArbolConceptos
    ) -> Dict[str, Any]:
        """Guarda la estructura completa del árbol"""
        try:
            collection = self.connection.get_collection(self.ARBOL_COLLECTION)
            if collection is None:
                return {
                    'success': False,
                    'error': 'No se pudo acceder a la colección'
                }

            # Preparar documento del árbol completo
            documento_arbol = {
                '_id': arbol.proyecto,
                'fecha_creacion': datetime.now().date().isoformat(),
                'estructura_json': arbol.obtener_estructura_json(),
            }

            # Convertir decimales
            documento_arbol = self._convert_decimals(documento_arbol)

            # Guardar
            result = collection.update_one(
                {'_id': arbol.proyecto},
                {'$set': documento_arbol},
                upsert=True
            )

            return {
                'success': True,
                'upserted': result.upserted_id is not None,
                'modified': result.modified_count > 0
            }

        except Exception as e:
            logger.error(f"Error guardando estructura del árbol: {e}")
            return {'success': False, 'error': str(e)}

    def save_estructura_json(
        self,
        proyecto: str,
        estructura_json: Any
    ) -> Dict[str, Any]:
        """
        Guarda la estructura completa del arbol a partir de un JSON anidado
        """
        if not self.connection._is_connected():
            logger.error("No hay conexión a la base de datos")
            return {'error': 'No hay conexión'}

        try:
            collection = self.connection.get_collection(self.ARBOL_COLLECTION)
            if collection is None:
                return {
                    'success': False,
                    'error': 'No se pudo acceder a la colección'
                }

            documento_arbol = {
                '_id': proyecto,
                'fecha_creacion': datetime.now().date().isoformat(),
                'estructura_json': estructura_json,
            }

            documento_arbol = self._convert_decimals(documento_arbol)

            result = collection.update_one(
                {'_id': proyecto},
                {'$set': documento_arbol},
                upsert=True
            )

            return {
                'success': True,
                'upserted': result.upserted_id is not None,
                'modified': result.modified_count > 0
            }

        except Exception as e:
            logger.error(f"Error guardando estructura del Árbol: {e}")
            return {'success': False, 'error': str(e)}

    # Métodos de consulta del árbol



    def save_solo_estructura_arbol(
        self,
        arbol: ArbolConceptos
    ) -> Dict[str, Any]:
        """
        Guarda ÚNICAMENTE la estructura completa del árbol en MongoDB
        No guarda nodos individuales

        Args:
            arbol: Árbol de conceptos construido

        Returns:
            Estadísticas de la operación
        """
        if not self.connection._is_connected():
            logger.error("No hay conexión a la base de datos")
            return {'error': 'No hay conexión'}

        try:
            logger.info(
                "Guardando únicamente estructura completa del árbol...")

            # Guardar SOLO la estructura del árbol
            resultado_arbol = self._save_estructura_arbol(arbol)

            if not resultado_arbol['success']:
                return {'error': 'Error guardando estructura del árbol'}

            stats = {
                'arbol_guardado': resultado_arbol['success'],
                'total_nodos': len(arbol.nodos),
                'nodos_raiz': len(arbol.nodos_raiz),
                'niveles_maximos': arbol.niveles_maximos,
                'importe_total': (
                    arbol.importe_total_presupuesto
                    if arbol.importe_total_presupuesto
                    else None
                ),
                'tipo_importacion': 'solo_estructura'
            }

            logger.info(f"Estructura guardada exitosamente: {stats}")
            return stats

        except Exception as e:
            logger.error(f"Error guardando estructura: {e}")
            return {'error': str(e)}

    def verificar_estructura_existente(
        self,
        archivo_origen: str
    ) -> Dict[str, Any]:
        """
        Verifica si ya existe una estructura para este archivo

        Args:
            archivo_origen: Nombre del archivo BC3

        Returns:
            Información sobre la estructura existente o None
        """
        try:
            collection = self.connection.get_collection("arbol_conceptos")
            if collection is None:
                return {'existe': False}

            estructura_existente = collection.find_one({
                'archivo_origen': archivo_origen,
                'tipo': 'estructura_completa'
            })

            if estructura_existente:
                return {
                    'existe': True,
                    'fecha_creacion': (
                        estructura_existente
                        .get('fecha_creacion')
                    ),
                    'total_nodos': (
                        estructura_existente
                        .get('metadata', {})
                        .get('total_nodos')
                    ),
                    'niveles_maximos': (
                        estructura_existente
                        .get('metadata', {})
                        .get('niveles_maximos')),
                    'nodos_raiz': (
                        estructura_existente
                        .get('metadata', {})
                        .get('nodos_raiz'))
                }

            return {'existe': False}

        except Exception as e:
            logger.error(f"Error verificando estructura existente: {e}")
            return {'existe': False, 'error': str(e)}




