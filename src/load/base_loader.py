"""Abstract base class for all data loaders."""

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd


class BaseLoader(ABC):
    """Interface that every loader must implement.

    Subclasses define *how* to persist a DataFrame (SQLite, CSV, S3, …)
    while the pipeline interacts only with this contract.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def load(self, df: pd.DataFrame, **kwargs: Any) -> int:
        """Persist *df* and return the number of rows written.

        Returns
        -------
        int
            Count of rows successfully written.
        """

    @abstractmethod
    def validate_target(self) -> bool:
        """Verify the target destination is accessible.

        Returns
        -------
        bool
            ``True`` if the target is ready to receive data.
        """

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"
