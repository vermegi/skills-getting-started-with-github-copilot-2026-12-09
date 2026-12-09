# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities or join their waitlists when they are full
- Unregister from activities or cancel a waitlist spot; the first waitlisted student is enrolled automatically when a spot opens

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities, including participants and waitlists            |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up, or join the waitlist when the activity is full             |
| DELETE | `/activities/{activity_name}/signup?email=student@mergington.edu` | Unregister or cancel a waitlist spot                                 |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up
   - Ordered list of student emails waiting for a spot

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
