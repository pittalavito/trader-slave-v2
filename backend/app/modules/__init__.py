"""Business logic, split by area.

Every area has the same shape: one models/ folder with all its data (requests, responses, tables, enums...),
controllers (API endpoints and queued jobs), services (logic) and repositories (queries). A subfolder exists only
from 3 files up: a small area keeps its controller, service and repository files directly in the area folder.
See docs/sviluppo/regole-codice.md.
"""
