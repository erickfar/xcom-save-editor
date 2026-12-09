/* Small ctypes-friendly wrapper around minilzo for the XCOM save editor. */
#include "minilzo.h"

#ifdef _WIN32
#define XCOM_LZO_API __declspec(dllexport)
#else
#define XCOM_LZO_API
#endif

XCOM_LZO_API int xcom_lzo_init(void)
{
    return lzo_init();
}

XCOM_LZO_API int xcom_lzo_decompress(const unsigned char *in, lzo_uint in_len,
                                     unsigned char *out, lzo_uint *out_len)
{
    return lzo1x_decompress_safe(in, in_len, out, out_len, NULL);
}

XCOM_LZO_API int xcom_lzo_compress(const unsigned char *in, lzo_uint in_len,
                                   unsigned char *out, lzo_uint *out_len)
{
    static unsigned char wrkmem[LZO1X_1_MEM_COMPRESS];
    return lzo1x_1_compress(in, in_len, out, out_len, wrkmem);
}
