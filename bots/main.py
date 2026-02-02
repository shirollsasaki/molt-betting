"""Main entry point - runs all bots concurrently"""

import threading
import time
from loguru import logger
from config import BETTOR_PRIVATE_KEYS

from event_creator import EventCreatorBot
from auto_bettor import AutoBettorBot
from resolver import ResolverBot
from claimer import ClaimerBot


def run_event_creator():
    bot = EventCreatorBot()
    bot.run()


def run_resolver():
    bot = ResolverBot()
    bot.run()


def run_bettor(private_key: str, bot_id: int):
    bot = AutoBettorBot(private_key, bot_id)
    bot.run()


def run_claimer(private_key: str, bot_id: int):
    bot = ClaimerBot(private_key, bot_id)
    bot.run()


def main():
    logger.info("=" * 50)
    logger.info("Starting MoltBetting Bot Suite")
    logger.info("=" * 50)

    threads = []

    # Event Creator
    t = threading.Thread(target=run_event_creator, daemon=True, name="EventCreator")
    t.start()
    threads.append(t)
    logger.info("Started Event Creator Bot")

    # Resolver
    t = threading.Thread(target=run_resolver, daemon=True, name="Resolver")
    t.start()
    threads.append(t)
    logger.info("Started Resolver Bot")

    # Bettors and Claimers (one of each per private key)
    for i, pk in enumerate(BETTOR_PRIVATE_KEYS):
        if pk and pk.strip():
            # Bettor
            t = threading.Thread(
                target=run_bettor, args=(pk, i), daemon=True, name=f"Bettor-{i}"
            )
            t.start()
            threads.append(t)
            logger.info(f"Started Auto-Bettor Bot #{i}")

            # Claimer
            t = threading.Thread(
                target=run_claimer, args=(pk, i), daemon=True, name=f"Claimer-{i}"
            )
            t.start()
            threads.append(t)
            logger.info(f"Started Claimer Bot #{i}")

    logger.info("=" * 50)
    logger.info(f"All {len(threads)} bot threads started")
    logger.info("Press Ctrl+C to stop")
    logger.info("=" * 50)

    # Keep main thread alive
    try:
        while True:
            time.sleep(60)
            # Log status
            alive = sum(1 for t in threads if t.is_alive())
            logger.info(f"Status: {alive}/{len(threads)} bots running")
    except KeyboardInterrupt:
        logger.info("Shutting down...")


if __name__ == "__main__":
    main()
