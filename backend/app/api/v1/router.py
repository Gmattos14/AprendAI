"""Aggregated v1 API router."""

from fastapi import APIRouter

from app.api.v1.endpoints import admin, auth, classes, exams, records, reports, students

router = APIRouter(prefix="/api/v1")

router.include_router(auth.router)
router.include_router(classes.router)
router.include_router(students.router)
router.include_router(exams.router)
router.include_router(records.router)
router.include_router(reports.router)
router.include_router(admin.router)
