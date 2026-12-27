from multi_step_task_agent import __version__
from multi_step_task_agent.logging import configure_logging


def test_package_version_is_defined() -> None:
    assert __version__ == "0.1.0"


def test_logging_configuration_accepts_known_level() -> None:
    configure_logging("WARNING")
