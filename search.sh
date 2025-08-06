#!/bin/bash
# Quick product search script
# Usage: ./search.sh "product query"

if [ -z "$1" ]; then
    echo "Usage: ./search.sh \"product query\""
    echo "Example: ./search.sh \"4K monitor under 500\""
    exit 1
fi

python test_lambda_direct.py "$@"