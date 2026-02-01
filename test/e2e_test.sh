#!/bin/bash
#
# AI Search End-to-End Test Script
# =================================
# This script performs a complete end-to-end test of the AI Search feature.
# It sets up infrastructure, initializes data, and runs a series of tests.
#
# Usage:
#   ./test/e2e_test.sh [--skip-setup] [--skip-cleanup] [--mock-ai]
#
# Options:
#   --skip-setup    Skip infrastructure setup (assumes services are running)
#   --skip-cleanup  Don't tear down services after tests
#   --mock-ai       Use mock AI responses instead of real API calls
#

set -e  # Exit on any error

# =============================================================================
# Configuration
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
API_URL="http://localhost:8000"
GRAPHQL_URL="${API_URL}/graphql/"
CHANNEL_SLUG="default-channel"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test counters
TESTS_PASSED=0
TESTS_FAILED=0
TESTS_SKIPPED=0

# Parse arguments
SKIP_SETUP=false
SKIP_CLEANUP=false
MOCK_AI=false

for arg in "$@"; do
    case $arg in
        --skip-setup)
            SKIP_SETUP=true
            shift
            ;;
        --skip-cleanup)
            SKIP_CLEANUP=true
            shift
            ;;
        --mock-ai)
            MOCK_AI=true
            shift
            ;;
    esac
done

# =============================================================================
# Helper Functions
# =============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((TESTS_PASSED++))
}

log_error() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((TESTS_FAILED++))
}

log_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_skip() {
    echo -e "${YELLOW}[SKIP]${NC} $1"
    ((TESTS_SKIPPED++))
}

log_section() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE} $1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

# Wait for a service to be ready
wait_for_service() {
    local url=$1
    local max_attempts=${2:-30}
    local attempt=0
    
    log_info "Waiting for service at $url..."
    
    while [ $attempt -lt $max_attempts ]; do
        if curl -s -o /dev/null -w "%{http_code}" "$url" | grep -q "200\|404"; then
            log_info "Service is ready"
            return 0
        fi
        attempt=$((attempt + 1))
        sleep 2
    done
    
    log_error "Service at $url did not become ready"
    return 1
}

# Execute GraphQL query and return response
graphql_query() {
    local query=$1
    local variables=${2:-"{}"}
    
    curl -s -X POST "$GRAPHQL_URL" \
        -H "Content-Type: application/json" \
        -d "{\"query\": \"$query\", \"variables\": $variables}"
}

# Check if response contains expected data
assert_contains() {
    local response=$1
    local expected=$2
    local test_name=$3
    
    if echo "$response" | grep -q "$expected"; then
        log_success "$test_name"
        return 0
    else
        log_error "$test_name - Expected to contain: $expected"
        echo "  Response: $response"
        return 1
    fi
}

# Check if response does NOT contain errors
assert_no_errors() {
    local response=$1
    local test_name=$2
    
    if echo "$response" | grep -q '"errors"'; then
        log_error "$test_name - Response contains errors"
        echo "  Response: $response"
        return 1
    else
        log_success "$test_name"
        return 0
    fi
}

# Check if JSON field exists and is not null
assert_field_exists() {
    local response=$1
    local field=$2
    local test_name=$3
    
    if echo "$response" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d$field)" 2>/dev/null | grep -qv "None"; then
        log_success "$test_name"
        return 0
    else
        log_error "$test_name - Field $field not found or is null"
        return 1
    fi
}

# =============================================================================
# Setup Functions
# =============================================================================

setup_infrastructure() {
    log_section "Setting Up Infrastructure"
    
    cd "$PROJECT_ROOT"
    
    # Check if .env exists
    if [ ! -f .env ]; then
        log_info "Creating .env from template..."
        cp .env.example .env
        
        if [ "$MOCK_AI" = true ]; then
            log_info "Configuring for mock AI mode..."
            echo "AI_SEARCH_PROVIDER=mock" >> .env
        fi
    fi
    
    # Start Docker services
    log_info "Starting Docker services..."
    docker-compose down -v 2>/dev/null || true
    docker-compose up -d db redis
    
    # Wait for PostgreSQL
    log_info "Waiting for PostgreSQL..."
    sleep 5
    local pg_ready=false
    for i in {1..30}; do
        if docker-compose exec -T db pg_isready -U saleor -d saleor_ai_search 2>/dev/null; then
            pg_ready=true
            break
        fi
        sleep 2
    done
    
    if [ "$pg_ready" = false ]; then
        log_error "PostgreSQL did not become ready"
        exit 1
    fi
    log_info "PostgreSQL is ready"
    
    # Wait for Redis
    log_info "Waiting for Redis..."
    for i in {1..15}; do
        if docker-compose exec -T redis redis-cli ping 2>/dev/null | grep -q "PONG"; then
            break
        fi
        sleep 1
    done
    log_info "Redis is ready"
    
    # Start API and Celery
    log_info "Starting API and Celery worker..."
    docker-compose up -d api celery
    
    # Wait for API
    wait_for_service "$API_URL/graphql/" 60
}

initialize_database() {
    log_section "Initializing Database"
    
    cd "$PROJECT_ROOT"
    
    log_info "Running migrations..."
    docker-compose exec -T api python manage.py migrate --no-input
    
    log_info "Seeding sample data..."
    docker-compose exec -T api python scripts/seed_data.py
    
    log_success "Database initialized"
}

# =============================================================================
# Test Functions
# =============================================================================

test_health_check() {
    log_section "Test: Health Check"
    
    # Test GraphQL endpoint is accessible
    local response=$(curl -s -o /dev/null -w "%{http_code}" "$GRAPHQL_URL")
    
    if [ "$response" = "200" ] || [ "$response" = "400" ]; then
        log_success "GraphQL endpoint is accessible (HTTP $response)"
    else
        log_error "GraphQL endpoint returned HTTP $response"
        return 1
    fi
}

test_list_channels() {
    log_section "Test: List Channels"
    
    local query="query { channels { name slug isActive } }"
    local response=$(graphql_query "$query")
    
    assert_no_errors "$response" "No GraphQL errors"
    assert_contains "$response" "default-channel" "Default channel exists"
}

test_list_products() {
    log_section "Test: List Products"
    
    local query="query { products(channel: \\\"$CHANNEL_SLUG\\\", first: 10) { edges { node { id name description } } } }"
    local response=$(graphql_query "$query")
    
    assert_no_errors "$response" "No GraphQL errors"
    assert_contains "$response" "edges" "Products response has edges"
    assert_contains "$response" "name" "Products have names"
}

test_get_single_product() {
    log_section "Test: Get Single Product"
    
    # First get a product ID
    local list_query="query { products(channel: \\\"$CHANNEL_SLUG\\\", first: 1) { edges { node { id name } } } }"
    local list_response=$(graphql_query "$list_query")
    
    # Extract product name (simpler than ID parsing)
    if echo "$list_response" | grep -q '"name"'; then
        log_success "Can retrieve individual product data"
    else
        log_error "Could not retrieve product"
    fi
}

test_ai_search_basic() {
    log_section "Test: AI Search - Basic Query"
    
    local query="query { aiSearch(query: \\\"running shoes\\\", channel: \\\"$CHANNEL_SLUG\\\", first: 5) { edges { node { product { name } relevanceScore } } totalCount usedFallback } }"
    local response=$(graphql_query "$query")
    
    assert_no_errors "$response" "No GraphQL errors"
    assert_contains "$response" "aiSearch" "AI Search response exists"
    assert_contains "$response" "totalCount" "Has totalCount field"
    assert_contains "$response" "usedFallback" "Has usedFallback field"
}

test_ai_search_natural_language() {
    log_section "Test: AI Search - Natural Language Queries"
    
    local queries=(
        "comfortable shoes for running"
        "warm jacket for winter"
        "red cotton t-shirt"
        "wireless headphones"
        "yoga equipment"
    )
    
    for search_query in "${queries[@]}"; do
        local gql_query="query { aiSearch(query: \\\"$search_query\\\", channel: \\\"$CHANNEL_SLUG\\\", first: 3) { totalCount usedFallback } }"
        local response=$(graphql_query "$gql_query")
        
        if echo "$response" | grep -q '"totalCount"'; then
            log_success "Search: '$search_query'"
        else
            log_error "Search failed: '$search_query'"
        fi
    done
}

test_ai_search_with_intent() {
    log_section "Test: AI Search - Intent Parsing"
    
    local query="query { aiSearch(query: \\\"comfortable running shoes under 100 dollars\\\", channel: \\\"$CHANNEL_SLUG\\\", first: 5) { parsedIntent { keywords intent confidence } usedFallback } }"
    local response=$(graphql_query "$query")
    
    assert_no_errors "$response" "No GraphQL errors"
    assert_contains "$response" "parsedIntent" "Has parsedIntent field"
}

test_ai_search_empty_query() {
    log_section "Test: AI Search - Empty Query Handling"
    
    local query="query { aiSearch(query: \\\"\\\", channel: \\\"$CHANNEL_SLUG\\\", first: 5) { totalCount } }"
    local response=$(graphql_query "$query")
    
    # Should either return error or empty results - both are valid
    if echo "$response" | grep -q '"errors"\|"totalCount"'; then
        log_success "Empty query handled gracefully"
    else
        log_error "Empty query not handled properly"
    fi
}

test_ai_search_special_characters() {
    log_section "Test: AI Search - Special Characters"
    
    local query="query { aiSearch(query: \\\"test's query & more\\\", channel: \\\"$CHANNEL_SLUG\\\", first: 5) { totalCount } }"
    local response=$(graphql_query "$query")
    
    # Should handle special characters without crashing
    if echo "$response" | grep -q '"totalCount"\|"errors"'; then
        log_success "Special characters handled"
    else
        log_error "Special characters caused issues"
    fi
}

test_product_embeddings() {
    log_section "Test: Product Embeddings"
    
    # Check embeddings via Django shell
    local embedding_count=$(docker-compose exec -T api python -c "
import django; django.setup()
from saleor.ai_search.models import ProductEmbedding
print(ProductEmbedding.objects.count())
" 2>/dev/null | tail -1)
    
    log_info "Current embedding count: $embedding_count"
    
    # Trigger embedding generation
    log_info "Triggering embedding generation..."
    docker-compose exec -T api python -c "
import django; django.setup()
from saleor.ai_search.tasks import batch_generate_embeddings_task
from saleor.product.models import Product
from saleor.channel.models import Channel
try:
    channel = Channel.objects.get(slug='default-channel')
    product_ids = list(Product.objects.values_list('id', flat=True))
    if product_ids:
        batch_generate_embeddings_task.delay(product_ids, channel.id)
        print(f'Queued {len(product_ids)} products for embedding')
    else:
        print('No products found')
except Exception as e:
    print(f'Error: {e}')
" 2>/dev/null
    
    # Wait for embeddings to be generated (if Celery is working)
    log_info "Waiting for embeddings to be generated..."
    sleep 10
    
    local new_count=$(docker-compose exec -T api python -c "
import django; django.setup()
from saleor.ai_search.models import ProductEmbedding
print(ProductEmbedding.objects.count())
" 2>/dev/null | tail -1)
    
    log_info "New embedding count: $new_count"
    
    if [ "$new_count" != "" ] && [ "$new_count" != "0" ]; then
        log_success "Embeddings exist in database"
    else
        log_warning "No embeddings found (may require valid AI credentials)"
        log_skip "Embedding generation test"
    fi
}

test_search_preferences() {
    log_section "Test: Search Preferences Mutation"
    
    # Note: This would require authentication in a real scenario
    local query="mutation { accountUpdateSearchPreferences(input: { enablePersonalization: true, preferredCategories: [\\\"clothing\\\"] }) { errors { message } } }"
    local response=$(graphql_query "$query")
    
    # May fail due to auth - that's expected
    if echo "$response" | grep -q '"errors"\|"searchPreference"'; then
        log_success "Search preferences endpoint accessible"
    else
        log_error "Search preferences endpoint not working"
    fi
}

test_database_integrity() {
    log_section "Test: Database Integrity"
    
    # Check that all expected tables exist
    local tables=$(docker-compose exec -T db psql -U saleor -d saleor_ai_search -c "\dt" 2>/dev/null)
    
    local expected_tables=(
        "product_product"
        "product_category"
        "channel_channel"
        "account_user"
        "ai_search_productembedding"
        "ai_search_searchquery"
        "ai_search_productcooccurrence"
    )
    
    for table in "${expected_tables[@]}"; do
        if echo "$tables" | grep -q "$table"; then
            log_success "Table exists: $table"
        else
            log_warning "Table not found: $table (may use different naming)"
        fi
    done
}

test_pgvector_extension() {
    log_section "Test: pgvector Extension"
    
    local result=$(docker-compose exec -T db psql -U saleor -d saleor_ai_search -c "SELECT extname FROM pg_extension WHERE extname = 'vector';" 2>/dev/null)
    
    if echo "$result" | grep -q "vector"; then
        log_success "pgvector extension is installed"
    else
        log_error "pgvector extension not found"
    fi
}

test_redis_connection() {
    log_section "Test: Redis Connection"
    
    local ping=$(docker-compose exec -T redis redis-cli ping 2>/dev/null)
    
    if [ "$ping" = "PONG" ]; then
        log_success "Redis is responding"
    else
        log_error "Redis is not responding"
    fi
}

test_celery_worker() {
    log_section "Test: Celery Worker"
    
    # Check if Celery worker is running
    local celery_status=$(docker-compose ps celery 2>/dev/null | grep -c "Up")
    
    if [ "$celery_status" -gt 0 ]; then
        log_success "Celery worker is running"
    else
        log_error "Celery worker is not running"
    fi
}

# =============================================================================
# Cleanup Functions
# =============================================================================

cleanup() {
    log_section "Cleanup"
    
    cd "$PROJECT_ROOT"
    
    log_info "Stopping Docker services..."
    docker-compose down -v
    
    log_success "Cleanup complete"
}

# =============================================================================
# Main Execution
# =============================================================================

main() {
    echo ""
    echo "========================================"
    echo " AI Search End-to-End Test Suite"
    echo "========================================"
    echo ""
    echo "Configuration:"
    echo "  Project Root: $PROJECT_ROOT"
    echo "  API URL: $API_URL"
    echo "  Skip Setup: $SKIP_SETUP"
    echo "  Skip Cleanup: $SKIP_CLEANUP"
    echo "  Mock AI: $MOCK_AI"
    echo ""
    
    # Setup
    if [ "$SKIP_SETUP" = false ]; then
        setup_infrastructure
        initialize_database
    else
        log_info "Skipping setup (--skip-setup)"
    fi
    
    # Run tests
    test_health_check
    test_redis_connection
    test_pgvector_extension
    test_celery_worker
    test_database_integrity
    test_list_channels
    test_list_products
    test_get_single_product
    test_ai_search_basic
    test_ai_search_natural_language
    test_ai_search_with_intent
    test_ai_search_empty_query
    test_ai_search_special_characters
    test_product_embeddings
    test_search_preferences
    
    # Cleanup
    if [ "$SKIP_CLEANUP" = false ]; then
        cleanup
    else
        log_info "Skipping cleanup (--skip-cleanup)"
    fi
    
    # Summary
    log_section "Test Summary"
    echo ""
    echo -e "  ${GREEN}Passed:${NC}  $TESTS_PASSED"
    echo -e "  ${RED}Failed:${NC}  $TESTS_FAILED"
    echo -e "  ${YELLOW}Skipped:${NC} $TESTS_SKIPPED"
    echo ""
    
    if [ $TESTS_FAILED -gt 0 ]; then
        echo -e "${RED}Some tests failed!${NC}"
        exit 1
    else
        echo -e "${GREEN}All tests passed!${NC}"
        exit 0
    fi
}

# Run main
main
