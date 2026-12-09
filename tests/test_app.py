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
        "message": f"Signed up {email} for {activity_name}",
        "status": "enrolled",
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


def test_signup_places_student_on_waitlist_when_activity_is_full(client):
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
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Added new-student@mergington.edu to the waitlist for {activity_name}",
        "status": "waitlisted",
    }
    assert "new-student@mergington.edu" in activity["waitlist"]
    assert "new-student@mergington.edu" not in activity["participants"]


def test_signup_rejects_student_already_on_waitlist(client):
    activity_name = "Chess Club"
    email = "waiting-student@mergington.edu"
    activity = app_module.activities[activity_name]
    activity["participants"] = [
        f"student-{index}@mergington.edu"
        for index in range(activity["max_participants"])
    ]
    activity["waitlist"].append(email)

    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already on the waitlist for this activity"
    assert activity["waitlist"] == [email]


def test_signup_promotes_existing_waitlist_before_new_student(client):
    activity_name = "Chess Club"
    activity = app_module.activities[activity_name]
    activity["max_participants"] = len(activity["participants"]) + 1
    activity["waitlist"] = ["first@mergington.edu", "second@mergington.edu"]
    email = "new-student@mergington.edu"

    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "waitlisted"
    assert activity["participants"][-1] == "first@mergington.edu"
    assert activity["waitlist"] == ["second@mergington.edu", email]


def test_unregister_promotes_first_waitlisted_student(client):
    activity_name = "Chess Club"
    activity = app_module.activities[activity_name]
    activity["participants"] = [
        f"student-{index}@mergington.edu"
        for index in range(activity["max_participants"])
    ]
    first_waitlisted = "first-waitlisted@mergington.edu"
    second_waitlisted = "second-waitlisted@mergington.edu"
    activity["waitlist"] = [first_waitlisted, second_waitlisted]
    departing_student = activity["participants"][0]

    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": departing_student},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {departing_student} from {activity_name}; enrolled {first_waitlisted} from the waitlist",
        "status": "unregistered",
        "promoted": [first_waitlisted],
    }
    assert first_waitlisted in activity["participants"]
    assert activity["waitlist"] == [second_waitlisted]
    assert len(activity["participants"]) == activity["max_participants"]


def test_unregister_removes_student_from_waitlist(client):
    activity_name = "Chess Club"
    email = "waiting-student@mergington.edu"
    app_module.activities[activity_name]["waitlist"].append(email)

    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "waitlist_cancelled"
    assert email not in app_module.activities[activity_name]["waitlist"]


def test_unregister_returns_bad_request_for_unregistered_student(client):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "not-registered@mergington.edu"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student is not signed up for this activity"
