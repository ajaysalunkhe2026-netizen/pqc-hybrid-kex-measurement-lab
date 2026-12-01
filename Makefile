.PHONY: build shell check test clean

build:
    docker compose build

shell:
    docker compose run --rm lab

check:
    docker compose run --rm lab python3 scripts/environment_check.py

test:
    docker compose run --rm lab python3 -m unittest discover -s tests -v

clean:
    docker compose down --remove-orphans
