"""Task model and list for the api-tasks unit."""
from dataclasses import dataclass


@dataclass
class Task:
    id: int
    title: str


def list_tasks():
    return [Task(1, "write the docs"), Task(2, "ship it")]
