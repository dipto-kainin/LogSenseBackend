from fastapi import APIRouter

from shared.models import ServiceCreate, ServiceRecord

router = APIRouter(prefix="/api/services", tags=["services"])
_services: list[ServiceRecord] = []


@router.get("")
async def list_services() -> list[ServiceRecord]:
    return _services


@router.post("")
async def create_service(payload: ServiceCreate) -> ServiceRecord:
    service = ServiceRecord(**payload.model_dump())
    _services.append(service)
    return service

