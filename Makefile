.PHONY: dev test lint clean install

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt

dev:
	FLASK_ENV=development python wsgi.py

test:
	FLASK_ENV=testing pytest tests/ -v --tb=short

coverage:
	FLASK_ENV=testing pytest tests/ --cov=. --cov-report=term-missing \
	  --cov-omit='venv/*,tests/*,wsgi.py'

lint:
	flake8 . --max-line-length=100 --exclude=venv,__pycache__,migrations

clean:
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	rm -f inkdown.db
