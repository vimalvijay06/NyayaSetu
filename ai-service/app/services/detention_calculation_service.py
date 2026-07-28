from datetime import date, datetime
from typing import Dict, Any, Union, Optional

class DetentionCalculationService:
    """
    Deterministic calculation of raw and effective detention durations.
    Runs fully offline without cloud dependencies.
    """

    @staticmethod
    def calculate_detention(
        custody_start_date: Union[str, date],
        evaluation_date: Union[str, date],
        excluded_days: int = 0
    ) -> Dict[str, int]:
        """
        Computes raw and effective detention days after subtracting excluded delay.

        Args:
            custody_start_date: Start of custody (ISO string or date).
            evaluation_date: Date of evaluation (ISO string or date, defaults to today).
            excluded_days: Days of delay attributable to the accused.

        Returns:
            Dictionary with calculation results.
        """
        # Parse custody start date
        if isinstance(custody_start_date, str):
            start = date.fromisoformat(custody_start_date)
        elif isinstance(custody_start_date, (date, datetime)):
            start = custody_start_date
            if isinstance(start, datetime):
                start = start.date()
        else:
            raise ValueError("Invalid custody_start_date type")

        # Parse evaluation date
        if isinstance(evaluation_date, str):
            end = date.fromisoformat(evaluation_date)
        elif isinstance(evaluation_date, (date, datetime)):
            end = evaluation_date
            if isinstance(end, datetime):
                end = end.date()
        else:
            raise ValueError("Invalid evaluation_date type")

        if end < start:
            raise ValueError("evaluation_date cannot be earlier than custody_start_date")

        delta = end - start
        raw_days = delta.days
        effective_days = max(0, raw_days - excluded_days)

        return {
            "raw_detention_days": raw_days,
            "excluded_days": excluded_days,
            "effective_detention_days": effective_days
        }
