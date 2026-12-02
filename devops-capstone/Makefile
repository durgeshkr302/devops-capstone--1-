.PHONY: install test lint build up down tf-up tf-down deploy rollback

install:   ; pip install -r app/requirements-dev.txt
test:      ; pytest app/tests -v
lint:      ; flake8 app --max-line-length=100 && bandit -r app/main.py
build:     ; docker build -t ghcr.io/durgeshkr302/devops-capstone:latest ./app
up:        ; docker compose up -d --build
down:      ; docker compose down -v
tf-up:     ; ./scripts/setup-local.sh
tf-down:   ; cd terraform && terraform destroy -auto-approve
deploy:    ; ./scripts/deploy-bluegreen.sh ghcr.io/durgeshkr302/devops-capstone:latest
rollback:  ; ./scripts/rollback.sh
