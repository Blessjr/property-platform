.PHONY: install migrate run test lint css css-watch seed docker-up docker-down

install:
	pip install -r requirements/dev.txt
	npm install

migrate:
	python manage.py migrate

run:
	python manage.py runserver

test:
	python -m pytest

lint:
	ruff check .

css:
	npm run css:build

css-watch:
	npm run css:dev

seed:
	python scripts/seed_demo_data.py

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
