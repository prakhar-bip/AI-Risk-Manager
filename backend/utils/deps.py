from typing import Union
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.utils.jwt import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """FastAPI Dependency for authenticating employee JWT requests."""
    from backend.models.employee import Employee
    from backend.models.user import User

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    employee_id: str = payload.get("sub") or payload.get("employee_id")
    if employee_id is None:
        raise credentials_exception

    # Check Employee table first, then fallback to User table
    emp = db.query(Employee).filter(Employee.employee_id == employee_id).first()
    if emp is not None:
        return emp

    user = db.query(User).filter(User.employee_id == employee_id).first()
    if user is not None:
        return user

    raise credentials_exception


def get_current_active_user(
    current_user=Depends(get_current_user)
):
    """Ensures employee user account is active."""
    if getattr(current_user, "is_active", True) is False:
        raise HTTPException(status_code=400, detail="Inactive user account")
    return current_user
