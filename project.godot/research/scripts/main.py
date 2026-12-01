import argparse
import sys
from paths import ensure_dirs
from logging_setup import setup_logging

VERSION = "0.1.0"

def main():
    parser = argparse.ArgumentParser(
        description="VOYAGER Local Knowledge Harvester",
        epilog="Example: python main.py collect --category geography"
    )
    
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Collect command
    collect_parser = subparsers.add_parser("collect", help="Run a data collection")
    collect_parser.add_argument("--category", type=str, help="Specific category to collect (e.g., geography)")
    
    # Export command
    export_parser = subparsers.add_parser("export", help="Generate exports from the database")

    # Upgrade database command
    upgrade_parser = subparsers.add_parser("upgrade-database", help="Upgrade the research database schema")
    
    args = parser.parse_args()
    
    # Setup environment
    ensure_dirs()
    logger = setup_logging(verbose=args.verbose)
    
    if args.command == "collect":
        logger.info(f"Starting collection for category: {args.category or 'all'}")
        logger.warning("Collectors are not implemented yet (R4+).")
    elif args.command == "export":
        logger.info("Starting export generation...")
        logger.warning("Exporters are not implemented yet (R6+).")
    elif args.command == "upgrade-database":
        from research_db import upgrade_database, default_database_path
        db_path = default_database_path()
        logger.info("Upgrading database: %s", db_path)
        report = upgrade_database(db_path)
        if report.get("ok"):
            logger.info("Upgrade complete. Version: %s -> %s", report.get("pre_version"), report.get("post_version"))
            if report.get("backup_path"):
                logger.info("Backup: %s", report["backup_path"])
        else:
            logger.error("Upgrade failed: %s", report.get("error"))
    else:
        parser.print_help()

if __name__ == "__main__":
    main()