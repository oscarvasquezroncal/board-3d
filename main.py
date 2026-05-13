from __future__ import annotations

from neonboard.bootstrap import ENV_CONFIGURED
from neonboard.config import get_settings
from neonboard.interfaces.launcher.cli import main as launch
from neonboard.logging_setup import configure_logging


def main() -> None:
    assert ENV_CONFIGURED
    configure_logging(get_settings())
    launch()


if __name__ == "__main__":
    main()
