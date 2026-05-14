
#!/usr/bin/env python3
"""
Ring.com Orders - Sandfire Deletion Workflow: Automated SIM Ticket Creation
Date: 2026-03-15
Requester: seetraja
Batch: 3-15_batch (220 CTI Items, 443 DSOs)
"""

import csv
import json
import time
import os
import http.cookiejar
import requests
import logging
from datetime import datetime

# ============================================================
# CONFIGURATION - Update these values as needed
# ============================================================
SIM_API_ENDPOINT = "https://sim.amazon.com/api/v1/tickets"  # Update with actual SIM API endpoint
MIDWAY_COOKIE_FILE = os.path.expanduser("~/.midway/cookie")
CSV_FILE = "3-15_batch.csv"
LOG_FILE = f"sim_ticket_creation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
DELAY_BETWEEN_TICKETS = 2  # seconds between API calls to avoid rate limiting
DRY_RUN = False  # Set to False to actually create tickets

# ============================================================
# LOGGING SETUP
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============================================================
# TICKET TEMPLATE
# ============================================================
TICKET_TITLE = "Ring.com orders : Onboarding to Sandfire deletion workflow"
TICKET_SEVERITY = "SEV-4"
TICKET_STATUS = "Pending"
TICKET_REQUESTER = "seetraja"

def get_ticket_description(dso_ids):
    """Generate the ticket description with populated DSO IDs."""
    return f"""[Action Required] Automatic Onboarding to Ring Data Deletion Workflow

Why Am I Receiving This Notice?

You are listed as a Dataset Owner (DSO) in Amazon Privacy Services' (APS) Sandfire data deletion tool. We are writing to inform you about a new Sandfire workflow (called Ring Ordering) that Ring.com is implementing in collaboration with APS, targeting Amazon Retail DSOs. This workflow is scheduled for deployment by early April 2025.

Affected DSO(s): 
{dso_ids}

What Does This Mean for Me?

As a Retail Sandfire Dataset Owner, you will begin receiving deletion requests from this new workflow in addition to the existing Amazon Retail ACDD process. Ring will use Customer IDs from a Private Account Pool to request data deletion for Ring customers from the Amazon Retail platform, following the same pattern as Retail ACDD.

Do I Need to Take Action?

No action needed (majority of services): If your data deletion logic does not differentiate between account pools and can gracefully process deletion requests from Private Account Pools, or non-existing users, no action is required on your part.

Action needed (edge cases): If you believe that processing deletion requests from a Private Account Pool may cause adverse effects on your services, please submit an exclusion request using the form below. However, we do not generally anticipate issues, as the Amazon Fulfillment Network is account-pool agnostic in the majority of use cases.

→ Ring ACDD Exclusion Request Form

Why Is This Happening?

Ring.com is integrating with the Unified Ordering Pipeline to process online orders through the Amazon Fulfillment Network. While Ring customers use the same Amazon Retail marketplace, they are not connected to any existing Amazon accounts and belong to a separate customer base.

This new workflow provides granular data deletion capabilities, allowing Ring customers to remove their Ring.com ordering data without any impact on existing Amazon accounts.

This onboarding is legally required for Ring to provide services in the EU and enhances privacy compliance in response to evolving regulatory expectations for more granular data control.

Important: This new workflow is not a replacement for the existing Amazon Account Closure Data Deletion (ACDD) workflow, which will continue to trigger when customers close their Amazon accounts.

Need Help or Have Questions?

Please reach out to us at [ring-acdd-support@amazon.com](mailto:ring-acdd-support@amazon.com) if you:

- Believe you were identified by mistake
- Anticipate issues with processing Customer IDs from the Private Account Pool
- Have any other questions or concerns

We are happy to help. Please note that due to the high number of affected DSOs (450+), responses to non-urgent inquiries may be delayed."""


def load_midway_cookies():
    """Load Midway cookies from the cookie file."""
    cookie_jar = http.cookiejar.MozillaCookieJar(MIDWAY_COOKIE_FILE)
    cookie_jar.load(ignore_discard=True, ignore_expires=True)
    session = requests.Session()
    session.cookies = cookie_jar
    return session


def create_sim_ticket(session, row_num, cti_category, cti_type, cti_item, dso_ids):
    """Create a single SIM ticket via API."""

    description = get_ticket_description(dso_ids)

    payload = {
        "title": TICKET_TITLE,
        "severity": TICKET_SEVERITY,
        "status": TICKET_STATUS,
        "requester": TICKET_REQUESTER,
        "description": description,
        "cti": {
            "category": cti_category,
            "type": cti_type,
            "item": cti_item
        }
    }

    if DRY_RUN:
        logger.info(f"[DRY RUN] Row {row_num}: Would create ticket for CTI: {cti_category}/{cti_type}/{cti_item} | DSOs: {dso_ids[:80]}...")
        return {"status": "dry_run", "row": row_num}

    try:
        headers = {
            "Content-Type": "application/json",
        }

        response = session.post(
            SIM_API_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code in [200, 201]:
            ticket_data = response.json()
            ticket_id = ticket_data.get("ticket_id", "unknown")
            logger.info(f"✓ Row {row_num}: Created ticket {ticket_id} for CTI: {cti_category}/{cti_type}/{cti_item}")
            return {"status": "success", "ticket_id": ticket_id, "row": row_num}
        else:
            logger.error(f"✗ Row {row_num}: Failed (HTTP {response.status_code}) for CTI: {cti_category}/{cti_type}/{cti_item} | Response: {response.text[:200]}")
            return {"status": "failed", "error": response.text[:200], "row": row_num}

    except requests.exceptions.Timeout:
        logger.error(f"✗ Row {row_num}: Timeout for CTI: {cti_category}/{cti_type}/{cti_item}")
        return {"status": "timeout", "row": row_num}
    except Exception as e:
        logger.error(f"✗ Row {row_num}: Exception for CTI: {cti_category}/{cti_type}/{cti_item} | Error: {str(e)}")
        return {"status": "error", "error": str(e), "row": row_num}


def main():
    """Main function to process CSV and create tickets."""

    logger.info("=" * 70)
    logger.info("Ring.com Orders - Sandfire Deletion Workflow: Ticket Creation")
    logger.info(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"DRY RUN: {DRY_RUN}")
    logger.info(f"CSV File: {CSV_FILE}")
    logger.info("=" * 70)

    # Load Midway session
    try:
        session = load_midway_cookies()
        logger.info(f"Loaded Midway cookies from {MIDWAY_COOKIE_FILE}")
    except Exception as e:
        logger.error(f"Failed to load Midway cookies: {e}")
        logger.error("Run 'mwinit' to refresh your Midway credentials")
        return

    # Read CSV
    rows = []
    with open(CSV_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    total_rows = len(rows)
    logger.info(f"Loaded {total_rows} rows from CSV")

    # Track results
    results = {
        "success": 0,
        "failed": 0,
        "timeout": 0,
        "error": 0,
        "dry_run": 0
    }
    failed_rows = []

    # Process each row
    for i, row in enumerate(rows, 1):
        cti_category = row.get('CTI Category', '')
        cti_type = row.get('CTI Type', '')
        cti_item = row.get('CTI Item', '')
        dso_ids = row.get('DSO ID(s)', '')

        logger.info(f"Processing row {i}/{total_rows}...")

        result = create_sim_ticket(session, i, cti_category, cti_type, cti_item, dso_ids)
        results[result["status"]] += 1

        if result["status"] in ["failed", "timeout", "error"]:
            failed_rows.append(result)

        # Delay between API calls
        if not DRY_RUN and i < total_rows:
            time.sleep(DELAY_BETWEEN_TICKETS)

    # Summary
    logger.info("")
    logger.info("=" * 70)
    logger.info("EXECUTION SUMMARY")
    logger.info("=" * 70)
    logger.info(f"Total rows processed: {total_rows}")
    logger.info(f"Successful:           {results['success']}")
    logger.info(f"Failed:               {results['failed']}")
    logger.info(f"Timeout:              {results['timeout']}")
    logger.info(f"Errors:               {results['error']}")
    logger.info(f"Dry Run:              {results['dry_run']}")
    logger.info(f"Log file:             {LOG_FILE}")

    if failed_rows:
        logger.info("")
        logger.info("FAILED ROWS (retry these manually):")
        for fr in failed_rows:
            logger.info(f"  Row {fr['row']}: {fr.get('error', 'unknown error')}")

    logger.info("")
    logger.info(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 70)


if __name__ == "__main__":
    main()

