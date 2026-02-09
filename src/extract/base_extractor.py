"""Abstract base class for all data extractors."""

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd


class BaseExtractor(ABC):
    """Base interface that every extractor must implement.

    Subclasses define *how* to pull raw data from a specific source
    (REST API, CSV file, database, etc.) while the pipeline interacts
    only with this interface.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    # ------------------------------------------------------------------
    # Public contract
    # ------------------------------------------------------------------

    @abstractmethod
    def extract(self, **kwargs: Any) -> pd.DataFrame:
        """Extract raw data and return it as a DataFrame.

        Returns
        -------
        pd.DataFrame
            Raw, unprocessed data ready for the transform stage.
        """

    @abstractmethod
    def validate_source(self) -> bool:
        """Check that the data source is reachable / readable.

        Returns
        -------
        bool
            ``True`` if the source is accessible, ``False`` otherwise.
        """

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"
