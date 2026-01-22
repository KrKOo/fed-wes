from app.logger import Logger

logger = Logger(__name__)


def main() -> None:
    logger.info("Hello, World!")


if __name__ == "__main__":
    main()
