"""
The text report sink: writes lines to a report file and echoes them to stdout.

Lives in core so analysis code can write to the report without importing
the reporting layer.
"""
import json
import logging
import os
from pathlib import Path
from threading import Lock
from typing import Optional, Union

from bh_common.paths import REPORT_DIR


class ReportWriter:
    """
    Request-scoped report writer (not a singleton).
    Manages writing to a report file with proper resource lifecycle.
    """

    def __init__(self, log_path: Union[str, Path]) -> None:
        """
        Initialize report writer with specified log path.

        Args:
            log_path: Path to the report file (can be str or Path object)
        """
        self._file = None
        self._write_lock = Lock()
        self.log_path = Path(log_path) if isinstance(log_path, str) else log_path
        self._initialize_file()

    def _initialize_file(self) -> None:
        """Initialize the log file with proper directory creation and error handling."""
        try:
            # Ensure log directory exists
            self.log_path.parent.mkdir(parents=True, exist_ok=True)

            # Open file with explicit newline handling
            self._file = open(  # pylint: disable=consider-using-with
                self.log_path,
                mode="w",
                encoding="utf-8",
                newline='\n',
                buffering=1  # Line buffering
            )
        except (OSError, IOError) as e:
            logging.error("Failed to initialize report file: %s", str(e))
            raise RuntimeError(f"Could not initialize report file: {e}") from e

    def write(self, content: Union[str, dict, list]) -> None:
        """
        Thread-safe method to write content to the report file and stdout.
        """
        if self._file is None:
            raise RuntimeError("Attempted to write to a closed report file")

        try:
            with self._write_lock:
                if isinstance(content, (dict, list)):
                    formatted_content = json.dumps(content, indent=4, ensure_ascii=False)
                else:
                    formatted_content = str(content)

                # Write to file
                self._file.write(formatted_content + '\n')
                self._file.flush()
                os.fsync(self._file.fileno())  # Ensure write to disk

                # Also print to console
                print(formatted_content)

        except (IOError, OSError) as e:
            logging.error("Failed to write to report file: %s", str(e))
            raise RuntimeError(f"Failed to write to report file: {e}") from e

    def close(self) -> None:
        """
        Safely close the report file with proper error handling.
        """
        if self._file is not None:
            try:
                self._file.flush()
                os.fsync(self._file.fileno())
                self._file.close()
            except (IOError, OSError) as e:
                logging.error("Error closing report file: %s", str(e))
            finally:
                self._file = None

    def __enter__(self) -> 'ReportWriter':
        """Enable context manager support."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Ensure proper cleanup when used as context manager."""
        self.close()

    def __del__(self) -> None:
        """Ensure file is closed when object is garbage collected."""
        self.close()

    @property
    def is_open(self) -> bool:
        """Check if the report file is currently open."""
        return self._file is not None and not self._file.closed


class ReportSingleton(ReportWriter):
    """
    DEPRECATED: Backward compatibility wrapper for ReportWriter.
    Maintains singleton behavior for legacy code.
    New code should use ReportWriter directly.
    """
    _instance: Optional['ReportSingleton'] = None
    _lock = Lock()

    def __new__(cls) -> 'ReportSingleton':
        with cls._lock:
            if cls._instance is None:
                # Create instance without calling __init__ yet
                instance = object.__new__(cls)
                cls._instance = instance
                cls._instance._initialized = False
            return cls._instance

    def __init__(self) -> None:
        with self._lock:
            if not getattr(self, '_initialized', False):
                # Call parent __init__ with default path
                super().__init__(log_path=REPORT_DIR / "report.txt")
                self._initialized = True

    def __enter__(self) -> 'ReportSingleton':
        """
        Override parent's __enter__ to reopen file if closed.
        This allows the singleton to be used multiple times as a context manager.
        """
        if self._file is None or self._file.closed:
            self._initialize_file()
        return self

    @classmethod
    def reset(cls) -> None:
        """
        Reset the singleton instance.
        """
        with cls._lock:
            if cls._instance is not None:
                cls._instance.close()
                cls._instance = None
