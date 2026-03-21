import pytest
import sys

from pytfi.cli import cli
# from pytfi.lib.exceptions import CliArrError
from unittest.mock import Mock, patch, call, mock_open
from pathlib import Path


@pytest.fixture
def mock_exit(monkeypatch):
    exit = Mock()
    monkeypatch.setattr(sys, "exit", exit)
    return exit


def test_cmd_version(monkeypatch, mock_exit):
    test_args = [
        "pytfi",
        "version",
    ]
    monkeypatch.setattr(sys, "argv", test_args)
    cli.main()
    mock_exit.assert_called_with(0)