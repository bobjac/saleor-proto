"""Stub test utilities for GraphQL tests."""

import json


def get_graphql_content(response):
    """Parse GraphQL response content."""
    if hasattr(response, "json"):
        return response.json()
    if hasattr(response, "content"):
        return json.loads(response.content)
    return response
