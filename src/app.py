"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import os
from pathlib import Path

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"],
        "waitlist": []
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"],
        "waitlist": []
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"],
        "waitlist": []
    },
    "Basketball Team": {
        "description": "Practice basketball skills and compete in school matches",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 15,
        "participants": [],
        "waitlist": []
    },
    "Swimming Club": {
        "description": "Improve swimming techniques and train for meets",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:00 PM",
        "max_participants": 18,
        "participants": [],
        "waitlist": []
    },
    "Drama Club": {
        "description": "Develop acting skills and perform school plays",
        "schedule": "Tuesdays, 3:30 PM - 5:00 PM",
        "max_participants": 20,
        "participants": [],
        "waitlist": []
    },
    "Art Workshop": {
        "description": "Explore painting, drawing, and mixed-media projects",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 16,
        "participants": [],
        "waitlist": []
    },
    "Debate Team": {
        "description": "Build public speaking skills and compete in debates",
        "schedule": "Wednesdays, 3:30 PM - 5:00 PM",
        "max_participants": 16,
        "participants": [],
        "waitlist": []
    },
    "Science Olympiad": {
        "description": "Prepare for science competitions through hands-on challenges",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 18,
        "participants": [],
        "waitlist": []
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


def _activity_is_full(activity):
    return len(activity["participants"]) >= activity["max_participants"]


def _add_to_activity(activity, email):
    activity["participants"].append(email)


def _add_to_waitlist(activity, email):
    activity["waitlist"].append(email)


def _waitlisted_response(activity_name, email):
    return {
        "message": f"Added {email} to the waitlist for {activity_name}",
        "status": "waitlisted",
    }


def _promote_waitlisted_students(activity):
    promoted = []
    while activity["waitlist"] and not _activity_is_full(activity):
        student = activity["waitlist"].pop(0)
        _add_to_activity(activity, student)
        promoted.append(student)
    return promoted


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate if student is already signed up
    if email in activity["participants"]:
        raise HTTPException(status_code=400, detail="Student already signed up for this activity")

    if email in activity["waitlist"]:
        raise HTTPException(status_code=400, detail="Student already on the waitlist for this activity")

    _promote_waitlisted_students(activity)
    if _activity_is_full(activity):
        _add_to_waitlist(activity, email)
        return _waitlisted_response(activity_name, email)

    _add_to_activity(activity, email)
    return {
        "message": f"Signed up {email} for {activity_name}",
        "status": "enrolled",
    }


@app.delete("/activities/{activity_name}/signup")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student or remove them from an activity waitlist."""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    activity = activities[activity_name]
    if email in activity["participants"]:
        activity["participants"].remove(email)
        promoted = _promote_waitlisted_students(activity)
        message = f"Unregistered {email} from {activity_name}"
        if promoted:
            message += f"; enrolled {promoted[0]} from the waitlist"
        return {
            "message": message,
            "status": "unregistered",
            "promoted": promoted,
        }

    if email in activity["waitlist"]:
        activity["waitlist"].remove(email)
        return {
            "message": f"Removed {email} from the waitlist for {activity_name}",
            "status": "waitlist_cancelled",
            "promoted": [],
        }

    raise HTTPException(status_code=400, detail="Student is not signed up for this activity")
