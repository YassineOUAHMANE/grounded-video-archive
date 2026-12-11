.PHONY: test run evaluate

test:
	python -m pytest

run:
	uvicorn grounded_video_archive.app:app --reload

evaluate:
	python -m grounded_video_archive.cli
