#!/bin/bash
# Run tests with coverage

echo "Running tests..."
pytest

echo ""
echo "Coverage report generated: htmlcov/index.html"
