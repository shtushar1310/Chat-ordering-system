from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Employee, LeaveStatus
from app.security import require_hr
from app.services import exports as export_service

router = APIRouter(prefix="/exports", tags=["exports"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

DbSession = Annotated[Session, Depends(get_db)]
HrEmployee = Annotated[Employee, Depends(require_hr)]


@router.get("/employees")
def export_employees(
    _hr: HrEmployee,
    db: DbSession,
    year: Annotated[int | None, Query()] = None,
) -> StreamingResponse:
    target_year = year or date.today().year
    buffer = export_service.build_employees_workbook(db, target_year)
    filename = f"employees_{target_year}.xlsx"
    return StreamingResponse(
        buffer,
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/leaves")
def export_leaves(
    _hr: HrEmployee,
    db: DbSession,
    year: Annotated[int | None, Query()] = None,
    status_filter: Annotated[LeaveStatus | None, Query(alias="status")] = None,
) -> StreamingResponse:
    buffer = export_service.build_leaves_workbook(db, year=year, status=status_filter)
    suffix = f"_{year}" if year else ""
    filename = f"leaves{suffix}.xlsx"
    return StreamingResponse(
        buffer,
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
