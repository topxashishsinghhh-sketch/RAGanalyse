"""Reusable CRUD helper for flat entities (list/create/get/update/delete).

Writes require admin; reads require any logged-in user. FK violations on
write are returned as 400 so a bad parent id is not a 500.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_admin
from app.db.session import get_db
from app.models.user import User


def add_crud(
    router: APIRouter,
    path: str,
    name: str,
    model,
    create_schema,
    read_schema,
    update_schema,
    admin_write: bool = True,
):
    """Register list/create/get/update/delete routes on `router` for one model."""
    write_dep = require_admin if admin_write else get_current_active_user

    @router.get(path, response_model=list[read_schema], tags=["college structure"])
    def list_items(
        db: Session = Depends(get_db),
        current: User = Depends(get_current_active_user),
    ):
        return db.query(model).all()

    @router.post(
        path,
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED,
        tags=["college structure"],
    )
    def create_item(
        payload: create_schema,
        db: Session = Depends(get_db),
        _: User = Depends(write_dep),
    ):
        item = model(**payload.model_dump())
        db.add(item)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=400, detail="Invalid reference (parent id not found)"
            )
        db.refresh(item)
        return item

    @router.get(
        f"{path}/{{item_id}}",
        response_model=read_schema,
        tags=["college structure"],
    )
    def get_item(
        item_id: int,
        db: Session = Depends(get_db),
        current: User = Depends(get_current_active_user),
    ):
        item = db.get(model, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Not found")
        return item

    @router.patch(
        f"{path}/{{item_id}}",
        response_model=read_schema,
        tags=["college structure"],
    )
    def update_item(
        item_id: int,
        payload: update_schema,
        db: Session = Depends(get_db),
        _: User = Depends(write_dep),
    ):
        item = db.get(model, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Not found")
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=400, detail="Invalid reference (parent id not found)"
            )
        db.refresh(item)
        return item

    @router.delete(
        f"{path}/{{item_id}}",
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["college structure"],
    )
    def delete_item(
        item_id: int,
        db: Session = Depends(get_db),
        _: User = Depends(write_dep),
    ):
        item = db.get(model, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Not found")
        db.delete(item)
        db.commit()
