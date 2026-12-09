from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "activities", deepcopy(app_module.activities))
    return TestClient(app_module.app, follow_redirects=False)


def test_root_redirects_to_static_index(client):
    # Arrange
    path = "/"

    # Act
    response = client.get(path)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_available_activities(client):
    # Arrange
    expected_activity = app_module.activities["Chess Club"]

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()["Chess Club"] == expected_activity
    assert "Drama Club" in response.json()


def test_analytics_reports_each_activity(client):
    response = client.get("/analytics")

    assert response.status_code == 200
    assert set(response.json()) == set(app_module.activities)
    assert response.json()["Chess Club"] == {
        "utilization_percentage": 16.67,
        "remaining_seats": 10,
        "total_participants": 2,
    }
    assert response.json()["Drama Club"] == {
        "utilization_percentage": 0,
        "remaining_seats": 20,
        "total_participants": 0,
    }


@pytest.mark.parametrize(
    ("capacity", "participant_count", "percentage", "remaining"),
    [(2, 2, 100, 0), (0, 0, 0, 0), (0, 1, 0, 0), (2, 3, 150, 0)],
)
def test_analytics_handles_capacity_edges(client, capacity, participant_count, percentage, remaining):
    app_module.activities["Chess Club"]["max_participants"] = capacity
    app_module.activities["Chess Club"]["participants"] = ["student"] * participant_count

    analytics = client.get("/analytics").json()["Chess Club"]

    assert analytics == {
        "utilization_percentage": percentage,
        "remaining_seats": remaining,
        "total_participants": participant_count,
    }


def test_analytics_updates_after_signup(client):
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "new-student@mergington.edu"},
    )

    assert response.status_code == 200
    assert client.get("/analytics").json()["Chess Club"] == {
        "utilization_percentage": 25,
        "remaining_seats": 9,
        "total_participants": 3,
    }


def test_analytics_with_no_activities(client):
    app_module.activities.clear()

    response = client.get("/analytics")

    assert response.status_code == 200
    assert response.json() == {}


def test_signup_adds_student_to_activity(client):
    # Arrange
    activity_name = "Chess Club"
    email = "test-student@mergington.edu"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for {activity_name}"
    }
    assert email in app_module.activities[activity_name]["participants"]


def test_signup_returns_not_found_for_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Club"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "test-student@mergington.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_student(client):
    # Arrange
    activity_name = "Chess Club"
    email = app_module.activities[activity_name]["participants"][0]

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_signup_rejects_student_when_activity_is_full(client):
    # Arrange
    activity_name = "Chess Club"
    activity = app_module.activities[activity_name]
    activity["participants"] = [
        f"student-{index}@mergington.edu"
        for index in range(activity["max_participants"])
    ]

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "new-student@mergington.edu"},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Activity is full"
