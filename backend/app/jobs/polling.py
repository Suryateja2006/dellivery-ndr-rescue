"""Background polling job for NDR events."""

import logging
from app.database import AsyncSessionLocal
from app.services.tms_client import get_tms_client
from app.services.ndr_processor import is_ndr_processed, process_ndr_event

logger = logging.getLogger(__name__)


async def poll_ndr_events():
    """
    Poll TMS for NDR events (fallback for missed webhooks).
    
    Runs every 5 minutes by default.
    Rate limit budget: 25 pages × 50 items = 1,250 NDRs per poll (25 requests)
    """
    logger.info("Polling job started")
    
    try:
        async with AsyncSessionLocal() as db:
            tms = get_tms_client()
            page = 1
            max_pages = 25  # Rate limit budget
            processed_count = 0
            skipped_count = 0
            
            while page <= max_pages:
                try:
                    # Fetch NDR events
                    response = await tms.get_ndr_events(page=page, per_page=50)
                    ndrs = response.get("data", [])
                    
                    if not ndrs:
                        logger.info(f"No more NDRs at page {page}, stopping")
                        break
                    
                    # Process each NDR
                    all_processed = True
                    for ndr in ndrs:
                        ndr_id = ndr.get("ndr_id")
                        
                        if not ndr_id:
                            logger.warning("NDR missing ndr_id, skipping")
                            continue
                        
                        # Check if already processed
                        if await is_ndr_processed(ndr_id, db):
                            skipped_count += 1
                            continue
                        
                        # Found unprocessed NDR
                        all_processed = False
                        
                        # Add source tag
                        ndr["source"] = "polling"
                        
                        # Process NDR
                        result = await process_ndr_event(ndr, db)
                        
                        if result["status"] == "processed":
                            processed_count += 1
                            logger.info(f"Processed NDR {ndr_id} from polling")
                        elif result["status"] == "opted_out":
                            skipped_count += 1
                        else:
                            logger.warning(f"Failed to process NDR {ndr_id}: {result}")
                    
                    # Early termination optimization
                    if all_processed:
                        logger.info(f"All NDRs on page {page} already processed, stopping early")
                        break
                    
                    page += 1
                    
                except Exception as e:
                    logger.error(f"Error processing page {page}: {e}", exc_info=True)
                    # Continue to next page despite error
                    page += 1
            
            logger.info(f"Polling job complete: processed={processed_count}, skipped={skipped_count}, pages={page-1}")
            
    except Exception as e:
        logger.error(f"Polling job failed: {e}", exc_info=True)
