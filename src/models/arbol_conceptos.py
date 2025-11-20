from src.models.base_model import BC3BaseModel
from src.models.medicion import Medicion
from src.models.concepto import Concepto

from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
from pydantic import Field

import re


class NodoConcepto(BC3BaseModel):
    """Nodo del arbol de conceptos"""

    # NUEVO: ID único del nodo en el árbol
    nodo_id: Optional[str] = Field(
        None,
        description=("ID único del nodo en el árbol (puede"
                     " ser diferente al código del concepto)")
    )

    concepto: Concepto = Field(
        ...,
        description="Datos del concepto asociado (~C)"
    )

    updates: List[datetime] = Field(
        [datetime.now().date().isoformat()]
    )

    codigo_padre: Optional[str] = Field(
        None,
        description="Código del concepto padre o None para el nodo raíz"
    )

    codigos_hijos: List[str] = Field(
        default_factory=list,
        description="Lista con los códigos de los conceptos hijos"
    )

    nivel_jerarquico: int = Field(
        0,
        description="Nivel en el árbol (0 = raíz)"
    )

    ruta_completa: List[str] = Field(
        default_factory=list,
        description="Ruta desde la raíz hasta este nodo"
    )

    mediciones: List[Medicion] = Field(
        default_factory=list,
        description="Mediciones asociadas a este concepto"
    )

    # ----- Propiedades derivadas -----
    tiene_hijos: bool = Field(
        False,
        description="Indica si el concepto tiene hijos"
    )

    numero_hijos: int = Field(
        0,
        description="Indica el número de hijos directos"
    )

    numero_mediciones: int = Field(
        0,
        description="Indica el número de mediciones asociadas"
    )

    importe_propio: Optional[List[Decimal]] = Field(
        None,
        description="Importe del concepto sin incluir hijos"
    )

    importe_total_arbol: Optional[List[Decimal]] = Field(
        None,
        description="Importe total incluyendo el importe de los hijos"
    )

    medicion_total: Optional[Decimal] = Field(
        None,
        description="Total de mediciones para este concepto"
    )

    def calcular_propiedades(self):
        """Calcula las propiedades derivadas del nodo"""
        self.numero_hijos = len(self.codigos_hijos)
        self.tiene_hijos = self.numero_hijos > 0
        self.numero_mediciones = len(self.mediciones)

        # importe_propio es una lista igual que concepto.precio
        self.importe_propio = self.concepto.precio

        # Calcular el total de mediciones
        if self.mediciones:
            total = Decimal('0')
            for med in self.mediciones:
                if med.medicion_total:
                    total += med.medicion_total
            self.medicion_total = total

    def agregar_hijo(
        self,
        codigo_hijo: str
    ):
        """Agrega un hijo al nodo"""
        if codigo_hijo not in self.codigos_hijos:
            self.codigos_hijos.append(codigo_hijo)
            self.calcular_propiedades()

    def agregar_medicion(
        self,
        medicion: Medicion
    ):
        """Agrega una medición al nodo"""
        self.mediciones.append(medicion)
        self.calcular_propiedades()

    def es_raiz(self) -> bool:
        """Verifica si es el nodo raiz"""
        return self.codigo_padre is None

    def es_hoja(self) -> bool:
        """Verifica si el nodo no tiene hijos"""
        return not self.tiene_hijos

    def get_path_string(
        self,
        separator: str = " > "
    ) -> str:
        """Obtiene la ruta del nodo como un string"""
        if not self.ruta_completa:
            return self.concepto.codigo

        return separator.join(self.ruta_completa + [self.concepto.codigo])


class ArbolConceptos(BC3BaseModel):
    """Árbol completo de conceptos del BC3"""

    nodos: Dict[str, NodoConcepto] = Field(
        default_factory=dict,
        description=("Diccionario de los nodos indexados por"
                     "nodo_id (único en el árbol)")
    )

    # NUEVO: Mapeo inverso código → lista de nodo_ids
    codigos_a_nodos: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Mapeo: código_concepto → [lista de nodo_ids que lo usan]"
    )

    nodos_raiz: List[str] = Field(
        default_factory=list,
        description="Lista de códigos de nodos raíz (usualmente solo 1)"
    )

    nodos_por_nivel: Dict[int, List[str]] = Field(
        default_factory=dict,
        description="Npodos agrupados por nivel jerarquico (0 = raiz)"
    )

    # ----- Propiedades derivadas -----
    total_nodos: int = Field(
        0,
        description="Total de nodos en un árbol"
    )

    niveles_maximos: int = Field(
        0,
        description="Número de niveles en un árbol"
    )

    importe_total_presupuesto: Optional[Decimal] = Field(
        None,
        description="Importe total de todo el presupuesto"
    )

    # Agregar campo archivo_origen
    proyecto: Optional[str] = Field(
        None,
        description="Archivo BC3 de origen"
    )

    def agregar_nodo(
        self,
        nodo: NodoConcepto
    ):
        """Agrega un nodo al árbol (para nodos únicos, sin duplicados)"""
        # Usar código como nodo_id por defecto
        nodo_id = nodo.concepto.codigo
        nodo.nodo_id = nodo_id

        self.nodos[nodo_id] = nodo

        # Registrar en mapeo inverso
        if nodo_id not in self.codigos_a_nodos:
            self.codigos_a_nodos[nodo_id] = []
        self.codigos_a_nodos[nodo_id].append(nodo_id)

        if nodo.es_raiz():
            if nodo_id not in self.nodos_raiz:
                self.nodos_raiz.append(nodo_id)

        nivel = nodo.nivel_jerarquico
        if nivel not in self.nodos_por_nivel:
            self.nodos_por_nivel[nivel] = []

        if nodo_id not in self.nodos_por_nivel[nivel]:
            self.nodos_por_nivel[nivel].append(nodo_id)

        self.calcular_estadisticas()

    def agregar_nodo_duplicado(
        self,
        nodo: NodoConcepto,
        nodo_id: str,
        codigo_concepto: str
    ):
        """Agrega un nodo duplicado con ID único diferente al código"""
        nodo.nodo_id = nodo_id
        self.nodos[nodo_id] = nodo

        # Registrar en mapeo inverso
        if codigo_concepto not in self.codigos_a_nodos:
            self.codigos_a_nodos[codigo_concepto] = []
        self.codigos_a_nodos[codigo_concepto].append(nodo_id)

        nivel = nodo.nivel_jerarquico
        if nivel not in self.nodos_por_nivel:
            self.nodos_por_nivel[nivel] = []

        if nodo_id not in self.nodos_por_nivel[nivel]:
            self.nodos_por_nivel[nivel].append(nodo_id)

        self.calcular_estadisticas()

    def obtener_nodos_por_codigo(self, codigo: str) -> List[NodoConcepto]:
        """Obtiene TODOS los nodos para un código (puede haber duplicados)"""
        nodo_ids = self.codigos_a_nodos.get(codigo, [])
        return [self.nodos[nid] for nid in nodo_ids if nid in self.nodos]

    def establecer_relacion_padre_hijo(
        self,
        codigo_padre: str,
        codigo_hijo: str
    ):
        """Establece una relación padre-hijo entre dos nodos"""
        if codigo_padre in self.nodos and codigo_hijo in self.nodos:
            # Evitar relaciones circulares
            if codigo_hijo == codigo_padre:
                return False

            # Evitar que un nodo sea padre de su propio ancestro
            hijo = self.nodos[codigo_hijo]
            if hijo.codigo_padre and self._es_ancestro(
                    codigo_hijo, codigo_padre):
                return False

            self.nodos[codigo_padre].agregar_hijo(codigo_hijo)

            hijo.codigo_padre = codigo_padre

            padre = self.nodos[codigo_padre]
            hijo.nivel_jerarquico = padre.nivel_jerarquico + 1
            hijo.ruta_completa = padre.ruta_completa + [codigo_padre]

            self._actualizar_indices_nodo(hijo)
            return True
        return False

    def _es_ancestro(self, posible_ancestro: str, nodo: str) -> bool:
        """Verifica si un nodo es ancestro de otro (para evitar ciclos)"""
        actual = nodo
        while actual in self.nodos:
            nodo_actual = self.nodos[actual]
            if nodo_actual.codigo_padre == posible_ancestro:
                return True
            actual = nodo_actual.codigo_padre
            if not actual:
                break
        return False

    def agregar_medicion_a_concepto(
        self,
        codigo_concepto: str,
        medicion: Medicion
    ):
        """Agrega una medición a un concepto especifico"""
        if codigo_concepto in self.nodos:
            self.nodos[codigo_concepto].agregar_medicion(medicion)

    def obtener_hijos_directos(
        self,
        codigo_padre: str
    ) -> List[NodoConcepto]:
        """Obtiene los hijos directos de un nodo"""
        if codigo_padre not in self.nodos:
            return []

        nodo_padre = self.nodos[codigo_padre]
        return [self.nodos[codigo] for codigo in nodo_padre.codigos_hijos
                if codigo in self.nodos]

    def obtener_todos_descendientes(
        self,
        codigo_padre: str
    ) -> List[NodoConcepto]:
        """Obtiene todos los descendientyes de un nodo"""
        descendientes = []

        if codigo_padre not in self.nodos:
            return descendientes

        directos = self.obtener_hijos_directos(codigo_padre)
        descendientes.extend(directos)

        for hijo in directos:
            descendientes.extend(
                self.obtener_todos_descendientes(hijo.concepto.codigo))
        return descendientes

    def obtener_ruta_hasta_raiz(
        self,
        codigo: str
    ) -> List[NodoConcepto]:
        """Obtiene la ruta de un nodo hasta su raíz"""
        ruta = []

        if codigo not in self.nodos:
            return ruta

        nodo = self.nodos[codigo]
        ruta.append(nodo)

        while nodo.codigo_padre:
            nodo = self.nodos[nodo.codigo_padre]
            ruta.append(nodo)

        return list(reversed(ruta))

    def calcular_importes_arbol(self):
        """Calcula importes totales considerando la estructura del árbol"""
        # Calcular de hojas hacia raíz
        for nivel in reversed(range(self.niveles_maximos + 1)):
            if nivel in self.nodos_por_nivel:
                for codigo in self.nodos_por_nivel[nivel]:
                    self._calcular_importe_nodo(codigo)

        # Calcular importe total del presupuesto (suma de todos los elementos)
        total_presupuesto = Decimal('0')
        for codigo_raiz in self.nodos_raiz:
            nodo_raiz = self.nodos[codigo_raiz]
            if nodo_raiz.importe_total_arbol:
                for importe in nodo_raiz.importe_total_arbol:
                    total_presupuesto += importe

        self.importe_total_presupuesto = (total_presupuesto
                                          if total_presupuesto > 0 else None)

    def obtener_estructura_json(
        self
    ) -> Dict[str, Any]:
        """Convierte el árbol a una estructura JSON anidada"""

        def _nodo_a_dict(nodo: NodoConcepto) -> Dict[str, Any]:
            def sort_key(s):
                return [int(text) if text.isdigit() else text.lower()
                        for text in re.split(r'(\d+)', s)]

            hijos = []
            nodos = sorted(nodo.codigos_hijos, key=sort_key)
            for codigo_hijo in nodos:
                if codigo_hijo in self.nodos:
                    hijos.append(_nodo_a_dict(self.nodos[codigo_hijo]))

            return {
                'codigo': nodo.concepto.codigo,
                'nodo_id': nodo.nodo_id,
                'resumen': nodo.concepto.resumen,
                'updates': nodo.updates,
                'precio': ([float(p) for p in nodo.concepto.precio]
                           if nodo.concepto.precio else None),
                'ruta': nodo.get_path_string(),
                'mediciones': [linea.dict()
                               for linea in nodo.mediciones[0].lineas_medición]
                if len(nodo.mediciones) > 0 else [],
                'hijos': hijos
            }

        estructura = []

        # Construir árbol desde las raíces
        for codigo_raiz in self.nodos_raiz:
            if codigo_raiz in self.nodos:
                estructura.append(
                    _nodo_a_dict(self.nodos[codigo_raiz]))

        return estructura

    def calcular_estadisticas(self):
        """Calcula estadísticas del árbol"""
        self.total_nodos = len(self.nodos)
        self.niveles_maximos = max(
            self.nodos_por_nivel.keys()) if self.nodos_por_nivel else 0

    def _actualizar_indices_nodo(
        self,
        nodo: NodoConcepto
    ):
        """Actualiza los índices cuando se modifica un nodo"""
        nivel = nodo.nivel_jerarquico

        if nivel not in self.nodos_por_nivel:
            self.nodos_por_nivel[nivel] = []

        if nodo.nodo_id not in self.nodos_por_nivel[nivel]:
            self.nodos_por_nivel[nivel].append(nodo.nodo_id)

        self.calcular_estadisticas()

    def _calcular_importe_nodo(
        self,
        codigo: str
    ):
        """Calcula el importe total de un nodo incluyendo sus descendientes"""
        if codigo not in self.nodos:
            return

        nodo = self.nodos[codigo]

        # Inicializar con lista vacía
        importe_total = []

        # Agregar importe propio (que es una lista)
        if nodo.importe_propio:
            importe_total.extend(nodo.importe_propio)

        # Sumar importes de hijos directos
        for codigo_hijo in nodo.codigos_hijos:
            if codigo_hijo in self.nodos:
                hijo = self.nodos[codigo_hijo]
                if hijo.importe_total_arbol:
                    importe_total.extend(hijo.importe_total_arbol)

        nodo.importe_total_arbol = importe_total if importe_total else None
