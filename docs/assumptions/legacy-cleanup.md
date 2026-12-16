# legacy-cleanup assumptions

- The three root `homework8.*` entries were symlinks (mode 120000) into `php/public`; only the links were removed, targets stay.
- `git rm` does not purge the hard-coded keys from history. No history rewrite or key rotation was done; the README task tells the owner to rotate the Google and Forecast.io keys.
- `.gitignore` lists exactly: .env, __pycache__/, *.pyc, .pytest_cache/, *.egg-info/, build/, dist/, .venv/, vendor/.
