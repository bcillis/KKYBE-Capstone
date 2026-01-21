"""Cloud cost calculation and simulation."""

from typing import Dict, Any, Optional
from dataclasses import dataclass


# Default pricing for different cloud providers (prices subject to change)
# All costs in USD - verify with current cloud provider pricing

AZURE_PRICING = {
    'storage_per_gb_month': 0.0184,  # Hot tier
    'put_request_per_10k': 0.065,
    'get_request_per_10k': 0.0044,
    'list_request_per_10k': 0.065,
    'data_transfer_per_gb': 0.087,  # First 10 TB/month
}

AWS_S3_PRICING = {
    'storage_per_gb_month': 0.023,  # Standard storage
    'put_request_per_1k': 0.005,
    'get_request_per_1k': 0.0004,
    'list_request_per_1k': 0.005,
    'data_transfer_per_gb': 0.09,  # First 10 TB/month
}

GCP_PRICING = {
    'storage_per_gb_month': 0.020,  # Standard storage
    'put_request_per_10k': 0.05,
    'get_request_per_10k': 0.004,
    'list_request_per_10k': 0.05,
    'data_transfer_per_gb': 0.12,  # Internet egress
}


@dataclass
class CostBreakdown:
    """Detailed cost breakdown."""
    storage_cost: float
    put_request_cost: float
    get_request_cost: float
    list_request_cost: float
    data_transfer_cost: float
    total_cost: float
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            'storage_cost': self.storage_cost,
            'put_request_cost': self.put_request_cost,
            'get_request_cost': self.get_request_cost,
            'list_request_cost': self.list_request_cost,
            'data_transfer_cost': self.data_transfer_cost,
            'total_cost': self.total_cost
        }


class CostCalculator:
    """Calculate estimated cloud storage costs."""
    
    def __init__(self, cloud_provider: str = "azure", region: str = "us-east-1",
                 custom_pricing: Optional[Dict[str, float]] = None):
        """
        Initialize cost calculator.
        
        Args:
            cloud_provider: Cloud provider (azure, aws, gcp)
            region: Cloud region (affects pricing)
            custom_pricing: Optional custom pricing to override defaults
        """
        self.cloud_provider = cloud_provider.lower()
        self.region = region
        
        # Load default pricing based on provider
        if self.cloud_provider == "azure":
            self.pricing = AZURE_PRICING.copy()
        elif self.cloud_provider == "aws":
            self.pricing = AWS_S3_PRICING.copy()
        elif self.cloud_provider == "gcp":
            self.pricing = GCP_PRICING.copy()
        else:
            raise ValueError(f"Unsupported cloud provider: {cloud_provider}")
        
        # Override with custom pricing if provided
        if custom_pricing:
            self.pricing.update(custom_pricing)
    
    def calculate_storage_cost(self, total_bytes: int, duration_days: float = 30) -> float:
        """
        Calculate storage cost.
        
        Args:
            total_bytes: Total bytes stored
            duration_days: Duration in days (default 30 for monthly)
        
        Returns:
            Storage cost in USD
        """
        gb = total_bytes / (1024 ** 3)
        monthly_cost = gb * self.pricing['storage_per_gb_month']
        
        # Prorate for duration
        cost = monthly_cost * (duration_days / 30)
        return cost
    
    def calculate_request_cost(self, put_count: int = 0, get_count: int = 0, 
                              list_count: int = 0) -> Dict[str, float]:
        """
        Calculate request costs.
        
        Args:
            put_count: Number of PUT/POST requests
            get_count: Number of GET requests
            list_count: Number of LIST requests
        
        Returns:
            Dictionary with breakdown of request costs
        """
        costs = {}
        
        if self.cloud_provider == "aws":
            # AWS charges per 1000 requests
            costs['put'] = (put_count / 1000) * self.pricing['put_request_per_1k']
            costs['get'] = (get_count / 1000) * self.pricing['get_request_per_1k']
            costs['list'] = (list_count / 1000) * self.pricing['list_request_per_1k']
        else:
            # Azure and GCP charge per 10000 requests
            costs['put'] = (put_count / 10000) * self.pricing['put_request_per_10k']
            costs['get'] = (get_count / 10000) * self.pricing['get_request_per_10k']
            costs['list'] = (list_count / 10000) * self.pricing['list_request_per_10k']
        
        return costs
    
    def calculate_data_transfer_cost(self, bytes_transferred: int) -> float:
        """
        Calculate data transfer (egress) cost.
        
        Args:
            bytes_transferred: Bytes transferred out
        
        Returns:
            Data transfer cost in USD
        """
        gb = bytes_transferred / (1024 ** 3)
        return gb * self.pricing['data_transfer_per_gb']
    
    def calculate_total_cost(self, storage_bytes: int, put_count: int, get_count: int,
                            list_count: int, data_transfer_bytes: int,
                            duration_days: float = 30) -> CostBreakdown:
        """
        Calculate total cost with breakdown.
        
        Args:
            storage_bytes: Total bytes stored
            put_count: Number of PUT requests
            get_count: Number of GET requests
            list_count: Number of LIST requests
            data_transfer_bytes: Bytes transferred out
            duration_days: Duration in days
        
        Returns:
            CostBreakdown object with detailed cost information
        """
        storage_cost = self.calculate_storage_cost(storage_bytes, duration_days)
        request_costs = self.calculate_request_cost(put_count, get_count, list_count)
        transfer_cost = self.calculate_data_transfer_cost(data_transfer_bytes)
        
        total = (storage_cost + 
                sum(request_costs.values()) + 
                transfer_cost)
        
        return CostBreakdown(
            storage_cost=storage_cost,
            put_request_cost=request_costs['put'],
            get_request_cost=request_costs['get'],
            list_request_cost=request_costs['list'],
            data_transfer_cost=transfer_cost,
            total_cost=total
        )
    
    def estimate_from_metrics(self, metrics: Dict[str, Any], 
                             test_duration_seconds: int) -> CostBreakdown:
        """
        Estimate costs from collected metrics.
        
        Args:
            metrics: Metrics dictionary from MetricsCollector
            test_duration_seconds: Duration of the test in seconds
        
        Returns:
            CostBreakdown with estimated costs
        """
        # Extract metrics
        remote_storage = metrics.get('remote_storage', {})
        throughput = metrics.get('throughput', {})
        
        # Estimate storage (assume average retention)
        produce_throughput = throughput.get('produce', {})
        total_bytes_produced = produce_throughput.get('total_bytes', 0)
        
        # Assume 50% of data goes to remote storage on average
        storage_bytes = total_bytes_produced * 0.5
        
        # Request counts
        segment_copies = remote_storage.get('segment_copies', 0)
        segment_fetches = remote_storage.get('segment_fetches', 0)
        
        # Estimate LIST operations (roughly 1 per fetch)
        list_count = segment_fetches
        
        # Data transfer is based on fetches
        consume_throughput = throughput.get('consume', {})
        data_transfer_bytes = consume_throughput.get('total_bytes', 0)
        
        # Calculate for test duration, then extrapolate to monthly
        duration_days = test_duration_seconds / 86400
        
        return self.calculate_total_cost(
            storage_bytes=storage_bytes,
            put_count=segment_copies,
            get_count=segment_fetches,
            list_count=list_count,
            data_transfer_bytes=data_transfer_bytes,
            duration_days=duration_days
        )
    
    def project_monthly_cost(self, cost_breakdown: CostBreakdown, 
                           test_duration_seconds: int) -> CostBreakdown:
        """
        Project test costs to monthly estimates.
        
        Args:
            cost_breakdown: Cost from test period
            test_duration_seconds: Duration of test in seconds
        
        Returns:
            Projected monthly cost breakdown
        """
        # Calculate scaling factor
        seconds_per_month = 30 * 24 * 3600
        scale_factor = seconds_per_month / test_duration_seconds
        
        return CostBreakdown(
            storage_cost=cost_breakdown.storage_cost,  # Storage is already monthly
            put_request_cost=cost_breakdown.put_request_cost * scale_factor,
            get_request_cost=cost_breakdown.get_request_cost * scale_factor,
            list_request_cost=cost_breakdown.list_request_cost * scale_factor,
            data_transfer_cost=cost_breakdown.data_transfer_cost * scale_factor,
            total_cost=(cost_breakdown.storage_cost + 
                       (cost_breakdown.put_request_cost + 
                        cost_breakdown.get_request_cost + 
                        cost_breakdown.list_request_cost + 
                        cost_breakdown.data_transfer_cost) * scale_factor)
        )
