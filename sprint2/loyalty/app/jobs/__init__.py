from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class JobResult:
    job: str
    as_of: datetime
    details: dict

    def to_dict(self):
        return {"job": self.job, "as_of": self.as_of.isoformat(timespec="seconds"), **self.details}


class Job(ABC):
    name: str = ""

    @abstractmethod
    def run(self, as_of: datetime) -> JobResult:
        """Do the work as of the given moment. Must be safe to run twice."""