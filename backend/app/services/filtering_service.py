from typing import List, Dict, Any, Tuple
from backend.app.schemas.workload import WorkloadInputRequest
from backend.app.core.logging import logger

class FilteringService:
    @staticmethod
    def filter_candidates(
        catalog: List[Dict[str, Any]],
        workload: WorkloadInputRequest,
        include_price: bool = True
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Filters the server catalog based on user workload preferences:
        - provider
        - region
        - min_ram_gb
        - max_price (when include_price=True)

        Returns: (eligible_servers, filtering_metadata)
        """
        total = len(catalog)
        candidates = catalog.copy()

        # Provider filter
        if workload.provider and workload.provider != "all":
            candidates = [s for s in candidates if s["provider"] == workload.provider]

        # Region filter (exact match unless 'all')
        if workload.region and workload.region != "all":
            candidates = [s for s in candidates if s["region"] == workload.region]

        # Min RAM filter
        if workload.min_ram_gb and workload.min_ram_gb > 0:
            candidates = [s for s in candidates if s["memory_gb"] >= workload.min_ram_gb]

        # Budget filter
        if include_price and workload.max_price and workload.max_price > 0:
            candidates = [s for s in candidates if s["monthly_price_inr"] <= workload.max_price]

        filtered_out = total - len(candidates)
        logger.info(f"Filtering complete: {len(candidates)} / {total} candidates eligible ({filtered_out} filtered out).")

        meta = {
            "total_candidates": total,
            "eligible_count": len(candidates),
            "filtered_out_count": filtered_out
        }

        return candidates, meta

filtering_service = FilteringService()
