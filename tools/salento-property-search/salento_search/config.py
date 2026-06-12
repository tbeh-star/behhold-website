"""Lädt config.yaml in ein verschachteltes, attributzugreifbares Objekt."""

from types import SimpleNamespace

import yaml


def _to_namespace(value):
    if isinstance(value, dict):
        return SimpleNamespace(**{k: _to_namespace(v) for k, v in value.items()})
    if isinstance(value, list):
        return [_to_namespace(v) for v in value]
    return value


def load_config(path):
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return _to_namespace(data)
