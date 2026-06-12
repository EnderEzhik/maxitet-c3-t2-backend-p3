from uuid import uuid4


async def test_create_job(async_client, mock_celery):
    payload = {
        "title": "Проверка сайта Python",
        "job_type": "HTTP_CHECK",
        "payload": {
            "url": "https://www.python.org"
        }
    }

    response = await async_client.post(
        "/jobs",
        params={
            "queue_name": "priority",
            "priority": 3
        },
        json=payload
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] is not None
    assert data["title"] == "Проверка сайта Python"
    assert data["job_type"] == "HTTP_CHECK"
    assert data["status"] == "PENDING"
    assert data["payload"]["url"] == "https://www.python.org"
    assert data["result"] is None
    assert data["error"] is None

    assert len(mock_celery) == 1

    celery_call = mock_celery[0]
    assert celery_call["kwargs"]["args"] == [data["id"]]
    assert celery_call["kwargs"]["queue"] == "priority"
    assert celery_call["kwargs"]["priority"] == 3


async def test_get_job_by_id(async_client):
    payload = {
        "title": "Проверка сайта Python",
        "job_type": "HTTP_CHECK",
        "payload": {
            "url": "https://www.python.org"
        }
    }

    create_response = await async_client.post(
        "/jobs",
        json=payload
    )

    assert create_response.status_code == 200
    created_job = create_response.json()

    job_id = created_job["id"]
    get_response = await async_client.get(f"/jobs/{job_id}")

    assert get_response.status_code == 200
    received_job = get_response.json()

    assert received_job["id"] == job_id
    assert received_job["title"] == "Проверка сайта Python"
    assert received_job["job_type"] == "HTTP_CHECK"
    assert received_job["status"] == "PENDING"
    assert received_job["payload"]["url"] == "https://www.python.org"


async def test_get_job_not_found(async_client):
    job_id = uuid4()

    response = await async_client.get(f"/jobs/{job_id}")
    assert response.status_code == 404
    assert response.json() == {
        "detail": "Job not found"
    }


async def test_get_jobs_summary(async_client, mock_celery):
    payload = {
        "title": "Проверка сайта Python",
        "job_type": "HTTP_CHECK",
        "payload": {
            "url": "https://www.python.org"
        }
    }

    create_response = await async_client.post(
        "/jobs",
        json=payload
    )
    assert create_response.status_code == 200

    summary_response = await async_client.get("/jobs/summary")
    assert summary_response.status_code == 200

    data = summary_response.json()

    assert data == {
        "pending": 1,
        "processing": 0,
        "done": 0,
        "failed": 0
    }
