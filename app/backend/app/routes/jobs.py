"""Job status endpoint."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

from ..repository import Repository, get_repo

router = APIRouter()


@router.get("/api/jobs/{job_id}")
async def get_job(job_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    job = repo.get_job(job_id)
    if job is None:
        raise HTTPException(404, "job not found")
    return job.model_dump(mode="json")
