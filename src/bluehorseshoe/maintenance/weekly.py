"""
Maintenance utilities for updating symbols, history, and retraining models.
"""
import argparse
import logging
from tqdm import tqdm  # You might need to pip install tqdm
from requests.exceptions import RequestException
from pymongo.errors import PyMongoError

# Import our internal modules
from bluehorseshoe.analysis.ml_overlay import MLOverlayTrainer
from bluehorseshoe.core.symbol_repository import get_symbols, upsert_overview
from bluehorseshoe.core import symbols
from bluehorseshoe.core.container import create_app_container

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("maintenance.log"),
        logging.StreamHandler()
    ]
)

def update_symbol_universe(database):
    """
    Step 1: Get the latest list of active symbols from Alpha Vantage.

    Args:
        database: MongoDB database instance.
    """
    print("\n--- STEP 1: Updating Symbol Universe ---")
    try:
        result = symbols.refresh_symbols(database=database)
        status = result.get("status")
        count = result.get("count", 0)

        if status == "ok":
            logging.info("Symbol universe updated. Processed %s symbols. Database changes: %s", result.get('symbol_count'), count)
            print(f"✅ Success. {count} symbol records created/updated.")
        else:
            logging.warning("Symbol update returned status: %s", status)
            print(f"⚠️ Warning: Status {status}")

    except (RequestException, PyMongoError, RuntimeError) as e:
        logging.error("Failed to update symbol universe: %s", e)
        print(f"❌ Error: {e}")

def update_history_batch(database, limit: int = 0, recent_only: bool = True, store=None):
    """
    Step 2: Loop through symbols in DB and update their price history.

    Args:
        database: MongoDB database instance.
        limit: Max number of symbols to update (0 for all).
        recent_only: If True, fetches 'compact' data (faster, less data).
        store: DuckDBStore instance for OHLCV storage.
    """
    print(f"\n--- STEP 2: Updating Price History (Recent Only: {recent_only}) ---")

    # 1. Get all symbols from Mongo
    all_symbols = get_symbols(database=database)

    if limit > 0:
        all_symbols = all_symbols[:limit]
        print(f"Limit applied: Updating first {limit} symbols only.")

    print(f"Found {len(all_symbols)} symbols in database. Starting batch update...")

    # Dynamic rate limit logging
    current_cps = getattr(symbols, 'CPS', 'Unknown')
    print(f"Note: Rate limiting is active ({current_cps} calls/sec). This may take a while.")

    success_count = 0
    error_count = 0

    # tqdm provides a nice progress bar
    pbar = tqdm(all_symbols, unit="ticker")

    for sym_doc in pbar:
        ticker = sym_doc.get("symbol")
        pbar.set_description(f"Processing {ticker}")

        try:
            # This function already has the @limits decorator for rate limiting
            symbols.refresh_historical_for_symbol(ticker, recent=recent_only, database=database, store=store)
            success_count += 1

        except (RequestException, PyMongoError, RuntimeError, ValueError) as e:
            error_count += 1
            logging.error("Failed to update %s: %s", ticker, str(e))
            # Don't crash the whole batch on one failure
            continue

    print("\n✅ Batch Complete.")
    print(f"Success: {success_count}")
    print(f"Errors:  {error_count}")

def update_overviews_batch(database, limit: int = 0):
    """
    Step 3: Update company overview data for symbols in DB.

    Args:
        database: MongoDB database instance.
        limit: Max number of symbols to update (0 for all).
    """
    print("\n--- STEP 3: Updating Company Overviews ---")
    all_symbols = get_symbols(database=database)
    if limit > 0:
        all_symbols = all_symbols[:limit]

    print(f"Found {len(all_symbols)} symbols. Starting overview update...")
    success_count = 0
    error_count = 0
    pbar = tqdm(all_symbols, unit="ticker")

    for sym_doc in pbar:
        ticker = sym_doc.get("symbol")
        pbar.set_description(f"Processing {ticker}")
        try:
            overview = symbols.fetch_overview_from_net(ticker)
            if overview:
                upsert_overview(ticker, overview, database=database)
                success_count += 1
        except (RequestException, PyMongoError, RuntimeError) as e:
            error_count += 1
            logging.error("Failed to update overview for %s: %s", ticker, str(e))
            continue

    print(f"\n✅ Overviews Complete. Success: {success_count}, Errors: {error_count}")

def update_news_batch(database, limit: int = 0):
    """
    Step 4: Update news sentiment data for symbols in DB.

    Args:
        database: MongoDB database instance.
        limit: Max number of symbols to update (0 for all).
    """
    print("\n--- STEP 4: Updating News Sentiment ---")
    all_symbols = get_symbols(database=database)
    if limit > 0:
        all_symbols = all_symbols[:limit]

    print(f"Found {len(all_symbols)} symbols. Starting news update...")
    success_count = 0
    error_count = 0
    pbar = tqdm(all_symbols, unit="ticker")

    for sym_doc in pbar:
        ticker = sym_doc.get("symbol")
        pbar.set_description(f"Processing {ticker}")
        try:
            news = symbols.fetch_news_sentiment_from_net(ticker)
            if news:
                symbols.upsert_news_sentiment_to_mongo(ticker, news, database=database)
                success_count += 1
        except (RequestException, PyMongoError, RuntimeError) as e:
            error_count += 1
            logging.error("Failed to update news for %s: %s", ticker, str(e))
            continue

    print(f"\n✅ News Complete. Success: {success_count}, Errors: {error_count}")

def retrain_ml_models(database, limit: int = 10000):
    """
    Step 5: Retrain ML Overlay models using newly graded trades.

    Args:
        database: MongoDB database instance.
        limit: Max number of graded trades to use for training.
    """
    print("\n--- STEP 5: Retraining ML Models ---")
    try:
        trainer = MLOverlayTrainer(database=database)
        trainer.retrain_all(limit=limit)
        print("✅ Retraining Complete.")
    except Exception as e:  # pylint: disable=broad-exception-caught
        logging.error("Failed to retrain ML models: %s", e)
        print(f"❌ Error: {e}")

def main():
    """Main entry point for maintenance script."""
    parser = argparse.ArgumentParser(description="BlueHorseshoe Data Maintenance")

    parser.add_argument("--symbols", action="store_true", help="Update the list of active symbols from AlphaVantage")
    parser.add_argument("--history", action="store_true", help="Update OHLC price history for symbols in DB")
    parser.add_argument("--overviews", action="store_true", help="Update company overview data (Sector, Industry, etc.)")
    parser.add_argument("--news", action="store_true", help="Update news sentiment data")
    parser.add_argument("--retrain", action="store_true", help="Retrain ML models using graded trades")
    parser.add_argument("--full", action="store_true", help="Run symbols, history, overviews, news updates, and retrain models")
    parser.add_argument("--limit", type=int, default=0, help="Limit update to N symbols (for testing)")
    parser.add_argument("--deep", action="store_true", help="Fetch FULL history instead of compact (recent)")

    args = parser.parse_args()

    # Create container and get database
    container = create_app_container()
    database = container.get_database()

    try:
        if args.symbols or args.full:
            update_symbol_universe(database)

        if args.history or args.full:
            # Default to recent=True unless --deep is passed
            recent_mode = not args.deep
            store = container.get_historical_store()
            update_history_batch(database, limit=args.limit, recent_only=recent_mode, store=store)

        if args.overviews or args.full:
            update_overviews_batch(database, limit=args.limit)

        if args.news or args.full:
            update_news_batch(database, limit=args.limit)

        if args.retrain or args.full:
            # For ML training, 0 limit usually means "use a reasonable default" in prepare_training_data
            # We'll use 10000 as a default if limit is 0
            train_limit = args.limit if args.limit > 0 else 10000
            retrain_ml_models(database, limit=train_limit)

        if not (args.symbols or args.history or args.overviews or args.news or args.retrain or args.full):
            parser.print_help()
    finally:
        container.close()

if __name__ == "__main__":
    main()
