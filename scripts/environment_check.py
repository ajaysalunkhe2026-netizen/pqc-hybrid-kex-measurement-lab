#!/usr/bin/env python3
"""Report research environment information without making measurements."""

import platform
import sys

print("=== PQC TLS Measurement Lab Environment ===")
print(f"Python: {sys.version}")
print(f"Platform: {platform.platform()}")
print(f"Architecture: {platform.machine()}")
print(f"Processor: {platform.processor()}")
print()
print("Environment report only.")
print("OpenSSL validation will be added after the pinned build is established.")
