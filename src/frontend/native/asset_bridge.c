#include <assert.h>
#include <stddef.h>
#include <stdint.h>

extern size_t frontend_count_byte(const unsigned char *buffer, size_t length,
                                 unsigned char value);

size_t frontend_inspect_bytes(const unsigned char *buffer, size_t length,
                              unsigned char value) {
    assert(buffer != NULL || length == 0);
    if (buffer == NULL && length != 0) {
        return SIZE_MAX;
    }
    size_t available = length;
    size_t matches = 0;
    matches = frontend_count_byte(buffer, available, value);
    assert(matches <= available);
    return matches <= available ? matches : SIZE_MAX;
}
