from src.models.arbol_conceptos import ArbolConceptos, NodoConcepto
from src.models.descomposicion import Descomposicion
from src.models.medicion import Medicion
from src.models.concepto import Concepto

from typing import Dict, Set, List
from collections import defaultdict, deque


class ArbolConstructor:
    """Construye el árbol de conceptos"""

    def __init__(self):
        self.relaciones_padre_hijo: Dict[str, Set[str]] = defaultdict(set)
        self.mediciones_por_concepto: Dict[str,
                                           List[Medicion]] = defaultdict(list)

    def construir_arbol(
        self,
        conceptos: List[Concepto],
        descomposiciones: List[Descomposicion],
        mediciones: List[Medicion]
    ) -> ArbolConceptos:
        """
        Construye el árbol completo de conceptos con asociación
        mejorada de mediciones

        Args:
            conceptos: Lista de conceptos
            descomposiciones: Lista de descomposiciones
            mediciones: Lista de mediciones

        Returns:
            Árbol completo de conceptos
        """

        # Reinicializar el árbol para cada construcción
        self.arbol = ArbolConceptos()
        self.relaciones_padre_hijo = defaultdict(set)
        self.mediciones_por_concepto = defaultdict(list)

        self._crear_nodos(conceptos)
        self._procesar_descomposiciones(descomposiciones)
        self._detectar_jerarquia_por_codigo(conceptos)
        self._asociar_mediciones(mediciones)
        self._construir_estructura_final()
        self.arbol.calcular_importes_arbol()

        return self.arbol

    def _crear_nodos(
        self,
        conceptos: List[Concepto]
    ):
        """Crea un nodo para cada concepto"""
        for concepto in conceptos:
            nodo = NodoConcepto(
                concepto=concepto
            )
            self.arbol.agregar_nodo(nodo)

    def _procesar_descomposiciones(
        self,
        descomposiciones: List[Descomposicion]
    ):
        """Establece las relaciones padre-hijo desde las descomposiciones"""
        relaciones = 0

        for desc in descomposiciones:
            codigo_padre = desc.codigo_padre.split("#")[0]

            for componente in desc.componentes:
                codigo_hijo = componente.codigo_componente.split("#")[0]

                # Establecer relación
                self.relaciones_padre_hijo[codigo_padre].add(codigo_hijo)
                self.arbol.nodos[codigo_hijo].codigo_padre = codigo_padre
                relaciones += 1

    def _detectar_jerarquia_por_codigo(self, conceptos: List[Concepto]):
        """
        Detecta jerarquía por estructura de códigos
        (ej: Cap1, Cap1.1, Cap1.1.1)
        """
        # Agrupar conceptos por tipo para identificar jerarquías
        capitulos_por_nivel = defaultdict(list)

        for concepto in conceptos:
            if concepto.es_capitulo or concepto.tipo in ['0', '1']:
                # Detectar nivel por la estructura del código
                nivel = self._detectar_nivel_por_codigo(concepto.codigo)
                capitulos_por_nivel[nivel].append(concepto)

        # Establecer relaciones jerárquicas
        for nivel in sorted(capitulos_por_nivel.keys()):
            if nivel == 0:
                continue  # Los de nivel 0 son raíces

            for concepto in capitulos_por_nivel[nivel]:
                padre_codigo = self._encontrar_padre_por_codigo(
                    concepto.codigo,
                    capitulos_por_nivel[nivel - 1] if nivel > 0 else []
                )

                if padre_codigo:
                    self.relaciones_padre_hijo[padre_codigo].add(
                        concepto.codigo)

    def _detectar_nivel_por_codigo(
        self,
        codigo: str
    ) -> int:
        """Detecta el nivel jerárquico por la estructura del código"""
        # Contar puntos para códigos tipo "Cap1.1.1"
        if '.' in codigo:
            return codigo.count('.')

        # Contar # para códigos tipo "###"
        if '#' in codigo:
            return codigo.count('#')

        # Detectar por prefijos comunes
        if any(prefix in codigo.lower() for prefix in [
                'cap', 'subcap', 'apartado']):
            # Análisis más sofisticado si es necesario
            return 0

        return 0

    def _encontrar_padre_por_codigo(
        self,
        codigo_hijo: str,
        conceptos_nivel_superior: List[Concepto]
    ) -> str:
        """Encuentra el padre más probable por estructura de código"""
        if not conceptos_nivel_superior:
            return None

        # Para códigos con puntos (ej: 1.1.1 → padre es 1.1)
        if '.' in codigo_hijo:
            partes = codigo_hijo.split('.')
            if len(partes) > 1:
                codigo_padre_esperado = '.'.join(partes[:-1])

                # Buscar concepto con este código
                for concepto in conceptos_nivel_superior:
                    if concepto.codigo == codigo_padre_esperado:
                        return concepto.codigo

                # Buscar por prefijo más similar
                for concepto in conceptos_nivel_superior:
                    if codigo_hijo.startswith(concepto.codigo + '.'):
                        return concepto.codigo

        return None

    def _asociar_mediciones(
        self,
        mediciones: List[Medicion]
    ):
        """
        Asocia mediciones a sus conceptos correspondientes
        con validación de contexto padre-hijo

        REGLAS DE ASOCIACIÓN:
        1. Si medicion.codigo_padre existe: asociar solo
            si el concepto tiene ese padre
        2. Si medicion.codigo_padre es None: asociar directamente
            al codigo_hijo
        3. Registro detallado de asociaciones y rechazos
        """

        for medicion in mediciones:
            codigo_concepto = medicion.codigo_hijo.split("#")[0]
            codigo_padre_medicion = medicion.codigo_padre.split("#")[0]

            nodo_concepto = self.arbol.nodos[codigo_concepto]

            # CASO 1: Medición con código padre específico
            if codigo_padre_medicion is not None:
                if nodo_concepto.codigo_padre == codigo_padre_medicion:
                    #  ASOCIACIÓN VÁLIDA: padre coincide
                    self.arbol.agregar_medicion_a_concepto(
                        codigo_concepto, medicion)

    def _construir_estructura_final(self):
        """Construye la estructura final del árbol"""
        # 1. Identificar nodos raíz ANTES de establecer relaciones
        self._identificar_raices_preliminar()

        # 2. Establecer relaciones básicas padre-hijo (sin niveles aún)
        for codigo_padre, codigos_hijos in self.relaciones_padre_hijo.items():
            for codigo_hijo in codigos_hijos:
                # Verificar que ambos nodos existen antes de
                # establecer la relación
                if (
                    codigo_padre in self.arbol.nodos and
                    codigo_hijo in self.arbol.nodos
                ):
                    # Establecer relación básica SIN calcular niveles aún
                    self._establecer_relacion_basica(
                        codigo_padre, codigo_hijo)

        # 3. Calcular niveles jerárquicos sistemáticamente
        self._calcular_niveles_jerarquicos()

        # 5. Calcular propiedades de todos los nodos
        for codigo_, nodo in self.arbol.nodos.items():
            nodo.calcular_propiedades()

    def _identificar_raices_preliminar(self):
        """Identifica los nodos raíz antes de establecer relaciones"""
        # Limpiar lista de raíces existente
        self.arbol.nodos_raiz.clear()

        # Todos los hijos conocidos
        todos_los_hijos = set()
        for hijos in self.relaciones_padre_hijo.values():
            todos_los_hijos.update(hijos)

        # Los nodos que no son hijos de nadie son raíces
        for codigo, nodo in self.arbol.nodos.items():
            if codigo not in todos_los_hijos:
                self.arbol.nodos_raiz.append(codigo)
                # Establecer propiedades básicas de raíz
                nodo.codigo_padre = None
                nodo.nivel_jerarquico = 0
                nodo.ruta_completa = []

    def _establecer_relacion_basica(
        self,
        codigo_padre: str,
        codigo_hijo: str
    ) -> bool:
        """Establece una relación padre-hijo básica sin calcular niveles"""
        if (
            codigo_padre in self.arbol.nodos
            and codigo_hijo in self.arbol.nodos
        ):
            # Evitar relaciones circulares
            if codigo_hijo == codigo_padre:
                return False

            # Evitar que un nodo sea padre de su propio ancestro
            hijo = self.arbol.nodos[codigo_hijo]
            if hijo.codigo_padre and self._es_ancestro(
                    codigo_hijo, codigo_padre):
                return False

            # Establecer relación básica
            self.arbol.nodos[codigo_padre].agregar_hijo(codigo_hijo)
            hijo.codigo_padre = codigo_padre

            # NO calcular niveles aquí - se hace después sistemáticamente
            return True
        return False

    def _calcular_niveles_jerarquicos(self):
        """Calcula los niveles jerárquicos usando Breadth-First Search"""
        queue = deque()
        visitados = set()

        # Inicializar con las raíces (nivel 0)
        for codigo_raiz in self.arbol.nodos_raiz:
            if codigo_raiz in self.arbol.nodos:
                nodo_raiz = self.arbol.nodos[codigo_raiz]
                nodo_raiz.nivel_jerarquico = 0
                nodo_raiz.ruta_completa = []
                queue.append((codigo_raiz, 0))
                visitados.add(codigo_raiz)

        # BFS para propagar niveles
        while queue:
            codigo_actual, nivel_actual = queue.popleft()
            nodo_actual = self.arbol.nodos[codigo_actual]

            # Procesar todos los hijos del nodo actual
            for codigo_hijo in nodo_actual.codigos_hijos:
                if (
                    codigo_hijo in self.arbol.nodos and
                    codigo_hijo not in visitados
                ):
                    nodo_hijo = self.arbol.nodos[codigo_hijo]

                    # Calcular nivel y ruta del hijo
                    nivel_hijo = nivel_actual + 1
                    ruta_hijo = nodo_actual.ruta_completa + [codigo_actual]

                    # Asignar propiedades
                    nodo_hijo.nivel_jerarquico = nivel_hijo
                    nodo_hijo.ruta_completa = ruta_hijo

                    # Agregar a la cola para procesar sus hijos
                    queue.append((codigo_hijo, nivel_hijo))
                    visitados.add(codigo_hijo)

        # Verificar si hay nodos sin procesar (huérfanos o ciclos)
        nodos_sin_procesar = set(self.arbol.nodos.keys()) - visitados
        if nodos_sin_procesar:

            # Asignar nivel 0 a nodos huérfanos
            for codigo in nodos_sin_procesar:
                nodo = self.arbol.nodos[codigo]
                nodo.nivel_jerarquico = 0
                nodo.ruta_completa = []
                # Añadir como raíz si no tiene padre
                if nodo.codigo_padre is None:
                    self.arbol.nodos_raiz.append(codigo)

    def _es_ancestro(self, posible_ancestro: str, nodo: str) -> bool:
        """Verifica si un nodo es ancestro de otro (para evitar ciclos)"""
        actual = nodo
        while actual in self.arbol.nodos:
            nodo_actual = self.arbol.nodos[actual]
            if nodo_actual.codigo_padre == posible_ancestro:
                return True
            actual = nodo_actual.codigo_padre
            if not actual:
                break
        return False
