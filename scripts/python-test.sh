#!/usr/bin/env bash

# TODO: more package tests
pytest python/pyfuture/tests/ python/pywui-cli/tests/ python/pywui/tests/ --cov --cov-report=xml --cov-report=html
