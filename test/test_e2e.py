#!/usr/bin/env python3
"""
AI Search End-to-End Test Suite (Python Version)
================================================
A more comprehensive test suite that can be run with pytest.

Usage:
    # Run all tests
    pytest test/test_e2e.py -v
    
    # Run with specific markers
    pytest test/test_e2e.py -v -m "not slow"
    
    # Run against running services (skip setup)
    E2E_SKIP_SETUP=1 pytest test/test_e2e.py -v
"""

import os
import sys
import time
import json
import subprocess
import pytest
import requests
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# Configuration
API_URL = os.environ.get("E2E_API_URL", "http://localhost:8000")
GRAPHQL_URL = f"{API_URL}/graphql/"
CHANNEL_SLUG = "default-channel"
SKIP_SETUP = os.environ.get("E2E_SKIP_SETUP", "").lower() in ("1", "true", "yes")
SKIP_CLEANUP = os.environ.get("E2E_SKIP_CLEANUP", "").lower() in ("1", "true", "yes")


@dataclass
class GraphQLResponse:
    """Wrapper for GraphQL responses."""
    data: Optional[Dict[str, Any]]
    errors: Optional[List[Dict[str, Any]]]
    raw: Dict[str, Any]
    
    @property
    def has_errors(self) -> bool:
        return self.errors is not None and len(self.errors) > 0
    
    def get(self, path: str, default=None):
        """Get nested value using dot notation."""
        parts = path.split(".")
        value = self.data
        for part in parts:
            if value is None:
                return default
            if isinstance(value, dict):
                value = value.get(part)
            else:
                return default
        return value if value is not None else default


class GraphQLClient:
    """Simple GraphQL client for testing."""
    
    def __init__(self, url: str):
        self.url = url
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
        })
    
    def query(self, query: str, variables: Optional[Dict] = None) -> GraphQLResponse:
        """Execute a GraphQL query."""
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        
        response = self.session.post(self.url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        return GraphQLResponse(
            data=data.get("data"),
            errors=data.get("errors"),
            raw=data,
        )


class DockerCompose:
    """Helper for Docker Compose operations."""
    
    def __init__(self, project_root: str):
        self.project_root = project_root
        self._compose_cmd = self._detect_compose_command()
    
    def _detect_compose_command(self) -> List[str]:
        """Detect whether to use 'docker compose' or 'docker-compose'."""
        # Try 'docker compose' first (modern Docker)
        try:
            result = subprocess.run(
                ["docker", "compose", "version"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                return ["docker", "compose"]
        except FileNotFoundError:
            pass
        
        # Fall back to 'docker-compose' (legacy)
        try:
            result = subprocess.run(
                ["docker-compose", "version"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                return ["docker-compose"]
        except FileNotFoundError:
            pass
        
        # Default to modern syntax, will fail with helpful error if Docker not installed
        return ["docker", "compose"]
    
    def run(self, *args) -> subprocess.CompletedProcess:
        """Run docker-compose command."""
        cmd = self._compose_cmd + list(args)
        return subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True,
        )
    
    def exec(self, service: str, *cmd) -> subprocess.CompletedProcess:
        """Execute command in a service container."""
        return self.run("exec", "-T", service, *cmd)
    
    def up(self, *services, detach=True):
        """Start services."""
        args = ["up"]
        if detach:
            args.append("-d")
        args.extend(services)
        return self.run(*args)
    
    def down(self, volumes=False):
        """Stop services."""
        args = ["down"]
        if volumes:
            args.append("-v")
        return self.run(*args)
    
    def ps(self) -> str:
        """Get service status."""
        result = self.run("ps")
        return result.stdout


# Fixtures
@pytest.fixture(scope="session")
def docker():
    """Docker Compose helper."""
    return DockerCompose(PROJECT_ROOT)


@pytest.fixture(scope="session")
def graphql_client():
    """GraphQL client."""
    return GraphQLClient(GRAPHQL_URL)


@pytest.fixture(scope="session", autouse=True)
def setup_infrastructure(docker):
    """Setup test infrastructure."""
    if SKIP_SETUP:
        print("\nSkipping infrastructure setup (E2E_SKIP_SETUP=1)")
        yield
    else:
        print("\nSetting up infrastructure...")
        
        # Ensure clean start
        docker.down(volumes=True)
        
        # Start databases
        docker.up("db", "redis")
        time.sleep(10)  # Wait for databases
        
        # Start API and Celery
        docker.up("api", "celery")
        time.sleep(15)  # Wait for services
        
        # Run migrations
        docker.exec("api", "python", "manage.py", "migrate", "--no-input")
        
        # Seed data
        docker.exec("api", "python", "scripts/seed_data.py")
        
        # Wait for API to be ready
        for _ in range(30):
            try:
                response = requests.get(f"{API_URL}/graphql/", timeout=2)
                if response.status_code in (200, 400):
                    break
            except requests.RequestException:
                pass
            time.sleep(2)
        
        print("Infrastructure ready")
        yield
        
        if not SKIP_CLEANUP:
            print("\nCleaning up infrastructure...")
            docker.down(volumes=True)


# =============================================================================
# Health Check Tests
# =============================================================================

class TestHealthChecks:
    """Health check tests."""
    
    def test_graphql_endpoint_accessible(self):
        """GraphQL endpoint should be accessible."""
        response = requests.get(GRAPHQL_URL)
        assert response.status_code in (200, 400), f"Expected 200 or 400, got {response.status_code}"
    
    def test_redis_connection(self, docker):
        """Redis should be responding."""
        result = docker.exec("redis", "redis-cli", "ping")
        assert "PONG" in result.stdout, "Redis did not respond with PONG"
    
    def test_postgres_connection(self, docker):
        """PostgreSQL should be accessible."""
        result = docker.exec("db", "pg_isready", "-U", "saleor", "-d", "saleor_ai_search")
        assert result.returncode == 0, "PostgreSQL is not ready"
    
    def test_pgvector_extension(self, docker):
        """pgvector extension should be installed."""
        result = docker.exec(
            "db", "psql", "-U", "saleor", "-d", "saleor_ai_search",
            "-c", "SELECT extname FROM pg_extension WHERE extname = 'vector';"
        )
        assert "vector" in result.stdout, "pgvector extension not found"


# =============================================================================
# Data Tests
# =============================================================================

class TestDataLayer:
    """Data layer tests."""
    
    def test_channels_exist(self, graphql_client):
        """Should have at least one channel."""
        response = graphql_client.query("""
            query {
                channels {
                    name
                    slug
                    isActive
                }
            }
        """)
        
        assert not response.has_errors, f"GraphQL errors: {response.errors}"
        channels = response.get("channels")
        assert channels is not None, "No channels returned"
        assert len(channels) > 0, "No channels found"
        
        # Check default channel exists
        slugs = [c["slug"] for c in channels]
        assert "default-channel" in slugs, "Default channel not found"
    
    def test_products_exist(self, graphql_client):
        """Should have sample products."""
        response = graphql_client.query("""
            query {
                products(channel: "default-channel", first: 10) {
                    edges {
                        node {
                            id
                            name
                            description
                        }
                    }
                }
            }
        """)
        
        assert not response.has_errors, f"GraphQL errors: {response.errors}"
        edges = response.get("products.edges")
        assert edges is not None, "No products returned"
        assert len(edges) > 0, "No products found"
    
    def test_product_has_required_fields(self, graphql_client):
        """Products should have all required fields."""
        response = graphql_client.query("""
            query {
                products(channel: "default-channel", first: 1) {
                    edges {
                        node {
                            id
                            name
                            description
                            slug
                        }
                    }
                }
            }
        """)
        
        assert not response.has_errors
        product = response.get("products.edges")[0]["node"]
        
        assert product.get("id") is not None, "Product missing id"
        assert product.get("name") is not None, "Product missing name"
        assert product.get("slug") is not None, "Product missing slug"


# =============================================================================
# AI Search Tests
# =============================================================================

class TestAISearch:
    """AI Search functionality tests."""
    
    def test_basic_search(self, graphql_client):
        """Basic AI search should return results."""
        response = graphql_client.query("""
            query {
                aiSearch(
                    query: "shoes"
                    channel: "default-channel"
                    first: 5
                ) {
                    edges {
                        node {
                            product {
                                name
                            }
                            relevanceScore
                        }
                    }
                    totalCount
                    usedFallback
                }
            }
        """)
        
        assert not response.has_errors, f"GraphQL errors: {response.errors}"
        assert response.get("aiSearch") is not None, "aiSearch response is null"
        assert response.get("aiSearch.totalCount") is not None, "totalCount is null"
    
    def test_search_with_natural_language(self, graphql_client):
        """Should handle natural language queries."""
        queries = [
            "comfortable running shoes",
            "warm winter jacket",
            "red cotton t-shirt",
            "wireless noise canceling headphones",
        ]
        
        for query_text in queries:
            response = graphql_client.query(f"""
                query {{
                    aiSearch(
                        query: "{query_text}"
                        channel: "default-channel"
                        first: 3
                    ) {{
                        totalCount
                        usedFallback
                    }}
                }}
            """)
            
            assert not response.has_errors, f"Query '{query_text}' failed: {response.errors}"
    
    def test_search_returns_relevance_scores(self, graphql_client):
        """Search results should include relevance scores."""
        response = graphql_client.query("""
            query {
                aiSearch(
                    query: "jacket"
                    channel: "default-channel"
                    first: 5
                ) {
                    edges {
                        node {
                            relevanceScore
                        }
                    }
                }
            }
        """)
        
        assert not response.has_errors
        edges = response.get("aiSearch.edges") or []
        
        for edge in edges:
            score = edge["node"].get("relevanceScore")
            # Score can be null if using fallback
            if score is not None:
                assert 0 <= score <= 1, f"Relevance score {score} out of range"
    
    def test_search_intent_parsing(self, graphql_client):
        """Should parse search intent."""
        response = graphql_client.query("""
            query {
                aiSearch(
                    query: "comfortable shoes for running under 100 dollars"
                    channel: "default-channel"
                    first: 5
                ) {
                    parsedIntent {
                        keywords
                        intent
                        confidence
                    }
                }
            }
        """)
        
        assert not response.has_errors
        # parsedIntent may be null if AI is not configured
        intent = response.get("aiSearch.parsedIntent")
        if intent is not None:
            assert "keywords" in intent
    
    def test_empty_query_handled(self, graphql_client):
        """Empty query should be handled gracefully."""
        response = graphql_client.query("""
            query {
                aiSearch(
                    query: ""
                    channel: "default-channel"
                    first: 5
                ) {
                    totalCount
                }
            }
        """)
        
        # Should either return empty results or an error, but not crash
        assert response.raw is not None
    
    def test_special_characters_handled(self, graphql_client):
        """Special characters should be handled."""
        response = graphql_client.query("""
            query {
                aiSearch(
                    query: "test's query & more <script>"
                    channel: "default-channel"
                    first: 5
                ) {
                    totalCount
                }
            }
        """)
        
        # Should not crash
        assert response.raw is not None
    
    def test_invalid_channel_returns_error(self, graphql_client):
        """Invalid channel should return appropriate error."""
        response = graphql_client.query("""
            query {
                aiSearch(
                    query: "test"
                    channel: "nonexistent-channel-12345"
                    first: 5
                ) {
                    totalCount
                }
            }
        """)
        
        # Should return error or empty results
        assert response.has_errors or response.get("aiSearch.totalCount") == 0


# =============================================================================
# Embedding Tests
# =============================================================================

class TestEmbeddings:
    """Embedding functionality tests."""
    
    @pytest.mark.slow
    def test_embeddings_can_be_generated(self, docker):
        """Should be able to trigger embedding generation."""
        result = docker.exec(
            "api", "python", "-c",
            """
import django; django.setup()
from saleor.ai_search.tasks import batch_generate_embeddings_task
from saleor.product.models import Product
from saleor.channel.models import Channel
channel = Channel.objects.get(slug='default-channel')
product_ids = list(Product.objects.values_list('id', flat=True)[:3])
if product_ids:
    batch_generate_embeddings_task.delay(product_ids, channel.id)
    print('OK')
            """
        )
        
        # Task should be queued without error
        assert "Error" not in result.stderr, f"Error queuing embeddings: {result.stderr}"
    
    def test_embedding_model_exists(self, docker):
        """ProductEmbedding model should be accessible."""
        result = docker.exec(
            "api", "python", "-c",
            """
import django; django.setup()
from saleor.ai_search.models import ProductEmbedding
print(f'Model: {ProductEmbedding.__name__}')
            """
        )
        
        assert "ProductEmbedding" in result.stdout


# =============================================================================
# Integration Tests
# =============================================================================

class TestIntegration:
    """End-to-end integration tests."""
    
    def test_full_search_flow(self, graphql_client):
        """Test complete search flow."""
        # 1. Get available products
        products_response = graphql_client.query("""
            query {
                products(channel: "default-channel", first: 5) {
                    edges {
                        node {
                            name
                        }
                    }
                }
            }
        """)
        
        assert not products_response.has_errors
        products = products_response.get("products.edges") or []
        assert len(products) > 0, "No products available for testing"
        
        # 2. Search for a product by name
        product_name = products[0]["node"]["name"]
        search_term = product_name.split()[0]  # First word of product name
        
        search_response = graphql_client.query(f"""
            query {{
                aiSearch(
                    query: "{search_term}"
                    channel: "default-channel"
                    first: 10
                ) {{
                    edges {{
                        node {{
                            product {{
                                name
                            }}
                        }}
                    }}
                    totalCount
                }}
            }}
        """)
        
        assert not search_response.has_errors
        assert search_response.get("aiSearch") is not None


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
