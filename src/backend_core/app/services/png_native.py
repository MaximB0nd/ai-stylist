"""Optional native header guard for the normalized result-storage path."""

import ctypes
from functools import lru_cache
import os

from app.services.image_service import InvalidImage, normalize_result as normalize_image


@lru_cache(maxsize=2)
def load_library(path):
    library = ctypes.CDLL(path)
    library.stylist_check_png.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    library.stylist_check_png.restype = ctypes.c_int
    return library


def check_native_png(data, path):
    buffer = ctypes.create_string_buffer(data)
    return load_library(path).stylist_check_png(buffer, len(data)) == 1


async def normalize_result(data):
    content = await normalize_image(data)
    path = os.environ.get("PNG_NATIVE_LIBRARY")
    if path and not check_native_png(content, path):
        raise InvalidImage("Normalized result has an invalid PNG signature")
    return content
