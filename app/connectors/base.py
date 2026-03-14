from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas import RawDocument


class BaseConnector(ABC):
    @abstractmethod
    def fetch(self) -> list[RawDocument]:
        raise NotImplementedError
