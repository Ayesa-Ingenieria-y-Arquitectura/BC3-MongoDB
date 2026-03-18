from src.services.update_service import UpdateService
from fastapi import APIRouter, HTTPException, Body
from typing import Any

import json

router = APIRouter()
service = UpdateService()


@router.put(
    "/{project_id}",
    summary="Actualiza un arbol",
    description="Actualiza el arbol asociado al proyecto con el nombre dado"
)
async def actualizar_bc3(
    project_id: str,
    arbol: Any = Body(...)
):
    """Actualiza estructura de arbol desde JSON anidado"""
    resultado = service.actualizar_solo_arbol(
        arbol=arbol,
        archivo_name=project_id
    )

    if resultado:
        return {
            "message": "Arbol procesado exitosamente",
            "archivo": project_id,
            "size": len(arbol)
        }

    raise HTTPException(
        status_code=500,
        detail="Error al procesar el arbol. Revisa los logs del servidor para mas detalles."
    )
