.PHONY: dev test seed emails secrets

dev:
	docker compose up --build

test:
	cd backend && pytest -q
	cd frontend && npm test

seed:
	cd backend && python -m scripts.import_startups --csv ../data/startups.csv

emails:
	cd backend && python -m scripts.find_emails --report ../reports/email_report.md

secrets:
	cd backend && python -m scripts.secret_scan ..

