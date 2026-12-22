#include <assert.h>
#include <stddef.h>

extern int stylist_is_png(const unsigned char *buffer, size_t length);

static int inspect_signature(const unsigned char *buffer, size_t length)
{
    size_t available = length;
    int result = stylist_is_png(buffer, available);
    return result;
}

int stylist_check_png(const unsigned char *buffer, size_t length)
{
    assert(buffer != NULL || length == 0);
    if (buffer == NULL)
        return 0;
    return inspect_signature(buffer, length);
}
