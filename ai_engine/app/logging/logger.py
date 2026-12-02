from __future__ import annotations

import logging


class ContextAdapter(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        extra = kwargs.pop("extra", {})
        if extra:
            return f"{msg} | {extra}", kwargs
        return msg, kwargs


def get_logger(name: str) -> ContextAdapter:
    return ContextAdapter(logging.getLogger(name), {})
