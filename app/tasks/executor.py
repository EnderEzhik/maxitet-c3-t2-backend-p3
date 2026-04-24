import json
from datetime import datetime, UTC
from uuid import UUID

from loguru import logger

from app.core.database import AsyncSessionLocal
from app.models.job import JobStatus, JobType
from app.repositories.job import get_job, update_job_state
from app.tasks.exceptions import PermanentJobError
from app.tasks.handlers.http_check import analyze_page, extract_http_check_url
from app.tasks.handlers.word_stats import analyze_word_stats, extract_word_stats_params
from app.tasks.handlers.word_stats_compare import validate_word_stats_compare_payload, word_stats_compare


async def execute_job(job_id: UUID) -> None:
    log = logger.bind(job_id=str(job_id), task="execute_job")
    log.info("Celery job started")

    async with AsyncSessionLocal() as session:
        job = await get_job(session=session, job_id=job_id)
        if job is None:
            log.warning(f"Job {job_id} not found in DB, nothing to do")
            return

        log.info(f"Running job: {job.title}")

        payload = json.loads(job.payload) if job.payload is not None else None

        await update_job_state(session=session, job=job, status=JobStatus.PROCESSING)
        log.info("Set status -> PROCESSING")

        if job.job_type == JobType.HTTP_CHECK.value:
            url = extract_http_check_url(payload=payload)
            result = await analyze_page(url=url)
        elif job.job_type == JobType.WORD_STATS.value:
            url, top_n = extract_word_stats_params(payload=payload)
            result = await analyze_word_stats(url=url, top_n=top_n)
        elif job.job_type == JobType.WORD_STATS_COMPARE.value:
            left_job_id, right_job_id = validate_word_stats_compare_payload(payload=payload)

            left_job = await get_job(session=session, job_id=left_job_id)
            if left_job is None:
                raise PermanentJobError("Left job not found")

            right_job = await get_job(session=session, job_id=right_job_id)
            if right_job is None:
                raise PermanentJobError("Right job not found")

            if left_job.job_type != JobType.WORD_STATS.value:
                raise PermanentJobError("Left job must be of the WORD_STATS type")

            if right_job.job_type != JobType.WORD_STATS.value:
                raise PermanentJobError("Right job must be of the WORD_STATS type")

            if left_job.status != JobStatus.DONE:
                raise PermanentJobError("Left job must be completed with the status DONE")

            if right_job.status != JobStatus.DONE:
                raise PermanentJobError("Right job must be completed with the status DONE")

            left_result = json.loads(left_job.result) if left_job.result is not None else None
            right_result = json.loads(right_job.result) if right_job.result is not None else None

            if not isinstance(left_result, dict):
                raise PermanentJobError("Left job result must be a dict")

            if not isinstance(right_result, dict):
                raise PermanentJobError("Right job result must be a dict")

            left_top_words = left_result.get("top_words")
            right_top_words = right_result.get("top_words")

            if not isinstance(left_top_words, dict):
                raise PermanentJobError("Left job result must contain the top_words field as a dict")

            if not isinstance(right_top_words, dict):
                raise PermanentJobError("Right job result must contain the top_words field as a dict")

            result = word_stats_compare(
                left_job_id=left_job_id,
                right_job_id=right_job_id,
                left_result=left_result,
                right_result=right_result,
            )
        else:
            raise PermanentJobError(f"Unsupported job_type: {job.job_type}")

        await update_job_state(
            session=session,
            job=job,
            status=JobStatus.DONE,
            finished_at=datetime.now(UTC),
            result=result
        )
        log.success("Set status -> DONE")
