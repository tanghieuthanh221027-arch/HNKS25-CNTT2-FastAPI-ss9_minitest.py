from typing import Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator

app = FastAPI()

tickets_db = [
    {
        "id": 1,
        "movie_name": "Doctor Strange 3",
        "room_code": "IMAX-01",
        "quantity": 2,
        "status": "confirmed",
        "created_at": "2026-07-01T19:00:00Z",
    },
    {
        "id": 2,
        "movie_name": "Avatar 3",
        "room_code": "PREMIUM-02",
        "quantity": 1,
        "status": "confirmed",
        "created_at": "2026-07-01T20:15:00Z",
    },
]


def response_json(
    status_code: int,
    message: str,
    data: Any,
    error: Any,
    path: str,
):
    return JSONResponse(
        status_code=status_code,
        content={
            "statusCode": status_code,
            "message": message,
            "data": data,
            "error": error,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "path": path,
        },
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    return response_json(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Validation Error",
        data=None,
        error=exc.errors(),
        path=request.url.path,
    )


@app.exception_handler(HTTPException)
def http_exception_handler(
    request: Request,
    exc: HTTPException,
):
    if isinstance(exc.detail, dict):
        message = exc.detail["message"]
        error = exc.detail["error"]
    else:
        message = exc.detail
        error = exc.detail

    return response_json(
        status_code=exc.status_code,
        message=message,
        data=None,
        error=error,
        path=request.url.path,
    )


@app.exception_handler(Exception)
def server_exception_handler(
    request: Request,
    exc: Exception,
):
    return response_json(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Internal Server Error",
        data=None,
        error=str(exc),
        path=request.url.path,
    )


class TicketPublic(BaseModel):
    movie_name: str = Field(..., min_length=1)
    room_code: str = Field(..., min_length=1)
    quantity: int = Field(..., ge=1, le=10)

    @field_validator("movie_name", "room_code")
    @classmethod
    def validate_not_blank(cls, value):
        if not value.strip():
            raise ValueError("Không được để trống")
        return value


@app.get("/tickets")
def get_tickets():
    return response_json(
        status_code=status.HTTP_200_OK,
        message="Lấy danh sách vé thành công!",
        data=tickets_db,
        error=None,
        path="/tickets",
    )


@app.post("/tickets", status_code=status.HTTP_201_CREATED)
def add_ticket(ticket: TicketPublic):
    for tick in tickets_db:
        if (
            tick["movie_name"].lower() == ticket.movie_name.lower()
            and tick["room_code"].lower() == ticket.room_code.lower()
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Lỗi: Vé xem phim tại phòng chiếu này đã được đặt!",
                    "error": "ERR-CINE-01: Ticket conflict for movie and room combination.",
                },
            )

    new_ticket = ticket.model_dump()

    if tickets_db:
        new_ticket["id"] = max(ticket["id"] for ticket in tickets_db) + 1
    else:
        new_ticket["id"] = 1

    new_ticket["status"] = "confirmed"
    new_ticket["created_at"] = datetime.utcnow().isoformat() + "Z"

    tickets_db.append(new_ticket)

    return response_json(
        status_code=status.HTTP_201_CREATED,
        message="Đặt vé thành công!",
        data=new_ticket,
        error=None,
        path="/tickets",
    )


@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int):
    for index, ticket in enumerate(tickets_db):
        if ticket["id"] == ticket_id:
            tickets_db.pop(index)

            return response_json(
                status_code=status.HTTP_200_OK,
                message="Hủy vé thành công!",
                data=None,
                error=None,
                path=f"/tickets/{ticket_id}",
            )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "message": "Lỗi: Không tìm thấy mã vé yêu cầu!",
            "error": "ERR-CINE-02: Ticket ID does not exist.",
        },
    )