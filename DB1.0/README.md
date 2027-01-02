# R6 Customs Database

A Flask and React application for organizing Rainbow Six Siege customs, recording match results and player statistics, balancing teams, and maintaining player rankings with TrueSkill.

## Features

### Accounts and access
- Log in with a real name and password.
- Logout and terminate the current session.
- Passwords are stored as bcrypt hashes.
- Accounts can be assigned administrator privileges.
- Administrators can change a user's password and adjust a profile's rating uncertainty.
- Player registration is currently disabled in the application route.

### Matches
- View all matches ordered by match date.
- Create a match with a date, status, score target, description, and up to five players on each team.
- Open a match to view its games and team results.
- Mark a match as completed.
- Delete a match.

### Games
- Add a game to an existing match.
- Record both teams, the selected map, the score, the winner, and the first-to score target.
- Optionally upload a game photo.
- Extract suggested player names and stats from supported Rainbow Six Siege scoreboard screenshots.
- Review OCR suggestions on the game stats page before saving them.
- Delete a game.
- Enter or update kills, assists, deaths, score, and position for each player.
- Complete matches and games from their pages.

### Player profiles and rankings
- View a player's profile and the matches they participated in.
- View the ranking leaderboard.
- Calculate a player's ranking from TrueSkill values.
- Recalculate all ratings after recorded games.
- Track games played, wins, losses, TrueSkill `mu`, and `sigma`.

### Team balancing
- Use the Quick Teams React interface in automatic or manual mode.
- Automatically find a balanced two-team split for a selected group of players.
- Manually build teams and calculate the estimated win probability.
- Use API endpoints to list players, balance teams, and calculate win chances.

### Administration
- Delete matches and games.
- Change user passwords.
- Adjust player sigma values.
- Serve the React quick-teams interface through Flask.

## Technology

- Flask 3
- Flask-SQLAlchemy and SQLAlchemy
- Flask-Login
- Flask-Bcrypt
- Flask-Migrate and Alembic
- PostgreSQL in Docker
- SQLite for automated tests
- React 19
- Vite 7
- TrueSkill
- Pytest

## Requirements

- Python 3.12 or 3.14
- Node.js for running the React frontend outside Docker
- Docker and Docker Compose
- PostgreSQL variables for the application environment
- Tesseract OCR support is not required by the automated test suite

## Environment configuration

Create a `.env` file in the `DB1.0` directory with the database and application values expected by `docker-compose.yml`, for example:

```env
DATABASE_URL=postgresql://dimitri:your-password@db:5432/mydb
SECRET_KEY=replace-with-a-random-secret
POSTGRES_DB=mydb
POSTGRES_USER=dimitri
POSTGRES_PASSWORD=your-password
```

Do not commit `.env` or real credentials.

### Local Qwen picture recognition

Set these values in `.env` to use a local Ollama/Qwen vision model instead of Tesseract:

```env
FILE_RECOGNITION_PROVIDER=qwen
FILE_RECOGNITION_FALLBACK=true
AI_API_FORMAT=ollama
AI_BASE_URL=http://host.docker.internal:11434
AI_MODEL=qwen3-vl:8b-instruct
AI_TIMEOUT_SECONDS=120
```

The Docker web container can reach Ollama on the Windows host through `host.docker.internal`.
Make sure the model is installed and set `AI_MODEL` to the exact name returned by `ollama list`.

For an OpenAI-compatible Qwen server, use:

```env
FILE_RECOGNITION_PROVIDER=qwen
AI_API_FORMAT=openai
AI_BASE_URL=http://host.docker.internal:8000/v1
AI_MODEL=the-qwen-model-name
AI_API_KEY=optional-key
```

## Run with Docker

From the `DB1.0` directory:

```powershell
docker compose up --build
```

The application URLs are:

- Flask application: `http://localhost:5001`
- React development server: `http://localhost:5173`
- PostgreSQL: `127.0.0.1:5433`

Stop the containers:

```powershell
docker compose down
```

To also remove the database and frontend Node volumes:

```powershell
docker compose down -v
```

## Run locally

### Backend

Create and activate a virtual environment, then install dependencies:

```powershell
cd C:\Users\dimit\source\repos\DimitriPC\R6Database\DB1.0
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set `DATABASE_URL` and `SECRET_KEY` in the environment or `.env` file, then start Flask:

```powershell
python runserver.py
```

The Flask server listens on `0.0.0.0:5000` when started directly.

### Frontend

In another terminal:

```powershell
cd C:\Users\dimit\source\repos\DimitriPC\R6Database\DB1.0\frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Build the frontend for the Flask static directory:

```powershell
npm run build
npm run lint
```

## Database migrations

Generate and apply migrations from the backend directory:

```powershell
flask db migrate -m "describe the change"
flask db upgrade
```

Flask migrations are stored in `migrations/`.

Production and Docker containers run `flask db upgrade` automatically before Gunicorn starts.

## Automated deployment

Pushes and pull requests run the backend tests, frontend lint, and frontend production build. A push to `main` additionally builds and publishes a Docker image to GitHub Container Registry, then deploys it to the production server through SSH.

Configure these GitHub Actions secrets:

- `DEPLOY_HOST`: production server hostname or IP address
- `DEPLOY_USER`: SSH deployment user
- `DEPLOY_SSH_KEY`: private SSH key for that user
- `DEPLOY_PORT`: SSH port, normally `22`
- `DEPLOY_PATH`: absolute directory on the server containing `docker-compose.prod.yml` and the deployment script

The deployment environment also needs an existing server `.env` file with `DATABASE_URL`, `SECRET_KEY`, `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD`.

The server must allow Docker and Docker Compose access for `DEPLOY_USER`, and its firewall must permit outbound access to GitHub Container Registry.

## Testing

The automated tests use an isolated in-memory SQLite database configured by `TestConfig`.

Run all tests:

```powershell
cd C:\Users\dimit\source\repos\DimitriPC\R6Database\DB1.0
python -m pytest
```

Run a test file:

```powershell
python -m pytest HelloFlask/tests/auth_test.py
python -m pytest HelloFlask/tests/api_test.py
python -m pytest HelloFlask/tests/match_test.py
python -m pytest HelloFlask/tests/ocr_test.py
```

Run a specific test:

```powershell
python -m pytest HelloFlask/tests/auth_test.py::test_login_succesful
```

Run with verbose output:

```powershell
python -m pytest -v
```

Stop after the first failure:

```powershell
python -m pytest -x
```

Test coverage includes:

- Login page rendering and login success/failure.
- Invalid usernames and passwords.
- Team-generation API validation and balanced-team results.
- Match and game pages.
- Match and game creation validation.
- Photo uploads and missing match/game fields.
- Entering and updating participant statistics.

The frontend lint and production build can be verified from `frontend/`:

```powershell
npm run lint
npm run build
```

