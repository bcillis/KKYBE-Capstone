"""Tests for cost calculation."""

import pytest
from kafka_remote_tester.metrics.cost_calculator import (
    CostCalculator, CostBreakdown, AZURE_PRICING, AWS_S3_PRICING, GCP_PRICING
)


def test_cost_calculator_azure():
    """Test CostCalculator with Azure pricing."""
    calc = CostCalculator(cloud_provider="azure")
    
    assert calc.cloud_provider == "azure"
    assert calc.pricing == AZURE_PRICING


def test_cost_calculator_aws():
    """Test CostCalculator with AWS pricing."""
    calc = CostCalculator(cloud_provider="aws")
    
    assert calc.cloud_provider == "aws"
    assert calc.pricing == AWS_S3_PRICING


def test_cost_calculator_gcp():
    """Test CostCalculator with GCP pricing."""
    calc = CostCalculator(cloud_provider="gcp")
    
    assert calc.cloud_provider == "gcp"
    assert calc.pricing == GCP_PRICING


def test_cost_calculator_invalid_provider():
    """Test CostCalculator with invalid provider."""
    with pytest.raises(ValueError):
        CostCalculator(cloud_provider="invalid")


def test_calculate_storage_cost():
    """Test storage cost calculation."""
    calc = CostCalculator(cloud_provider="azure")
    
    # 100 GB for 30 days
    cost = calc.calculate_storage_cost(100 * 1024**3, duration_days=30)
    expected = 100 * AZURE_PRICING['storage_per_gb_month']
    
    assert cost == pytest.approx(expected, rel=0.01)


def test_calculate_storage_cost_prorated():
    """Test prorated storage cost calculation."""
    calc = CostCalculator(cloud_provider="azure")
    
    # 100 GB for 15 days (half month)
    cost = calc.calculate_storage_cost(100 * 1024**3, duration_days=15)
    expected = 100 * AZURE_PRICING['storage_per_gb_month'] * 0.5
    
    assert cost == pytest.approx(expected, rel=0.01)


def test_calculate_request_cost_azure():
    """Test Azure request cost calculation."""
    calc = CostCalculator(cloud_provider="azure")
    
    costs = calc.calculate_request_cost(
        put_count=10000,
        get_count=50000,
        list_count=1000
    )
    
    assert 'put' in costs
    assert 'get' in costs
    assert 'list' in costs
    assert costs['put'] > 0
    assert costs['get'] > 0


def test_calculate_request_cost_aws():
    """Test AWS request cost calculation."""
    calc = CostCalculator(cloud_provider="aws")
    
    costs = calc.calculate_request_cost(
        put_count=10000,
        get_count=50000,
        list_count=1000
    )
    
    # AWS charges per 1000 requests
    expected_put = 10 * AWS_S3_PRICING['put_request_per_1k']
    
    assert costs['put'] == pytest.approx(expected_put, rel=0.01)


def test_calculate_data_transfer_cost():
    """Test data transfer cost calculation."""
    calc = CostCalculator(cloud_provider="azure")
    
    # 50 GB transfer
    cost = calc.calculate_data_transfer_cost(50 * 1024**3)
    expected = 50 * AZURE_PRICING['data_transfer_per_gb']
    
    assert cost == pytest.approx(expected, rel=0.01)


def test_calculate_total_cost():
    """Test total cost calculation."""
    calc = CostCalculator(cloud_provider="azure")
    
    breakdown = calc.calculate_total_cost(
        storage_bytes=100 * 1024**3,  # 100 GB
        put_count=10000,
        get_count=50000,
        list_count=1000,
        data_transfer_bytes=50 * 1024**3,  # 50 GB
        duration_days=30
    )
    
    assert isinstance(breakdown, CostBreakdown)
    assert breakdown.storage_cost > 0
    assert breakdown.put_request_cost > 0
    assert breakdown.get_request_cost > 0
    assert breakdown.list_request_cost > 0
    assert breakdown.data_transfer_cost > 0
    assert breakdown.total_cost > 0
    
    # Total should be sum of all components
    expected_total = (
        breakdown.storage_cost +
        breakdown.put_request_cost +
        breakdown.get_request_cost +
        breakdown.list_request_cost +
        breakdown.data_transfer_cost
    )
    
    assert breakdown.total_cost == pytest.approx(expected_total, rel=0.01)


def test_cost_breakdown_to_dict():
    """Test CostBreakdown to_dict method."""
    breakdown = CostBreakdown(
        storage_cost=1.0,
        put_request_cost=0.1,
        get_request_cost=0.05,
        list_request_cost=0.02,
        data_transfer_cost=0.5,
        total_cost=1.67
    )
    
    data = breakdown.to_dict()
    
    assert data['storage_cost'] == 1.0
    assert data['put_request_cost'] == 0.1
    assert data['total_cost'] == 1.67


def test_estimate_from_metrics():
    """Test cost estimation from metrics."""
    calc = CostCalculator(cloud_provider="azure")
    
    # Mock metrics
    metrics = {
        'throughput': {
            'produce': {
                'total_operations': 10000,
                'total_bytes': 10 * 1024**3,  # 10 GB
            },
            'consume': {
                'total_operations': 8000,
                'total_bytes': 8 * 1024**3,  # 8 GB
            }
        },
        'remote_storage': {
            'segment_copies': 100,
            'segment_fetches': 200,
            'segment_deletes': 50
        }
    }
    
    breakdown = calc.estimate_from_metrics(metrics, test_duration_seconds=300)
    
    assert isinstance(breakdown, CostBreakdown)
    assert breakdown.total_cost > 0


def test_project_monthly_cost():
    """Test monthly cost projection."""
    calc = CostCalculator(cloud_provider="azure")
    
    # Cost from 1 hour test
    test_breakdown = CostBreakdown(
        storage_cost=0.1,
        put_request_cost=0.01,
        get_request_cost=0.005,
        list_request_cost=0.002,
        data_transfer_cost=0.05,
        total_cost=0.167
    )
    
    monthly = calc.project_monthly_cost(test_breakdown, test_duration_seconds=3600)
    
    # Storage cost should remain the same (already monthly)
    assert monthly.storage_cost == test_breakdown.storage_cost
    
    # Request costs should be scaled up (24 * 30 = 720x)
    assert monthly.put_request_cost > test_breakdown.put_request_cost
    assert monthly.total_cost > test_breakdown.total_cost


def test_custom_pricing():
    """Test custom pricing override."""
    custom_pricing = {
        'storage_per_gb_month': 0.05,
        'put_request_per_10k': 0.1
    }
    
    calc = CostCalculator(cloud_provider="azure", custom_pricing=custom_pricing)
    
    assert calc.pricing['storage_per_gb_month'] == 0.05
    assert calc.pricing['put_request_per_10k'] == 0.1
    # Other pricing should still be from defaults
    assert 'get_request_per_10k' in calc.pricing
