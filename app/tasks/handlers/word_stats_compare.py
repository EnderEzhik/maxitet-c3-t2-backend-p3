from uuid import UUID

from app.tasks.exceptions import PermanentJobError


def word_stats_compare(
    left_job_id: UUID,
    right_job_id: UUID,
    left_result: dict,
    right_result: dict,
) -> dict:
    left_top_words: dict = left_result.get("top_words")
    right_top_words: dict = right_result.get("top_words")

    left_words = set(left_top_words.keys())
    right_words = set(right_top_words.keys())

    common_words = sorted(left_words & right_words)
    left_only = sorted(left_words - right_words)
    right_only = sorted(right_words - left_words)

    return {
        "left_job_id": str(left_job_id),
        "right_job_id": str(right_job_id),
        "left_url": left_result.get("url"),
        "right_url": right_result.get("url"),
        "common_words": common_words,
        "left_only": left_only,
        "right_only": right_only,
    }


def validate_word_stats_compare_payload(payload: dict | None) -> tuple[UUID, UUID]:
    if payload is None:
        raise PermanentJobError("WORD_STATS_COMPARE requires payload")

    left_job_id_str = payload.get("left_job_id")
    right_job_id_str = payload.get("right_job_id")

    if not isinstance(left_job_id_str, str):
        raise PermanentJobError("WORD_STATS_COMPARE requires left_job_id")

    if not isinstance(right_job_id_str, str):
        raise PermanentJobError("WORD_STATS_COMPARE requires right_job_id")

    try:
        left_job_id = UUID(left_job_id_str)
    except ValueError:
        raise PermanentJobError("left_job_id must be valid UUID")

    try:
        right_job_id = UUID(right_job_id_str)
    except ValueError:
        raise PermanentJobError("right_job_id must be valid UUID")

    if left_job_id == right_job_id:
        raise PermanentJobError("left_job_id and right_job_id must be different")

    return left_job_id, right_job_id
