NUM_USERS ?= 1
NUM_REQUESTS ?= 1
CONCURRENCY ?= 1
LOGS ?= false

run:
	uvicorn api:app --port 8001 --reload

benchmark:
	python user.py --num-users $(NUM_USERS)

benchmark-api:
	python benchmark_api.py --num-requests $(NUM_REQUESTS) --concurrency $(CONCURRENCY) $(if $(filter true,$(LOGS)),--show-logs)
