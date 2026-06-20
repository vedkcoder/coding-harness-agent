from harness.cache.layer import CacheLayer
from harness.cache.anthropic import AnthropicCacheLayer
from harness.cache.openai import OpenAICacheLayer
from harness.cache.noop import NoOpCacheLayer
from harness.cache.shared_prefix import SharedPrefixRegistry, shared_prefix_registry


def build_cache_layer(provider: str) -> CacheLayer:
    raise NotImplementedError("build_cache_layer is not implemented yet")


__all__ = [
    "CacheLayer",
    "AnthropicCacheLayer",
    "OpenAICacheLayer",
    "NoOpCacheLayer",
    "SharedPrefixRegistry",
    "shared_prefix_registry",
    "build_cache_layer",
]
